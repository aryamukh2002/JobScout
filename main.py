"""
main.py — Job Scraper Orchestrator
Runs immediately on call, or on a daily schedule via APScheduler.

Usage:
  python main.py              # run once now
  python main.py --schedule   # run on schedule (default 8AM daily)
"""
import sys
import os
import hashlib
import time
import yaml
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from models.database import get_session, Job
from scrapers.greenhouse import scrape_greenhouse
from scrapers.lever import scrape_lever
from scrapers.custom import scrape_custom
from utils.resume import parse_resume, get_resume_embedding, embed_text, cosine_similarity
from utils.llm import generate_brief
from digest.emailer import send_digest


# ── Config ────────────────────────────────────────────────────────────────────

COMPANIES_FILE      = "config/companies.yaml"
RESUME_PATH         = os.getenv("RESUME_PATH", "data/resume.pdf")
RELEVANCE_THRESHOLD = float(os.getenv("RELEVANCE_THRESHOLD", 0.45))
REQUEST_DELAY       = float(os.getenv("REQUEST_DELAY_SECONDS", 2))
DIGEST_HOUR         = int(os.getenv("DIGEST_HOUR", 8))


# ── Core pipeline ─────────────────────────────────────────────────────────────

def run_pipeline():
    print(f"\n{'='*60}")
    print(f"  JobScout run @ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")

    # 1. Load resume
    if not os.path.exists(RESUME_PATH):
        print(f"[Error] Resume not found at {RESUME_PATH}. Add your resume and set RESUME_PATH in .env")
        return
    resume_text = parse_resume(RESUME_PATH)
    resume_emb  = get_resume_embedding(resume_text)
    print(f"[Resume] Loaded & embedded ({len(resume_text)} chars)\n")

    # 2. Load company list
    with open(COMPANIES_FILE) as f:
        config = yaml.safe_load(f)
    companies = config.get("companies", [])

    # 3. Scrape all companies
    all_raw_jobs = []
    for company in companies:
        name = company["name"]
        board_type = company.get("type", "custom").lower()

        print(f"[Scraping] {name} ({board_type})...")

        if board_type == "greenhouse":
            jobs = scrape_greenhouse(company["slug"], name)
        elif board_type == "lever":
            jobs = scrape_lever(company["slug"], name)
        else:
            jobs = scrape_custom(
                url=company["url"],
                company_name=name,
                selectors=company.get("selectors"),
            )

        print(f"           Found {len(jobs)} postings")
        all_raw_jobs.extend(jobs)
        time.sleep(REQUEST_DELAY)

    print(f"\n[Pipeline] Total raw jobs: {len(all_raw_jobs)}")

    # 4. Filter, deduplicate, embed, and store
    session = get_session()
    new_jobs = []

    for raw in all_raw_jobs:
        job_id = _make_id(raw["company"], raw["title"], raw["url"])

        existing = session.query(Job).filter_by(id=job_id).first()
        if existing:
            existing.last_seen = datetime.utcnow()
            existing.is_active = True
            session.commit()
            continue   # already know about this one

        # Compute relevance
        if raw.get("description"):
            job_emb   = embed_text(raw["description"])
            relevance = cosine_similarity(resume_emb, job_emb)
        else:
            relevance = 0.0

        if relevance < RELEVANCE_THRESHOLD:
            print(f"  [Skip] {raw['title']} @ {raw['company']} (relevance={relevance:.2f})")
            continue

        # Generate LLM brief
        print(f"  [New]  {raw['title']} @ {raw['company']} (relevance={relevance:.2f}) — generating brief...")
        brief = generate_brief(
            job_title=raw["title"],
            company=raw["company"],
            description=raw.get("description", ""),
            resume_text=resume_text,
        )

        job = Job(
            id=job_id,
            company=raw["company"],
            title=raw["title"],
            url=raw["url"],
            description=raw.get("description", ""),
            brief=brief,
            relevance=relevance,
            sent_in_digest=False,
        )
        session.add(job)
        session.commit()
        new_jobs.append(job)

    print(f"\n[Pipeline] {len(new_jobs)} new relevant jobs found")

    # 5. Send digest for jobs not yet emailed
    unsent = session.query(Job).filter_by(sent_in_digest=False, is_active=True).all()
    send_digest(unsent)

    # Mark as sent
    for job in unsent:
        job.sent_in_digest = True
    session.commit()
    session.close()

    print("\n[Pipeline] Done ✅\n")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_id(company: str, title: str, url: str) -> str:
    raw = f"{company}|{title}|{url}"
    return hashlib.md5(raw.encode()).hexdigest()


# ── Scheduler ─────────────────────────────────────────────────────────────────

def run_scheduled():
    from apscheduler.schedulers.blocking import BlockingScheduler
    scheduler = BlockingScheduler()
    scheduler.add_job(
        run_pipeline,
        trigger="cron",
        hour=DIGEST_HOUR,
        minute=0,
        id="daily_job_scrape",
    )
    print(f"[Scheduler] Scheduled daily run at {DIGEST_HOUR:02d}:00. Press Ctrl+C to stop.")
    run_pipeline()   # also run immediately on start
    scheduler.start()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if "--schedule" in sys.argv:
        run_scheduled()
    else:
        run_pipeline()

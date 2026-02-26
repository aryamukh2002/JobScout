# 🧳 JobScout — Automated Job Board Scraper

Scrapes company job boards every morning, matches postings against your resume using semantic similarity, generates AI briefs, and emails you a ranked digest.

---

## Quick Start

### 1. Install dependencies
```bash
cd job_scraper
pip install -r requirements.txt
```

### 2. Add your resume
```
cp your_resume.pdf data/resume.pdf
```

### 3. Configure environment
```bash
cp .env.example .env
# Edit .env — add your email/SMTP settings and optionally an LLM API key
```

### 4. Add your target companies
Edit `config/companies.yaml`. Supported board types:
- **greenhouse** — add the slug (e.g. `stripe`, `notion`, `airbnb`)
- **lever** — add the slug (e.g. `linear`, `vercel`)
- **custom** — provide the full URL and optional CSS selectors

Find a company's Greenhouse slug by visiting:  
`https://boards.greenhouse.io/<slug>`

### 5. Run
```bash
# Run once immediately
python main.py

# Run on a daily schedule (default 8AM, runs once immediately too)
python main.py --schedule
```

---

## How It Works

```
companies.yaml
     │
     ▼
┌─────────────────┐    ┌──────────────────┐    ┌────────────────┐
│  Scrapers        │ →  │  Relevance Filter │ →  │  LLM Briefer   │
│  - Greenhouse   │    │  (cosine sim with │    │  (Claude/GPT)  │
│  - Lever        │    │   your resume)    │    └───────┬────────┘
│  - Custom/Sel.  │    └──────────────────┘            │
└─────────────────┘                                     ▼
                                               ┌────────────────┐
                                               │  SQLite DB     │
                                               │  (dedupe +     │
                                               │   history)     │
                                               └───────┬────────┘
                                                       │
                                                       ▼
                                               📧 Morning Email Digest
```

---

## Project Structure

```
job_scraper/
├── main.py                  # Orchestrator + scheduler
├── requirements.txt
├── .env.example
├── config/
│   └── companies.yaml       # ← Your input: company names + board types
├── scrapers/
│   ├── greenhouse.py        # Greenhouse public API (no Selenium)
│   ├── lever.py             # Lever public API (no Selenium)
│   └── custom.py            # requests+BS4 / Selenium fallback
├── models/
│   └── database.py          # SQLAlchemy models + SQLite setup
├── utils/
│   ├── resume.py            # PDF parser + sentence-transformer embeddings
│   └── llm.py               # Brief generation (Claude / GPT / fallback)
├── digest/
│   └── emailer.py           # HTML email builder + SMTP sender
└── data/
    ├── resume.pdf           # ← Drop your resume here
    └── jobs.db              # Auto-created SQLite database
```

---

## Tuning

| Setting | Default | Effect |
|---|---|---|
| `RELEVANCE_THRESHOLD` | `0.45` | Lower = more jobs, higher = stricter match |
| `DIGEST_HOUR` | `8` | Hour of day for scheduled digest |
| `REQUEST_DELAY_SECONDS` | `2` | Politeness delay between scrapers |

---

## Roadmap (Phase 2 — Spring + Frontend)

- [ ] Wrap `main.py` as a **FastAPI microservice**
- [ ] **Spring Boot** backend calling the Python service
- [ ] User accounts with individual resumes + company lists
- [ ] React frontend for managing companies, viewing past digests
- [ ] One-click "Apply" tracking
- [ ] Workday scraper (Selenium-heavy)

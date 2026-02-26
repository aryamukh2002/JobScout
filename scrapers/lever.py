"""
Lever scraper — uses the public Lever postings API.
No Selenium needed, clean JSON response.
"""
import requests
from typing import List, Dict


BASE = "https://api.lever.co/v0/postings/{slug}?mode=json"


def scrape_lever(slug: str, company_name: str) -> List[Dict]:
    url = BASE.format(slug=slug)
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Lever] Error fetching {company_name}: {e}")
        return []

    jobs = []
    for job in data:
        # Build plain text description from Lever's lists structure
        desc_parts = []
        for section in job.get("lists", []):
            desc_parts.append(section.get("text", ""))
            for item in section.get("content", "").split("<li>"):
                clean = _strip_html(item)
                if clean:
                    desc_parts.append(f"- {clean}")

        jobs.append({
            "company":     company_name,
            "title":       job.get("text", ""),
            "url":         job.get("hostedUrl", ""),
            "description": "\n".join(desc_parts),
            "location":    job.get("categories", {}).get("location", ""),
        })
    return jobs


def _strip_html(html: str) -> str:
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "lxml").get_text(separator=" ").strip()

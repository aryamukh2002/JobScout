"""
Greenhouse scraper — uses the public Greenhouse board API.
No Selenium needed, clean JSON response.
API docs: https://developers.greenhouse.io/job-board.html
"""
import requests
from typing import List, Dict


BASE = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"


def scrape_greenhouse(slug: str, company_name: str) -> List[Dict]:
    url = BASE.format(slug=slug)
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Greenhouse] Error fetching {company_name}: {e}")
        return []

    jobs = []
    for job in data.get("jobs", []):
        jobs.append({
            "company":     company_name,
            "title":       job.get("title", ""),
            "url":         job.get("absolute_url", ""),
            "description": _strip_html(job.get("content", "")),
            "location":    _get_location(job),
        })
    return jobs


def _get_location(job: Dict) -> str:
    offices = job.get("offices", [])
    if offices:
        return offices[0].get("name", "")
    return job.get("location", {}).get("name", "")


def _strip_html(html: str) -> str:
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "lxml").get_text(separator=" ").strip()

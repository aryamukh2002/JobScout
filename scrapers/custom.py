"""
Custom scraper using requests+BS4 first, Selenium as fallback.
Used for companies with bespoke career pages.
"""
import time
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from fake_useragent import UserAgent


ua = UserAgent()


def scrape_custom(
    url: str,
    company_name: str,
    selectors: Optional[Dict] = None,
    use_selenium: bool = False,
) -> List[Dict]:
    html = _fetch_selenium(url) if use_selenium else _fetch_requests(url)
    if not html:
        return []
    return _parse(html, url, company_name, selectors or {})


# ── Fetchers ──────────────────────────────────────────────────────────────────

def _fetch_requests(url: str) -> Optional[str]:
    try:
        headers = {"User-Agent": ua.random}
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        return resp.text
    except Exception as e:
        print(f"[Custom/requests] {url}: {e} — will retry with Selenium")
        return _fetch_selenium(url)


def _fetch_selenium(url: str) -> Optional[str]:
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from webdriver_manager.chrome import ChromeDriverManager

        opts = Options()
        opts.add_argument("--headless")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument(f"user-agent={ua.random}")

        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()), options=opts
        )
        driver.get(url)
        time.sleep(3)          # let JS render
        html = driver.page_source
        driver.quit()
        return html
    except Exception as e:
        print(f"[Custom/Selenium] {url}: {e}")
        return None


# ── Parser ────────────────────────────────────────────────────────────────────

def _parse(html: str, base_url: str, company: str, sel: Dict) -> List[Dict]:
    soup = BeautifulSoup(html, "lxml")

    container_sel = sel.get("job_container", "a")
    title_sel     = sel.get("title")
    link_sel      = sel.get("link", "a")
    desc_sel      = sel.get("description")

    jobs = []
    containers = soup.select(container_sel)

    for el in containers:
        title = ""
        if title_sel:
            t = el.select_one(title_sel)
            title = t.get_text(strip=True) if t else ""
        else:
            title = el.get_text(strip=True)

        # Resolve link
        link_el = el.select_one(link_sel) if link_sel else el
        href = link_el.get("href", "") if link_el else ""
        if href and not href.startswith("http"):
            from urllib.parse import urljoin
            href = urljoin(base_url, href)

        desc = ""
        if desc_sel:
            d = el.select_one(desc_sel)
            desc = d.get_text(separator=" ", strip=True) if d else ""

        if title and href:
            jobs.append({
                "company":     company,
                "title":       title,
                "url":         href,
                "description": desc,
                "location":    "",
            })

    return jobs

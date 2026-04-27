import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import pandas as pd
from typing import List, Dict

async def scrape_google_maps(query: str, max_count: int = 100) -> List[Dict]:
    """Scrape business listings from Google Maps."""
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            await page.goto(f"https://www.google.com/maps/search/{query.replace(' ', '+')}")
            await page.wait_for_timeout(3000)
            # Scroll to load more results
            for _ in range(min(max_count // 10, 10)):
                await page.keyboard.press("End")
                await page.wait_for_timeout(1500)
            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")
            listings = soup.find_all("div", {"class": lambda c: c and "Nv2PK" in c})
            for l in listings[:max_count]:
                name_el  = l.find("div", {"class": lambda c: c and "qBF1Pd" in c})
                phone_el = l.find("span", {"class": lambda c: c and "UsdlK" in c})
                if name_el:
                    results.append({
                        "name":   name_el.get_text(strip=True),
                        "phone":  phone_el.get_text(strip=True) if phone_el else "",
                        "city":   query.split()[-1] if query else "",
                        "source": "google_maps",
                    })
        finally:
            await browser.close()
    return results

async def scrape_justdial(query: str, city: str, max_count: int = 100) -> List[Dict]:
    """Scrape leads from JustDial."""
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        try:
            url = f"https://www.justdial.com/{city}/{query.replace(' ', '-')}"
            await page.goto(url)
            await page.wait_for_timeout(3000)
            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")
            cards = soup.find_all("li", {"class": lambda c: c and "resultbox" in (c or "")})
            for card in cards[:max_count]:
                name = card.find("span", {"class": "lng_cont_name"})
                phone = card.find("p", {"class": "contact-info"})
                if name:
                    results.append({
                        "name":   name.get_text(strip=True),
                        "phone":  phone.get_text(strip=True) if phone else "",
                        "city":   city,
                        "source": "justdial",
                    })
        finally:
            await browser.close()
    return results

def clean_leads(leads: List[Dict]) -> List[Dict]:
    """Deduplicate and validate leads using pandas."""
    if not leads:
        return []
    df = pd.DataFrame(leads)
    # Remove empty phones
    df = df[df["phone"].str.len() > 6]
    # Normalize phone numbers
    df["phone"] = df["phone"].str.replace(r"[^\d+]", "", regex=True)
    df["phone"] = df["phone"].apply(lambda p: "+91" + p[-10:] if len(p) >= 10 else p)
    # Deduplicate by phone
    df = df.drop_duplicates(subset=["phone"])
    df = df[df["name"].str.len() > 1]
    return df.to_dict("records")

async def scrape_leads(query: str, source: str, max_count: int, city: str = "") -> List[Dict]:
    """Main scraping dispatcher."""
    if source == "google_maps":
        raw = await scrape_google_maps(query, max_count)
    elif source == "justdial":
        raw = await scrape_justdial(query, city or query.split()[-1], max_count)
    else:
        raw = await scrape_google_maps(query, max_count)
    return clean_leads(raw)

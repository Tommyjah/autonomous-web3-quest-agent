import os
import sqlite3
import time
import random
from datetime import datetime, timezone
from bs4 import BeautifulSoup
import requests

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airdrops.db")

def scrape_airdrops():
    conn = sqlite3.connect(DB_PATH)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    }
    new_items = []

    # Streamlined sources excluding 403-blocked endpoints
    sources = [
        {
            "name": "Airdrops.io",
            "url": "https://airdrops.io/testnet/",
            "article_selector": "article.airdrop-item, .inside-article",
            "title_selector": "h2 a, h3 a"
        },
        {
            "name": "DeFiLlama",
            "url": "https://defillama.com/airdrops",
            "article_selector": "tr, .protocol-row, div[role='row']",
            "title_selector": "a, span.font-bold"
        }
    ]

    for source in sources:
        try:
            print(f"[*] Polling {source['name']} ({source['url']})...")
            resp = requests.get(source['url'], headers=headers, timeout=15)
            
            if resp.status_code != 200:
                print(f"[!] {source['name']} returned status code {resp.status_code}. Skipping.")
                continue

            soup = BeautifulSoup(resp.text, "html.parser")
            articles = soup.select(source['article_selector'])
            
            if not articles:
                print(f"[!] No articles matched selector for {source['name']}. Layout may have updated.")
                continue

            for article in articles:
                title_el = article.select_one(source['title_selector'])
                if not title_el:
                    continue
                
                title = title_el.get_text(strip=True)
                if len(title) < 3:
                    continue

                url = title_el.get("href", "")
                if url and not url.startswith("http"):
                    base_domain = "https://" + source['url'].split("/")[2]
                    url = base_domain + url
                elif not url:
                    url = source['url']

                cur = conn.cursor()
                cur.execute("SELECT id FROM campaigns WHERE title = ?", (title,))
                if not cur.fetchone():
                    cur.execute("""
                        INSERT INTO campaigns 
                        (title, url, source, category, status, points_earned, contract_address, calldata, network, discovered_at) 
                        VALUES (?, ?, ?, ?, 'new', 0.0, ?, ?, ?, ?)
                    """, (
                        title,
                        url,
                        source['name'],
                        "discovery",
                        None,
                        "0x",
                        "sepolia",
                        datetime.now(timezone.utc).isoformat()
                    ))
                    new_items.append((title, url))
            
            conn.commit()
            # Polite anti-rate-limit jitter between domains
            delay = random.uniform(2.0, 4.0)
            time.sleep(delay)

        except Exception as e:
            print(f"[!] Error scraping {source['name']}: {e}")

    conn.close()
    return new_items

if __name__ == "__main__":
    found = scrape_airdrops()
    if found:
        print(f"NEW_AIRDROPS_FOUND ({len(found)}):")
        for t, u in found:
            print(f"- {t} | {u}")
    else:
        print("NO_NEW_AIRDROPS")
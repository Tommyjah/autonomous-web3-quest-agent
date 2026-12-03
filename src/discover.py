import os
import sqlite3
from datetime import datetime
from bs4 import BeautifulSoup
import requests

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airdrops.db")


def scrape_airdrops():
  conn = sqlite3.connect(DB_PATH)
  headers = {
      "User-Agent": (
          "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
      )
  }
  new_items = []

  # Target 1: Airdrops.io latest
  urls_to_check = [
      "https://airdrops.io/latest/",
      "https://airdrops.io/testnet/",  # Added fallback category source
  ]

  for target_url in urls_to_check:
    try:
      print(f"[*] Polling {target_url}...")
      resp = requests.get(target_url, headers=headers, timeout=15)
      if resp.status_code != 200:
        continue

      soup = BeautifulSoup(resp.text, "html.parser")
      for article in soup.select("article.airdrop-item, .inside-article"):
        title_el = article.select_one("h2 a, h3 a")
        if not title_el:
          continue
        title = title_el.get_text(strip=True)
        url = title_el.get("href", "")

        cur = conn.cursor()
        cur.execute("SELECT id FROM campaigns WHERE title = ?", (title,))
        if not cur.fetchone():
          cur.execute(
              "INSERT INTO campaigns (title, url, source,"
              " category, discovered_at) VALUES (?, ?, ?, ?, ?)",
              (
                  title,
                  url,
                  target_url.split("/")[2],
                  "discovery",
                  datetime.utcnow().isoformat(),
              ),
          )
          new_items.append((title, url))
      conn.commit()
    except Exception as e:
      print(f"[!] Error scraping {target_url}: {e}")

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
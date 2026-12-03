import os
import sqlite3
import time
import random
from dotenv import load_dotenv
from eth_account import Account

# Load environment variables from data/.env
env_path = os.path.join(os.path.dirname(__file__), "..", "data", ".env")
load_dotenv(env_path)

BURNER_ADDRESS = os.getenv("BURNER_ADDRESS")
BURNER_PRIVATE_KEY = os.getenv("BURNER_PRIVATE_KEY")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airdrops.db")

def simulate_daily_checkin():
    """Simulates a secure, low-overhead daily point check-in using the burner wallet."""
    if not BURNER_ADDRESS or not BURNER_PRIVATE_KEY:
        print("ERROR: Burner wallet credentials not found in data/.env")
        return

    print(f"[*] Initializing task runner using burner wallet: {BURNER_ADDRESS}")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Fetch campaigns marked as 'new' or 'active'
    cursor.execute("SELECT id, title, url FROM campaigns WHERE status IN ('new', 'active')")
    campaigns = cursor.fetchall()
    
    if not campaigns:
        print("[*] No active campaigns found in database to process.")
        conn.close()
        return

    print(f"[*] Found {len(campaigns)} campaigns to evaluate.")

    for camp_id, title, url in campaigns:
        # Introduce a randomized human-like delay (jitter) between 2 to 5 seconds
        delay = random.uniform(2.0, 5.0)
        print(f"[*] Processing: {title} (Waiting {delay:.1f}s for anti-bot jitter)...")
        time.sleep(delay)
        
        # Here you would add your specific API POST request or check-in logic
        # For now, we update points to simulate a successful check-in
        cursor.execute(
            "UPDATE campaigns SET points_earned = points_earned + 10, status = 'active' WHERE id = ?",
            (camp_id,)
        )
        conn.commit()
        print(f"[+] Successfully checked in for '{title}' (+10 points logged).")

    conn.close()
    print("[*] Task run completed successfully.")

if __name__ == "__main__":
    simulate_daily_checkin()
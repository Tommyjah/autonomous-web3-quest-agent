import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airdrops.db")

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE,
            url TEXT,
            source TEXT,
            category TEXT,
            status TEXT DEFAULT 'new',
            points_earned REAL DEFAULT 0,
            contract_address TEXT,
            calldata TEXT DEFAULT '0x',
            network TEXT DEFAULT 'sepolia',
            discovered_at TEXT
        )
    """)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully with on-chain execution fields.")
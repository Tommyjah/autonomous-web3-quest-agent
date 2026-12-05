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
            tier TEXT DEFAULT 'testnet',     -- 'mainnet_l2' or 'testnet'
            wallet_address TEXT,             -- Isolated burner wallet address assigned to this task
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
    
    # Seed a test campaign for immediate execution testing with the task runner
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO campaigns 
        (title, url, source, category, tier, status, points_earned, contract_address, calldata, network, discovered_at) 
        VALUES (?, ?, ?, ?, ?, 'new', 0.0, ?, ?, ?, datetime('now'))
    """, (
        "Sepolia Self-Ping Test",
        "https://sepolia.etherscan.io",
        "Manual",
        "test",
        "testnet",
        None,
        "0x",
        "sepolia"
    ))
    conn.commit()
    conn.close()
    
    print("Database initialized and test campaign seeded successfully with hybrid tier and multi-wallet tracking fields.")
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
            tier TEXT DEFAULT 'testnet',
            wallet_address TEXT,
            status TEXT DEFAULT 'new',
            points_earned REAL DEFAULT 0,
            contract_address TEXT,
            calldata TEXT DEFAULT '0x',
            network TEXT DEFAULT 'sepolia',
            discovered_at TEXT
        )
    """)
    
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(campaigns)")
    existing_columns = [col[1] for col in cursor.fetchall()]
    
    if "tier" not in existing_columns:
        conn.execute("ALTER TABLE campaigns ADD COLUMN tier TEXT DEFAULT 'testnet'")
    if "wallet_address" not in existing_columns:
        conn.execute("ALTER TABLE campaigns ADD COLUMN wallet_address TEXT")
        
    conn.commit()
    conn.close()

def seed_real_campaigns():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Remove the old dummy self-ping test if it exists
    cursor.execute("DELETE FROM campaigns WHERE title = 'Sepolia Self-Ping Test'")
    
    # Active $0 Testnet Farming Targets (December 2026)
    real_targets = [
        (
            "GIWA L2 (Upbit OP Stack) - Daily Activity",
            "https://giwa.io",
            "Curated",
            "l2_testnet",
            "testnet",
            "new",
            0.0,
            None,  # Replace with a specific GIWA DEX/NFT contract once bridged
            "0x",
            "giwa_sepolia"
        ),
        (
            "Arc L1 (Circle) - Ecosystem Testnet Farming",
            "https://arc.network",
            "Curated",
            "l1_testnet",
            "testnet",
            "new",
            0.0,
            None,
            "0x",
            "arc_testnet"
        ),
        (
            "Canopy - Confirmed Points Testnet",
            "https://canopy.network",
            "Curated",
            "l1_testnet",
            "testnet",
            "new",
            0.0,
            None,
            "0x",
            "canopy_testnet"
        )
    ]
    
    for target in real_targets:
        cursor.execute("""
            INSERT OR IGNORE INTO campaigns 
            (title, url, source, category, tier, status, points_earned, contract_address, calldata, network, discovered_at) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
        """, target)
        
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    seed_real_campaigns()
    print("Database updated: Dummy test removed and 3 real testnet farming campaigns loaded.")
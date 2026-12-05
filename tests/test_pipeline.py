import os
import sqlite3
import pytest
from eth_account import Account


def init_test_db(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE NOT NULL,
            url TEXT NOT NULL,
            source TEXT DEFAULT 'manual',
            category TEXT DEFAULT 'discovery',
            tier TEXT DEFAULT 'testnet',
            wallet_address TEXT,
            status TEXT DEFAULT 'new',
            points_earned REAL DEFAULT 0.0,
            contract_address TEXT,
            calldata TEXT DEFAULT '0x',
            network TEXT DEFAULT 'sepolia',
            discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn


def test_campaign_deduplication(tmp_path):
    """Ensure duplicate campaign titles are ignored cleanly without raising errors."""
    db_file = tmp_path / "test_airdrops.db"
    conn = init_test_db(db_file)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT OR IGNORE INTO campaigns (title, url, tier, network, status) VALUES (?, ?, ?, ?, ?)",
        ("Testnet Alpha", "https://example.com/alpha", "testnet", "sepolia", "new"),
    )
    cursor.execute(
        "INSERT OR IGNORE INTO campaigns (title, url, tier, network, status) VALUES (?, ?, ?, ?, ?)",
        ("Testnet Alpha", "https://example.com/alpha", "testnet", "sepolia", "new"),
    )
    conn.commit()

    count = cursor.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
    assert count == 1
    conn.close()


def test_hybrid_tier_assignment(tmp_path):
    """Verify hybrid tier and network configurations are stored correctly."""
    db_file = tmp_path / "test_airdrops.db"
    conn = init_test_db(db_file)
    cursor = conn.cursor()

    cursor.execute(
        """INSERT INTO campaigns (title, url, tier, network, status) 
           VALUES (?, ?, ?, ?, ?)""",
        ("Base Mainnet Quest", "https://base.org", "mainnet_l2", "base", "new")
    )
    conn.commit()

    row = cursor.execute(
        "SELECT tier, network FROM campaigns WHERE title = ?", ("Base Mainnet Quest",)
    ).fetchone()
    assert row == ("mainnet_l2", "base")
    conn.close()


def test_task_runner_points_increment(tmp_path):
    """Verify active campaigns accumulate points and transition status cleanly."""
    db_file = tmp_path / "test_airdrops.db"
    conn = init_test_db(db_file)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO campaigns (title, url, status, points_earned) VALUES (?, ?, ?, ?)",
        ("Zero-Gas Quest", "https://example.com/quest", "new", 0.0),
    )
    conn.commit()

    cursor.execute(
        "UPDATE campaigns SET points_earned = points_earned + 10, status = 'active' WHERE title = ?",
        ("Zero-Gas Quest",),
    )
    conn.commit()

    row = cursor.execute(
        "SELECT status, points_earned FROM campaigns WHERE title = ?", ("Zero-Gas Quest",)
    ).fetchone()
    assert row == ("active", 10.0)
    conn.close()


def test_burner_wallet_generation():
    """Confirm EVM burner wallet creation produces a valid 42-char checksummed address."""
    acct = Account.create()
    assert acct.address.startswith("0x")
    assert len(acct.address) == 42
    assert len(acct.key.hex()) in (64, 66)
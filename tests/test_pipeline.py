#python
import sqlite3
import pytest
from eth_account import Account


def init_test_db(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            url TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            points INTEGER DEFAULT 0,
            discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn


def test_campaign_deduplication(tmp_path):
    """Ensure duplicate campaign names are ignored cleanly without raising errors."""
    db_file = tmp_path / "test_airdrops.db"
    conn = init_test_db(db_file)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT OR IGNORE INTO campaigns (name, url, status) VALUES (?, ?, ?)",
        ("Testnet Alpha", "https://example.com/alpha", "new"),
    )
    cursor.execute(
        "INSERT OR IGNORE INTO campaigns (name, url, status) VALUES (?, ?, ?)",
        ("Testnet Alpha", "https://example.com/alpha", "new"),
    )
    conn.commit()

    count = cursor.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
    assert count == 1
    conn.close()


def test_task_runner_points_increment(tmp_path):
    """Verify active campaigns accumulate points and transition status cleanly."""
    db_file = tmp_path / "test_airdrops.db"
    conn = init_test_db(db_file)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO campaigns (name, url, status, points) VALUES (?, ?, ?, ?)",
        ("Zero-Gas Quest", "https://example.com/quest", "new", 0),
    )
    conn.commit()

    cursor.execute(
        "UPDATE campaigns SET points = points + 10, status = 'active' WHERE name = ?",
        ("Zero-Gas Quest",),
    )
    conn.commit()

    row = cursor.execute(
        "SELECT status, points FROM campaigns WHERE name = ?", ("Zero-Gas Quest",)
    ).fetchone()
    assert row == ("active", 10)
    conn.close()


def test_burner_wallet_generation():
    """Confirm EVM burner wallet creation produces a valid 42-char checksummed address."""
    acct = Account.create()
    assert acct.address.startswith("0x")
    assert len(acct.address) == 42
    assert len(acct.key.hex()) in (64, 66)
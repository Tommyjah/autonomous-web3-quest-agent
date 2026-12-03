# Autonomous Web3 Quest & Airdrop Agent

An autonomous, zero-capital crypto airdrop discovery and task-execution pipeline powered by **Hermes Agent** and deterministic **Python** workers. Designed for continuous background operation with zero manual overhead.

---

## System Architecture

```text
[ Airdrop Aggregators ] 
         │
         ▼ (Poll & Scrape)
  src/discover.py 
         │
         ▼ (Deduplicate & Store)
   data/airdrops.db ◄────────┐
         │                   │
         │ (Triggered 4h)    │ (Read/Update Status)
         ▼                   │
 .hermes/skills/airdrop-hunter ──┘
         │
         ├─► src/db.py (Sync Schema)
         ├─► src/task_runner.py ──► [ EVM Burner Wallet (`data/.env`) ]
         │
         └─► [ Telegram Bot Gateway (Silent Alert) ]



## Core Components

* **Discovery Engine (`src/discover.py`)**: Multi-source web scraper built with `BeautifulSoup4` and `requests` that polls airdrop aggregators, extracts active campaigns, and safely deduplicates entries in SQLite.
* **Persistence Layer (`src/db.py`)**: Lightweight, embedded SQLite database (`data/airdrops.db`) tracking campaign metadata, discovery timestamps, execution status, and accumulated points.
* **Deterministic Task Runner (`src/task_runner.py`)**: Executes automated routine check-ins using an isolated EVM burner wallet (`eth-account` / `web3.py`), complete with randomized jitter delays to prevent bot detection.
* **Agent Orchestration (`.hermes/skills/airdrop-hunter/SKILL.md`)**: Custom Hermes skill scheduled to run every 4 hours (`every 240m`) with intelligent Telegram integration that remains completely silent unless action is taken or points update.

---

## Security & Isolation

* **Isolated Burner Wallet**: EVM credentials are isolated strictly inside `data/.env`, which is permanently blocked via `.gitignore` to prevent secret leaks.
* **Profile-Level Sandbox**: Runs under a dedicated Hermes profile (`airdrop`) with scoped external skill boundaries and user-ID-restricted Telegram bot routing.

---

## Quickstart & Installation

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate an isolated EVM burner wallet in data/.env
python -c "from eth_account import Account; a = Account.create(); open('data/.env', 'w').write(f'BURNER_ADDRESS={a.address}\nBURNER_PRIVATE_KEY={a.key.hex()}\n')"

# 3. Initialize database and test the pipeline components
python src/db.py
python src/discover.py
python src/task_runner.py

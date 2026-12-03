# Autonomous Web3 Quest & Airdrop Agent

An autonomous, zero-capital crypto airdrop discovery and task-execution pipeline powered by **Hermes Agent** and deterministic **Python** workers.

## Architecture

* **Discovery Engine (`src/discover.py`)**: Multi-source web scraper (`BeautifulSoup4` + `requests`) that polls airdrop and testnet aggregators and deduplicates campaigns in SQLite.
* **Persistence Layer (`src/db.py`)**: Lightweight local SQLite database (`data/airdrops.db`) tracking campaign metadata, status, discovery timestamps, and accumulated points.
* **Deterministic Task Runner (`src/task_runner.py`)**: Executes routine check-ins using an isolated EVM burner wallet (`eth-account` / `web3.py`) with randomized anti-bot human jitter delays.
* **Agent Orchestration (`.hermes/skills/airdrop-hunter/SKILL.md`)**: Custom Hermes skill triggered on a 4-hour cron schedule (`every 240m`) with silent-by-default Telegram reporting (`[SILENT]` suppression when idle).

## Security & Isolation

* **Isolated Burner Wallet**: Dedicated EVM wallet credentials stored strictly in `data/.env` (excluded via `.gitignore`).
* **Profile Isolation**: Runs under a dedicated Hermes profile (`airdrop`) with scoped external skill directories and user-ID-restricted Telegram bot access.

## Quickstart

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate an isolated burner wallet in data/.env
python -c "from eth_account import Account; a = Account.create(); open('data/.env', 'w').write(f'BURNER_ADDRESS={a.address}\nBURNER_PRIVATE_KEY={a.key.hex()}\n')"

# 3. Initialize database and run pipeline
python src/db.py
python src/discover.py
python src/task_runner.py
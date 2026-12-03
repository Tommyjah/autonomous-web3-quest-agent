# Autonomous Web3 Quest & Airdrop Agent

An autonomous, zero-capital crypto airdrop discovery and task-execution pipeline powered by **Hermes Agent** and deterministic **Python** workers.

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

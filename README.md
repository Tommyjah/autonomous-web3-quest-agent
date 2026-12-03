# Autonomous Web3 Quest & Airdrop Agent

An autonomous, zero-capital crypto airdrop discovery and task-execution pipeline powered by **Hermes Agent** and deterministic **Python** workers.

## System Architecture

```mermaid
flowchart TD
    A[Airdrop & Testnet Aggregators] -->|Poll & Scrape| B[src/discover.py]
    B -->|Deduplicate & Store| C[(data/airdrops.db)]
    D[Hermes 4-Hour Cron] -->|Triggers Skill| E[.hermes/skills/airdrop-hunter]
    E -->|1. Sync Schema| F[src/db.py]
    E -->|2. Run Discovery| B
    E -->|3. Execute Check-Ins| G[src/task_runner.py]
    C <-->|Read Active / Log Points| G
    H[Isolated Burner Wallet\ndata/.env] -.->|EVM Signing| G
    E -->|Summary or SILENT| I[Telegram Bot Gateway]

---
name: airdrop-hunter
description: Local Python pipeline for zero-capital airdrop discovery, SQLite tracking, and burner wallet check-ins. Uses local scripts only—no external MCP servers.
---

# Local Airdrop Hunter Workflow

CRITICAL: Do NOT search for, install, or connect to any external MCP servers. Execute ONLY the local Python scripts inside `C:\Users\HP User\Projects\autonomous-web3-quest-agent` using the terminal tool.

1. Run the database initializer:
   `python "C:\Users\HP User\Projects\autonomous-web3-quest-agent\src\db.py"`
2. Run the multi-source discovery scraper:
   `python "C:\Users\HP User\Projects\autonomous-web3-quest-agent\src\discover.py"`
3. Run the deterministic task runner:
   `python "C:\Users\HP User\Projects\autonomous-web3-quest-agent\src\task_runner.py"`
4. Check the terminal output:
   - If `NEW_AIRDROPS_FOUND` appeared or check-ins logged points (`+10 points logged`), summarize the results concisely.
   - If output was `NO_NEW_AIRDROPS` and `No active campaigns found in database to process`, output `[SILENT]`.
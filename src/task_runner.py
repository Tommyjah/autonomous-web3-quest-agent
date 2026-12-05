import os
import sqlite3
import time
import random
from dotenv import load_dotenv
from web3 import Web3
from web3.exceptions import TransactionNotFound, Web3Exception
from eth_account import Account

# Load environment variables from data/.env
env_path = os.path.join(os.path.dirname(__file__), "..", "data", ".env")
load_dotenv(env_path)

BURNER_ADDRESS = os.getenv("BURNER_ADDRESS")
BURNER_PRIVATE_KEY = os.getenv("BURNER_PRIVATE_KEY")
SEPOLIA_RPC_URL = os.getenv("SEPOLIA_RPC_URL", "https://rpc.sepolia.org")
BASE_SEPOLIA_RPC_URL = os.getenv("BASE_SEPOLIA_RPC_URL", "https://sepolia.base.org")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airdrops.db")

RPC_MAP = {
    "sepolia": SEPOLIA_RPC_URL,
    "base_sepolia": BASE_SEPOLIA_RPC_URL,
}

def get_provider(network: str) -> Web3:
    rpc_url = RPC_MAP.get((network or "sepolia").lower(), SEPOLIA_RPC_URL)
    return Web3(Web3.HTTPProvider(rpc_url))

def run_tasks():
    """Executes on-chain smart contract calls or 0-ETH self-pings using the burner wallet."""
    if not BURNER_ADDRESS or not BURNER_PRIVATE_KEY:
        print("ERROR: Burner wallet credentials not found in data/.env")
        return

    account = Account.from_key(BURNER_PRIVATE_KEY)
    print(f"[*] Initializing task runner using burner wallet: {account.address}")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, title, contract_address, calldata, network
        FROM campaigns
        WHERE status IN ('new', 'active')
    """)
    campaigns = cursor.fetchall()

    if not campaigns:
        print("[*] No active campaigns found in database to process.")
        conn.close()
        return

    print(f"[*] Found {len(campaigns)} campaigns to evaluate.")

    for camp_id, title, contract_address, calldata, network in campaigns:
        target_net = (network or "sepolia").lower()
        delay = random.uniform(15.0, 45.0)
        print(f"[*] Processing '{title}' on {target_net} (Waiting {delay:.1f}s for anti-Sybil jitter)...")
        time.sleep(delay)

        try:
            w3 = get_provider(target_net)
            if not w3.is_connected():
                print(f"[!] RPC connection failed for {target_net}. Skipping '{title}'.")
                continue

            balance_wei = w3.eth.get_balance(account.address)
            balance_eth = w3.from_wei(balance_wei, "ether")
            if balance_wei < w3.to_wei(0.0005, "ether"):
                print(f"[!] Low gas on {target_net} ({balance_eth:.6f} ETH). Skipping '{title}'.")
                continue

            to_address = Web3.to_checksum_address(contract_address) if contract_address else account.address
            tx_data = calldata if (contract_address and calldata) else "0x"
            action_label = f"Contract call ({to_address})" if contract_address else "0-ETH self-ping"

            nonce = w3.eth.get_transaction_count(account.address, "pending")
            latest_block = w3.eth.get_block("latest")
            base_fee = latest_block.get("baseFeePerGas", w3.to_wei(1, "gwei"))
            max_priority_fee = w3.to_wei(1.5, "gwei")
            max_fee = (base_fee * 2) + max_priority_fee

            tx = {
                "chainId": w3.eth.chain_id,
                "nonce": nonce,
                "to": to_address,
                "value": 0,
                "data": tx_data,
                "maxFeePerGas": max_fee,
                "maxPriorityFeePerGas": max_priority_fee,
                "type": 2,
            }

            try:
                est_gas = w3.eth.estimate_gas({**tx, "from": account.address})
                tx["gas"] = int(est_gas * 1.2)
            except Web3Exception as gas_err:
                print(f"[!] Gas estimation failed for '{title}' (cooldown or revert): {gas_err}")
                continue

            signed_tx = w3.eth.account.sign_transaction(tx, private_key=account.key)
            tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            tx_hex = w3.to_hex(tx_hash)
            print(f"[*] Broadcasted {action_label} | TX: {tx_hex} | Awaiting confirmation...")

            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            if receipt.status == 1:
                cursor.execute(
                    "UPDATE campaigns SET points_earned = points_earned + 10, status = 'active' WHERE id = ?",
                    (camp_id,)
                )
                conn.commit()
                print(f"[+] Confirmed in block {receipt.blockNumber} for '{title}' (+10 points).")
            else:
                print(f"[!] Transaction reverted on-chain for '{title}' | TX: {tx_hex}")

        except TransactionNotFound:
            print(f"[!] Confirmation timed out for '{title}'.")
        except Exception as e:
            print(f"[ERROR] Failed execution for '{title}': {e}")

    conn.close()
    print("[*] Task run completed.")

if __name__ == "__main__":
    run_tasks()
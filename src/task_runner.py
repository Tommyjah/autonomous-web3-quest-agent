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
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airdrops.db")

# Expanded Hybrid RPC Map with Mainnet L2s and Gas Ceilings
RPC_CONFIG = {
    "sepolia": {
        "url": os.getenv("SEPOLIA_RPC_URL", "https://rpc.sepolia.org"),
        "is_mainnet": False
    },
    "giwa_sepolia": {
        "url": os.getenv("GIWA_RPC_URL", "https://sepolia-rpc.giwa.io"),
        "is_mainnet": False
    },
    "arc_testnet": {
        "url": os.getenv("ARC_RPC_URL", "https://rpc.testnet.arc.io"), # Updated to official Arc testnet RPC
        "is_mainnet": False
    },
    "canopy_testnet": {
        "url": os.getenv("CANOPY_RPC_URL", "https://rpc.testnet.canopy.network"),
        "is_mainnet": False
    },
    "base_sepolia": {
        "url": os.getenv("BASE_SEPOLIA_RPC_URL", "https://sepolia.base.org"),
        "is_mainnet": False
    },
    "base": {
        "url": os.getenv("BASE_RPC_URL", "https://mainnet.base.org"),
        "is_mainnet": True,
        "gas_ceiling_gwei": 0.1
    },
    "arbitrum": {
        "url": os.getenv("ARB_RPC_URL", "https://arb1.arbitrum.io/rpc"),
        "is_mainnet": True,
        "gas_ceiling_gwei": 0.1
    }
}

def get_provider(network: str) -> Web3:
    net_key = (network or "sepolia").lower()
    config = RPC_CONFIG.get(net_key, RPC_CONFIG["sepolia"])
    return Web3(Web3.HTTPProvider(config["url"]))

def run_tasks():
    """Executes hybrid testnet and L2 mainnet tasks using the burner wallet with gas safety limits."""
    if not BURNER_ADDRESS or not BURNER_PRIVATE_KEY:
        print("ERROR: Burner wallet credentials not found in data/.env")
        return

    global_account = Account.from_key(BURNER_PRIVATE_KEY)
    print(f"[*] Initializing task runner using burner wallet: {global_account.address}")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, title, contract_address, calldata, network, tier, wallet_address
        FROM campaigns
        WHERE status IN ('new', 'active')
    """)
    campaigns = cursor.fetchall()

    if not campaigns:
        print("[*] No active campaigns found in database to process.")
        conn.close()
        return

    print(f"[*] Found {len(campaigns)} campaigns to evaluate.")

    for camp_id, title, contract_address, calldata, network, tier, assigned_wallet in campaigns:
        target_net = (network or "sepolia").lower()
        net_config = RPC_CONFIG.get(target_net, RPC_CONFIG["sepolia"])
        
        delay = random.uniform(15.0, 45.0)
        print(f"[*] Processing '{title}' on {target_net} ({tier}) (Waiting {delay:.1f}s for anti-Sybil jitter)...")
        time.sleep(delay)

        try:
            w3 = get_provider(target_net)
            if not w3.is_connected():
                print(f"[!] RPC connection failed for {target_net}. Skipping '{title}'.")
                continue

            # Gas safety guardrail for Mainnet L2 tracks
            if net_config.get("is_mainnet", False):
                try:
                    current_gas_wei = w3.eth.gas_price
                    current_gas_gwei = w3.from_wei(current_gas_wei, "gwei")
                    ceiling = net_config.get("gas_ceiling_gwei", 0.5)
                    if current_gas_gwei > ceiling:
                        print(f"[!] Gas spike on mainnet {target_net}: {current_gas_gwei:.4f} gwei (Ceiling: {ceiling} gwei). Skipping '{title}' to protect funds.")
                        continue
                except Exception as gas_check_err:
                    print(f"[!] Could not verify gas price: {gas_check_err}. Skipping mainnet task.")
                    continue

            balance_wei = w3.eth.get_balance(global_account.address)
            balance_eth = w3.from_wei(balance_wei, "ether")
            min_reserve = 0.00005 if not net_config.get("is_mainnet") else 0.002
            
            if balance_wei < w3.to_wei(min_reserve, "ether"):
                print(f"[!] Low balance on {target_net} ({balance_eth:.6f} ETH). Skipping '{title}'.")
                continue

            to_address = Web3.to_checksum_address(contract_address) if contract_address else global_account.address
            tx_data = calldata if (contract_address and calldata) else "0x"
            action_label = f"Contract call ({to_address})" if contract_address else "0-ETH self-ping"

            nonce = w3.eth.get_transaction_count(global_account.address, "pending")
            
            # Construct transaction with EIP-1559 support and fallback handling
            tx = {
                "chainId": w3.eth.chain_id,
                "nonce": nonce,
                "to": to_address,
                "value": 0,
                "data": tx_data,
            }

            try:
                latest_block = w3.eth.get_block("latest")
                base_fee = latest_block.get("baseFeePerGas", None)
                
                if base_fee is not None:
                    max_priority_fee = w3.to_wei(1.5, "gwei")
                    max_fee = (base_fee * 2) + max_priority_fee
                    tx["maxFeePerGas"] = max_fee
                    tx["maxPriorityFeePerGas"] = max_priority_fee
                    tx["type"] = 2
                else:
                    # Fallback to legacy gas pricing if baseFee is unavailable on custom RPCs
                    tx["gasPrice"] = w3.eth.gas_price
                    tx["type"] = 0
            except Exception:
                tx["gasPrice"] = w3.eth.gas_price
                tx["type"] = 0

            try:
                est_gas = w3.eth.estimate_gas({**tx, "from": global_account.address})
                tx["gas"] = int(est_gas * 1.2)
            except Web3Exception as gas_err:
                print(f"[!] Gas estimation failed for '{title}': {gas_err}")
                continue

            signed_tx = w3.eth.account.sign_transaction(tx, private_key=global_account.key)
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
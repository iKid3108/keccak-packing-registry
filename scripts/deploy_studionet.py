"""Deploy KeccakPackingRegistry to GenLayer Studionet (chain 61999).

Usage:  python3 scripts/deploy_studionet.py [--dry-run]

Reads the agent wallet key from ~/.genlayer-agent-wallet.json (0600) and
NEVER prints it. Checks the GEN balance first and aborts if it is below
0.01 GEN. Prints the deploy tx hash and the deployed contract address.
"""

import argparse
import json
import sys
from pathlib import Path

from eth_account import Account
from genlayer_py import create_client, studionet

WALLET_FILE = Path.home() / ".genlayer-agent-wallet.json"
CONTRACT_FILE = (
    Path(__file__).resolve().parent.parent
    / "contracts"
    / "keccak_packing_registry.py"
)
MIN_BALANCE_WEI = 10**16  # 0.01 GEN


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    wallet = json.loads(WALLET_FILE.read_text())
    account = Account.from_key("0x" + wallet["private_key"])
    print("deployer:", account.address)
    assert account.address.lower() == wallet["address"].lower(), "key/address mismatch"

    code = CONTRACT_FILE.read_text()
    print("contract bytes:", len(code.encode()))

    if args.dry_run:
        print("dry-run: not deploying")
        return 0

    client = create_client(chain=studionet, account=account)
    balance = client.get_balance(account.address)
    print("balance GEN:", balance / 10**18)
    if balance < MIN_BALANCE_WEI:
        print("ABORT: balance below 0.01 GEN")
        return 2

    fees = client.estimate_transaction_fees()
    print("estimated fees:", fees)
    tx_hash = client.deploy_contract(code=code, account=account, fees=fees)
    print("deploy tx:", tx_hash)
    receipt = client.wait_for_transaction_receipt(tx_hash)
    print("receipt status:", receipt.get("status"))
    print("contract address:", receipt.get("contractAddress"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

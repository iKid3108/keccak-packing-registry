"""Wait for a Studionet deploy tx to finalize and print the contract address.

Usage:  python3 scripts/wait_receipt.py <tx_hash> [timeout_seconds]
"""

import sys
import time

from genlayer_py import create_client, studionet

TX = sys.argv[1]
TIMEOUT = int(sys.argv[2]) if len(sys.argv) > 2 else 600

client = create_client(chain=studionet)
deadline = time.time() + TIMEOUT
while True:
    receipt = client.get_transaction_receipt(TX)
    print("poll:", receipt, flush=True)
    if receipt and receipt.get("status") is not None:
        print("FINAL status:", receipt.get("status"))
        print("contract address:", receipt.get("contractAddress"))
        print("block:", receipt.get("blockNumber"))
        break
    if time.time() > deadline:
        print("TIMEOUT: receipt not final yet")
        break
    time.sleep(15)

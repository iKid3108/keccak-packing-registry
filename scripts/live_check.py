"""Live checks against the deployed KeccakPackingRegistry on Studionet.

Reads view methods, then submits one real packing (9-channel, width 13,
unit vectors) and reads the stored result back. Uses the agent wallet for
the write; the write costs a small consensus fee (reported at the end).

Usage: python3 scripts/live_check.py <contract_address>
"""

import json
import sys

from eth_account import Account
from genlayer_py import create_client, studionet

CONTRACT = sys.argv[1]
WALLET_FILE = "/home/hatch/.genlayer-agent-wallet.json"

with open(WALLET_FILE) as f:
    key = json.load(f)["private_key"]
account = Account.from_key(key)

client = create_client(chain=studionet, account=account)
print("deployer:", account.address)
print("balance GEN:", client.get_balance(account.address) / 10**18)

print("owner:", client.read_contract(CONTRACT, "get_owner"))
print("packing_count:", client.read_contract(CONTRACT, "get_packing_count"))
for k in (1, 2, 9, 15, 16, 32):
    print(f"width_bound({k}):", client.read_contract(CONTRACT, "width_bound", args=[k]))

# 9-channel, width-13 packing: unit vectors e0..e8 (bit i set in mask i).
masks = [1 << i for i in range(9)]
fees = client.estimate_transaction_fees()
tx_hash = client.write_contract(
    CONTRACT, "submit_packing", account=account,
    args=[9, 13, masks], fees=fees,
)
print("submit_packing tx:", tx_hash)
result = client.wait_for_finalization(tx_hash)
print("finalized:", result.get("txExecutionResultName"))
print("packing_count now:", client.read_contract(CONTRACT, "get_packing_count"))
print("status(0):", client.read_contract(CONTRACT, "get_packing_status", args=[0]))
print("rank(0):", client.read_contract(CONTRACT, "get_packing_rank", args=[0]))
print("reason(0):", client.read_contract(CONTRACT, "get_packing_reason", args=[0]))
print("verdict(0):", client.read_contract(CONTRACT, "get_packing_verdict", args=[0]))
print("mask(0,3):", client.read_contract(CONTRACT, "get_packing_mask", args=[0, 3]))
print("balance GEN:", client.get_balance(account.address) / 10**18)

"""Live-test attest_justification once (LLM equivalence path) on packing 0.

Usage: python3 scripts/live_attest.py <contract_address>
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

justification = (
    "The 9 masks are the unit vectors e0..e8, so they are linearly "
    "independent over GF(2) and the rank is 9, matching k. The width is "
    "13, which equals the width bound for k=9 (d*(9)=13 from PR #240), "
    "so the packing passes both the rank check and the width law."
)
fees = client.estimate_transaction_fees()
tx_hash = client.write_contract(
    CONTRACT, "attest_justification", account=account,
    args=[0, justification], fees=fees,
)
print("attest tx:", tx_hash)
result = client.wait_for_finalization(tx_hash)
print("finalized:", result.get("txExecutionResultName"))
print("verdict(0):", client.read_contract(CONTRACT, "get_packing_verdict", args=[0]))
print("balance GEN:", client.get_balance(account.address) / 10**18)

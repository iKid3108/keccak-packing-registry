# Deployment record — KeccakPackingRegistry (Studionet, chain 61999)

Deployer (agent wallet): `0x9a84f56EAf9cbd357f2698f7BDEf645319d80cC7`
Network: GenLayer Studionet (chain 61999, RPC https://studio.genlayer.com/api)
Date: 9 Dec 2026

## Live contract

- **Contract address:** `0x1EE944f3E177c37b89B3b5d2899cBdDB5a61C9fC`
- **Deploy tx:** `0xfd161c39bd52d7d3bf23c73348b9c9d363d8792cad7d10a8078ae7523544709f`
- **Deploy result:** lifecycle `decided`, execution `FINISHED_WITH_RETURN`
- **Studio explorer:** https://studio.genlayer.com/ (search the contract address)

## Costs (GEN, agent wallet)

| Step | Cost (GEN) | Notes |
|---|---|---|
| Failed deploy #1 (tx `0xcdcb67…135a`) | ~0.00007 | Reverted EVM tx, `FeesDistributionMissing` |
| Failed deploy #2 (tx `0xa10912…ee07`) | ~0.00008 | Consensus `FINISHED_WITH_ERROR`: `invalid_contract runner malformed` |
| Successful deploy (tx `0xfd161c…4709f`) | ~0.00010 | feeValue `100000000000010352` wei |
| `submit_packing` ×2 (tx `0xdd3b4d…a3455d` + one earlier) | ~0.00008 each | Deterministic write |
| `attest_justification` ×1 (tx `0x192c2c…e333e2b2`) | ~0.00016 net | LLM equivalence call — see note |
| **Total spent** | **~0.00054** | Balance 0.99991 → 0.99937 GEN |

**LLM cost note (corrected):** right after the `attest_justification` tx the
balance read 0.89953 GEN, which looked like a 0.1 GEN LLM charge. It was
not a charge: the fee accounting for that tx shows `paid_fee_value`
`100000000000010352` wei (~0.0001 GEN) and a `total_refunded` of
`99841140000008764` wei (~0.09984 GEN, reason `finalized`, status
`settled`). The 0.1 GEN is a temporary fee deposit held during consensus
and refunded on finalization. Net cost of an LLM write is ~0.00016 GEN —
the same order as a deterministic write. Do not budget 0.1 GEN per LLM call.

## Live verification (all on-chain, 9 Dec 2026)

- `get_owner` → agent wallet `0x9a84…80cC7`
- `width_bound(1)=1`, `(2)=2`, `(9)=13`, `(15)=21`, `(16)=24`, `(32)=47`
- `submit_packing(9, 13, unit vectors e0..e8)` → `FINISHED_WITH_RETURN`;
  stored packing 0: status `consistent`, rank `9`,
  reason `passes GF(2) rank check and all credited width laws`,
  verdict `pending`; `get_packing_mask(0, 3) = 8`
- `attest_justification(0, <correct justification>)` → `FINISHED_WITH_RETURN`;
  verdict(0) now `sound` — validators' LLMs agreed the justification is sound
  (genuine `prompt_comparative` equivalence path exercised on-chain)

## Failed attempt #1 — missing fee distribution

`client.deploy_contract(code, account)` with no `fees=` reverted:
`FeesDistributionMissing`. Fix: pass an explicit fees object from
`client.estimate_transaction_fees()` (see `scripts/deploy_studionet.py`).

## Failed attempt #2 — `py-genlayer:latest` is rejected by Studio

Deploy tx `0xa10912…ee07` finalized but `FINISHED_WITH_ERROR`. The leader
receipt showed:

```
{"status": "contract_error", "payload": "invalid_contract runner malformed"}
```

Cause: the contract header used `# { "Depends": "py-genlayer:latest" }`.
The Studio GenVM runner does not resolve `latest` — it treats the runner
spec as malformed. (Local `genvm-lint` accepts `latest`, so lint alone
does not catch this.)

Fix: pin the runtime hash from the official docs examples:

```
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
```

The same pinned hash is in the GenVM v0.2.16 bundle index
(`runners/py-genlayer/1j/b45aa8…`). Lint + stub tests still pass with the
pinned hash, and the redeploy succeeded on the first try.

**Rule for future GenLayer deploys: always pin the `py-genlayer` hash;
never use `latest` for a Studio deploy.**

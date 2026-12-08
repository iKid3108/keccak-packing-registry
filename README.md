# KeccakPackingRegistry — Intelligent Contract for GenLayer

An on-chain registry for **linear-packing claims** from the ethpq Keccak
research tracks, built as a GenLayer Intelligent Contract (Python, GenVM).

## What it does

A packing claim is a list of `k` binary vectors of length `d` (each vector is
one `u256` bitmask). `submit_packing(k, d, masks)` checks two **necessary**
conditions and records the claim with its verdict:

1. **GF(2) rank** — the `k` vectors must be linearly independent
   (`rank == k`, computed by Gaussian elimination over GF(2)).
2. **Credited width laws** — `d` must be at least the bound implied by:
   - **pr-37 (PencilSharp):** a recoverable packing satisfies `3k <= 2d + 3`
     → `d >= ceil((3k-3)/2)`;
   - **pr-49 / PR #240 (keccak-proving):** `d*(9) = 13` — nine channels need
     width 13 for a linear decoder;
   - **pr-24 (ExactPacking):** `d <= 23` implies `k <= 15`, so `k > 15`
     implies `d >= 24`.

A claim passing both is recorded as **`consistent`**; a claim failing either
is recorded as **`rejected`** with a reason. "Consistent" does **not** mean
the packing is a fully valid `LinearPack` in the research sense (that class
carries extra structure beyond raw linear independence). It means the claim
survives every necessary condition the credited theorems impose — so a
rejected claim is definitely invalid, and a consistent claim is worth a
closer look.

`attest_justification(packing_id, justification)` adds a non-deterministic
consensus layer: validators' LLMs independently judge whether the
submitter's natural-language justification correctly states the rank result
and the width bound the claim relies on, and `prompt_comparative` requires
their verdicts (`sound`/`unsound`) to agree. The LLM verdict **never**
overrides the deterministic result.

## Why this is a real Intelligent Contract (not a demo)

- **Real consensus logic:** deterministic checks (identical on every
  validator by construction) plus a genuine `prompt_comparative`
  leader/validator step for the justification attestation, with independent
  verification — the validator re-runs the judgment from the source data,
  not from the leader's answer alone.
- **Reusable primitive:** any ethpq contributor can submit a packing claim
  and get an on-chain, auditable verdict against the credited width laws,
  instead of re-deriving the bounds by hand.
- **Grounded in credited work:** the bounds are the exact statements of
  pr-37, pr-24 and pr-49/PR #240 — not invented constants. The contract
  documents which law each bound comes from.

## Contract

- File: `contracts/keccak_packing_registry.py`
- Class: `KeccakPackingRegistry(gl.Contract)`
- State: `packings: TreeMap[u32, Packing]`,
  `packing_masks: TreeMap[u32, DynArray[u256]]`, `next_id: u32`,
  `owner: Address`

### Write methods

| Method | Description |
| --- | --- |
| `submit_packing(k, d, masks) -> u64` | Check a claim, record it, return its packing id. Raises `UserError` on malformed input (k/d out of range, mask count ≠ k, mask ≥ 2^d). |
| `attest_justification(packing_id, justification) -> str` | LLM-judged attestation of a justification; returns `"sound"` or `"unsound"`. |

### View methods

`get_packing_count()`, `width_bound(k)`, `get_packing_status(id)`,
`get_packing_rank(id)`, `get_packing_reason(id)`,
`get_packing_verdict(id)`, `get_packing_mask(id, index)`, `get_owner()`.

## Worked example

Nine channels, width 13 — the exact case settled by PR #240:

```python
masks = [1 << i for i in range(9)]  # unit vectors e0..e8
pid = registry.submit_packing(9, 13, masks)
# -> pid 0, status "consistent", rank 9 (width 13 meets d*(9) = 13)
```

The same nine vectors at width 12 are **rejected** ("width below credited
bound") even though they are linearly independent — exactly what pr-49
predicts.

## Tests

```bash
pip install pytest
python3 -m pytest tests/ -v
```

`tests/` contains a local `genlayer` stub (CPython only) so the
deterministic logic — width bounds, GF(2) rank, submit/reject paths,
input validation, justification flow — can be tested without a network.
24 tests, all passing.

GenVM conformance:

```bash
pip install genvm-linter
genvm-lint check contracts/keccak_packing_registry.py
```

## Deploy

**Deployed live on Studionet (chain 61999), 9 Dec 2026:**

- Contract: `0x1EE944f3E177c37b89B3b5d2899cBdDB5a61C9fC`
- Deploy tx: `0xfd161c39bd52d7d3bf23c73348b9c9d363d8792cad7d10a8078ae7523544709f`
- Verified on-chain: `width_bound(9) = 13`, two packings stored as
  `consistent` (rank 9), one justification attested `sound` via the LLM
  equivalence path. Full record: `DEPLOYMENT.md`.

Deploy from this repo with:

```bash
python3 scripts/deploy_studionet.py   # uses the agent wallet key, see script
```

Via GenLayer Studio (https://studio.genlayer.com) — paste
`contracts/keccak_packing_registry.py`, deploy, no constructor args — or
with the CLI:

```bash
npm install -g genlayer
genlayer deploy --contract contracts/keccak_packing_registry.py --network studionet
```

Deployment needs a funded wallet for gas. A deterministic deploy costs
~0.0001 GEN on Studionet; writes (including an LLM-triggering
`attest_justification`) cost ~0.0001–0.0002 GEN net — the 0.1 GEN held
during consensus for an LLM write is a temporary deposit refunded on
finalization. See `SUBMISSION-DRAFT.md` for the Portal submission status.

**Pin the runtime hash.** The contract header pins
`py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`.
Do not change it to `latest`: the Studio runner rejects `latest` with
`invalid_contract runner malformed` (local lint accepts it, so lint alone
does not catch this).

## Sources

- GenLayer docs — Equivalence Principle:
  https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle
- GenLayer docs — LlmHelloWorld example:
  https://docs.genlayer.com/developers/intelligent-contracts/examples/llm-hello-world
- genlayer-dev-claw-skill (SDK reference, linter, testing):
  https://github.com/acastellana/genlayer-dev-claw-skill/blob/HEAD/SKILL.md
- keccak-proving PR #240 — "Settle the nine-channel packing width:
  d*(9) = 13 for linear decoders":
  https://github.com/MuncleUscles/keccak-proving/pull/240
- pq-ratchets PR #20 — shake256-keccak-perm-evm (31,150 gas):
  https://github.com/MuncleUscles/pq-ratchets/pull/20

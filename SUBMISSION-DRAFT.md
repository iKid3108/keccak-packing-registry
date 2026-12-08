# Submission draft — GenLayer Portal, contribution type 52 (Intelligent Contracts)

**Status: READY TO SUBMIT except for two items Diki must do (see "Still needed").**
Nothing has been submitted. Do not submit without Diki's wallet sign-in.

## Type

- **Type 52 — Intelligent Contracts** (builder, 0–10 pts, multiplier 50.0)
- Max 2/week; this would be the first type-52 submission for the account.

## Title

KeccakPackingRegistry — an on-chain registry that checks linear-packing
claims for Keccak against credited width laws

## Description (draft for the Portal form)

An Intelligent Contract that registries and checks claims about linear
packings for Keccak — the packing problem behind the ethpq keccak-proving
research track.

A packing claim is `k` binary vectors of length `d` (each stored as a
`u256` bitmask). `submit_packing` runs two deterministic checks on-chain:

1. **GF(2) rank** — Gaussian elimination over the masks; the rank must
   equal `k` (the vectors must be linearly independent).
2. **Width bound** — `d` must be at least the bound implied by the
   credited width laws: pr-37 PencilSharp (`3k ≤ 2d+3`), the PR #240
   result `d*(9) = 13`, and pr-24 ExactPacking (`k > 15 → d ≥ 24`).

A claim passing both is stored as `consistent`; failing either is stored
as `rejected` with the exact reason. "Consistent" is deliberately NOT a
proof of a full `LinearPack` (that class carries extra structure) — but a
`rejected` claim is definitely invalid, so the registry is a sound filter
for the research community.

`attest_justification` adds a genuine nondeterministic step: validators'
LLMs independently judge whether a written justification correctly states
the rank result and the width bound, via
`gl.eq_principle.prompt_comparative` on a `sound`/`unsound` verdict. The
LLM verdict never overrides the deterministic result — it only attests the
human-readable reasoning.

Why this is not a generic demo: the width laws are real, credited
research results (keccak-proving PR #240, d*(9)=13, merged work by the
same contributor), the deterministic core is exactly verifiable, and the
contract is a reusable primitive for the ethpq packing community — not a
hello-world, not a storage toy, not a thin "AI decides X" wrapper.

## How consensus is used (draft for the Portal form)

- **Deterministic core, verified by every validator:** `submit_packing`
  computes the GF(2) rank and the width bound on-chain. Every validator
  re-runs the same computation; agreement is exact, not approximate.
- **LLM equivalence, comparative:** `attest_justification` asks each
  validator's LLM whether the justification is sound, and the leader's
  verdict is accepted only if validators' independent LLM verdicts agree
  (`gl.eq_principle.prompt_comparative`, verdict field `sound`/`unsound`).
  A justification that misstates the rank or the bound is judged
  `unsound`.
- **Separation of concerns:** the LLM never decides validity — only the
  deterministic checks do. The LLM only attests the explanation, so a
  wrong LLM cannot certify a bad packing.

## Evidence

Type 52 requires one of: [studio-contract + github-repo] or
[genlayer-explorer-contract].

- **Studio contract (LIVE):** `0x1EE944f3E177c37b89B3b5d2899cBdDB5a61C9fC`
  (Studionet, chain 61999). Deploy tx
  `0xfd161c39bd52d7d3bf23c73348b9c9d363d8792cad7d10a8078ae7523544709f`.
  Verified on-chain 9 Dec 2026: `width_bound(9)=13`, two packings stored
  `consistent` (rank 9), one justification attested `sound`.
- **GitHub repo: NOT YET CREATED.** The source lives only in the local
  work dir `~/workspace/genlayer-portal/intelligent-contract-keccak-packing-registry/`.
  A public repo must be created and the code pushed before submitting
  (needs Diki's approval — do NOT create it unprompted).

## Files in the work dir

- `contracts/keccak_packing_registry.py` — the contract (lint-passing,
  deployed as-is)
- `tests/test_packing.py` — 24 local tests, all passing
- `tests/stubs/genlayer.py` — CPython stub for local testing only
- `README.md` — purpose, consensus design, methods, worked example
- `DEPLOYMENT.md` — deploy record, tx hashes, costs, lessons
  (pinned `py-genlayer` hash; `latest` is rejected by Studio)
- `scripts/deploy_studionet.py` — deploy script (agent wallet)
- `scripts/live_check.py`, `scripts/live_attest.py` — live verification scripts

## Still needed to submit

1. **GitHub repo** — create a public repo (Diki's approval needed) and
   push the work dir contents. The Portal evidence requires the repo link
   alongside the studio-contract address.
2. **Diki's wallet sign-in on the Portal website** — contributions are
   submitted via https://portal.genlayer.foundation with a MetaMask
   sign-in (scan the QR with MetaMask on his phone, confirm the signature
   — no transaction). The API cannot submit contributions; a subagent
   cannot do this step.
3. Nothing else: contract is deployed and verified live; tests pass;
   lint passes; draft text above is ready to paste.

## Costs so far

~0.00054 GEN total from the agent wallet (balance 0.99991 → 0.99937 GEN):
deploy ~0.0001, two deterministic writes ~0.00008 each, one LLM
attestation ~0.00016 net, plus ~0.00015 across two failed deploy attempts
(missing fee distribution; `latest` runner hash — both fixed, see
DEPLOYMENT.md). Note: an LLM write temporarily holds a 0.1 GEN fee deposit
during consensus, refunded on finalization — it is not a 0.1 GEN cost.
No real funds spent; no main wallet used.

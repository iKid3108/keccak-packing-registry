# v0.1.0
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""KeccakPackingRegistry — an on-chain registry for linear-packing claims.

Context
-------
This contract encodes, as executable checks, the credited width laws of the
ethpq Keccak research tracks:

* pr-37 (PencilSharp):  a recoverable linear packing satisfies 3k <= 2d + 3.
* pr-24 (ExactPacking):  d <= 23 implies k <= 15 (so k > 15 implies d >= 24).
* pr-49 / PR #240 (keccak-proving, "Settle the nine-channel packing width"):
  d*(9) = 13 — nine channels need width 13 for a linear decoder.

A submitted claim is a list of k binary vectors of length d (each vector is
one u256 bitmask). The contract checks two NECESSARY conditions:

1. GF(2) rank: the k vectors must be linearly independent (rank == k).
2. Width laws: d must be at least the bound implied by the three laws above.

A claim passing both is recorded as "consistent". A claim failing either is
recorded as "rejected" with a reason. "Consistent" does NOT mean the packing
is a fully valid LinearPack in the research sense (that class carries extra
structure beyond raw linear independence); it means the claim survives every
necessary condition the credited theorems impose — so a rejected claim is
definitely invalid, and a consistent claim is worth a closer look.

Consensus design
----------------
The core checks are purely deterministic, so every validator computes the
identical result; no equivalence principle is needed for them (deterministic
execution is identical on all nodes by construction).

On top of that, `attest_justification` adds a genuine non-deterministic
consensus step: validators' LLMs independently judge whether the submitter's
natural-language justification correctly describes the packing's rank result
and the width bound it relies on, and `prompt_comparative` requires their
verdicts (sound/unsound) to agree. The LLM verdict NEVER overrides the
deterministic result — it is an additional attestation layer only.
"""

from genlayer import *
import json
from dataclasses import dataclass

MAX_K = u32(32)
MAX_D = u32(64)
MAX_JUSTIFICATION_CHARS = 2000


@allow_storage
@dataclass
class Packing:
    k: u32
    d: u32
    rank: u32
    submitter: Address
    status: str
    reason: str
    justification: str
    justification_verdict: str


def _parse_llm_json(raw):
    """Parse LLM response — handles both string and dict returns."""
    if isinstance(raw, dict):
        return raw
    s = str(raw).strip()
    s = s.replace("```json", "").replace("```", "").strip()
    start = s.find("{")
    end = s.rfind("}") + 1
    if start >= 0 and end > start:
        s = s[start:end]
    s = s.replace("'", '"')
    return json.loads(s)


def _width_bound(k: u32) -> u32:
    """Minimum width d implied by the credited width laws for k channels.

    pr-37 (PencilSharp): Recoverable k d -> 3k <= 2d + 3,
        so d >= ceil((3k - 3) / 2) = (3k - 2) // 2.
    pr-49 / PR #240: d*(9) = 13.
    pr-24 (ExactPacking): d <= 23 -> k <= 15, so k > 15 -> d >= 24.
    Rank alone also needs d >= k.
    """
    bound = k
    b37 = (u32(3) * k - u32(2)) // u32(2)
    if b37 > bound:
        bound = b37
    if k == u32(9) and u32(13) > bound:
        bound = u32(13)
    if k > u32(15) and u32(24) > bound:
        bound = u32(24)
    return bound


def _rank_gf2(rows, width: u32) -> u32:
    """Rank over GF(2) of a list of u256 bitmasks, by Gaussian elimination.

    `rows` is any indexable collection of u256 values; only the lowest
    `width` bits of each mask are considered.
    """
    work = [r for r in rows]
    n = u32(len(work))
    rank = u32(0)
    r = u32(0)
    col = u32(0)
    while col < width and r < n:
        pivot = u32(0)
        found = False
        i = r
        while i < n:
            if (work[i] >> col) & u256(1) == u256(1):
                pivot = i
                found = True
                break
            i += u32(1)
        if not found:
            col += u32(1)
            continue
        tmp = work[r]
        work[r] = work[pivot]
        work[pivot] = tmp
        j = r + u32(1)
        while j < n:
            if (work[j] >> col) & u256(1) == u256(1):
                work[j] = work[j] ^ work[r]
            j += u32(1)
        rank += u32(1)
        r += u32(1)
        col += u32(1)
    return rank


class KeccakPackingRegistry(gl.Contract):
    packings: TreeMap[u32, Packing]
    packing_masks: TreeMap[u32, DynArray[u256]]
    next_id: u32
    owner: Address

    def __init__(self):
        self.owner = gl.message.sender_address
        self.next_id = u32(0)

    @gl.public.write
    def submit_packing(self, k: u32, d: u32, masks: DynArray[u256]) -> u32:
        if k == u32(0) or k > MAX_K:
            raise gl.vm.UserError("[EXPECTED] k must be between 1 and 32")
        if d == u32(0) or d > MAX_D:
            raise gl.vm.UserError("[EXPECTED] d must be between 1 and 64")
        if u32(len(masks)) != k:
            raise gl.vm.UserError("[EXPECTED] masks length must equal k")
        limit = u256(1) << d
        i = u32(0)
        while i < k:
            if masks[i] >= limit:
                raise gl.vm.UserError("[EXPECTED] mask exceeds width d")
            i += u32(1)
        rank = _rank_gf2(masks, d)
        bound = _width_bound(k)
        if rank < k:
            status = "rejected"
            reason = "rank deficient: vectors are linearly dependent over GF(2)"
        elif d < bound:
            status = "rejected"
            reason = "width below credited bound"
        else:
            status = "consistent"
            reason = "passes GF(2) rank check and all credited width laws"
        pid = self.next_id
        self.packings[pid] = Packing(
            k=k,
            d=d,
            rank=rank,
            submitter=gl.message.sender_address,
            status=status,
            reason=reason,
            justification="",
            justification_verdict="pending",
        )
        self.packing_masks[pid] = masks
        self.next_id = pid + u32(1)
        return pid

    @gl.public.write
    def attest_justification(self, packing_id: u32, justification: str) -> str:
        if packing_id >= self.next_id:
            raise gl.vm.UserError("[EXPECTED] unknown packing id")
        if len(justification) == 0 or len(justification) > MAX_JUSTIFICATION_CHARS:
            raise gl.vm.UserError(
                "[EXPECTED] justification must be 1-2000 characters"
            )
        packing = self.packings[packing_id]
        summary = json.dumps(
            {
                "k": int(packing.k),
                "d": int(packing.d),
                "rank": int(packing.rank),
                "status": packing.status,
                "reason": packing.reason,
                "width_bound": int(_width_bound(packing.k)),
            }
        )
        summary_copy = summary
        just_copy = justification

        def get_judgment():
            prompt = (
                "You are judging a justification for a Keccak linear-packing claim. "
                f"Recorded check result: {summary_copy}. "
                f"Submitter justification: {just_copy}. "
                "Answer sound only if the justification correctly states the rank result "
                "and the width bound the claim relies on, and agrees with the recorded "
                "check outcome. Otherwise answer unsound. "
                'Respond ONLY with JSON: {"verdict": "sound" or "unsound", '
                '"reason": "<one sentence>"}.'
            )
            raw = gl.nondet.exec_prompt(prompt)
            return _parse_llm_json(raw)

        verdict_obj = gl.eq_principle.prompt_comparative(
            get_judgment,
            "The verdict field (sound/unsound) must match",
        )
        verdict = verdict_obj.get("verdict", "unsound")
        if verdict != "sound" and verdict != "unsound":
            verdict = "unsound"
        packing.justification = justification
        packing.justification_verdict = verdict
        self.packings[packing_id] = packing
        return verdict

    @gl.public.view
    def get_packing_count(self) -> u32:
        return self.next_id

    @gl.public.view
    def width_bound(self, k: u32) -> u32:
        return _width_bound(k)

    @gl.public.view
    def get_packing_status(self, packing_id: u32) -> str:
        if packing_id >= self.next_id:
            raise gl.vm.UserError("[EXPECTED] unknown packing id")
        return self.packings[packing_id].status

    @gl.public.view
    def get_packing_rank(self, packing_id: u32) -> u32:
        if packing_id >= self.next_id:
            raise gl.vm.UserError("[EXPECTED] unknown packing id")
        return self.packings[packing_id].rank

    @gl.public.view
    def get_packing_reason(self, packing_id: u32) -> str:
        if packing_id >= self.next_id:
            raise gl.vm.UserError("[EXPECTED] unknown packing id")
        return self.packings[packing_id].reason

    @gl.public.view
    def get_packing_verdict(self, packing_id: u32) -> str:
        if packing_id >= self.next_id:
            raise gl.vm.UserError("[EXPECTED] unknown packing id")
        return self.packings[packing_id].justification_verdict

    @gl.public.view
    def get_packing_mask(self, packing_id: u32, index: u32) -> u256:
        if packing_id >= self.next_id:
            raise gl.vm.UserError("[EXPECTED] unknown packing id")
        if index >= self.packings[packing_id].k:
            raise gl.vm.UserError("[EXPECTED] mask index out of range")
        return self.packing_masks[packing_id][index]

    @gl.public.view
    def get_owner(self) -> Address:
        return self.owner

"""Tests for KeccakPackingRegistry — deterministic logic under a local stub.

Run:  python3 -m pytest tests/ -v        (from the project root)
The `genlayer` stub in tests/stubs emulates only the CPython-visible surface
of the SDK; GenVM conformance is checked separately with `genvm-lint`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "stubs"))
sys.path.insert(0, str(Path(__file__).parent.parent / "contracts"))

import pytest  # noqa: E402

import genlayer  # noqa: E402  (the stub)
from keccak_packing_registry import (  # noqa: E402
    KeccakPackingRegistry,
    _rank_gf2,
    _width_bound,
    _parse_llm_json,
)


# ---------------------------------------------------------------- helpers
def unit_vectors(k):
    """k unit vectors e0..e(k-1) as u256 masks — trivially independent."""
    return [genlayer.u256(1) << genlayer.u32(i) for i in range(k)]


@pytest.fixture()
def registry():
    c = KeccakPackingRegistry.__new__(KeccakPackingRegistry)
    c.packings = {}
    c.packing_masks = {}
    c.next_id = genlayer.u32(0)
    c.owner = genlayer.Address("0x9a84f56EAf9cbd357f2698f7BDEf645319d80cC7")
    return c


# ---------------------------------------------------------------- width bound
@pytest.mark.parametrize(
    "k,expected",
    [
        (1, 1),    # rank needs d >= k
        (2, 2),
        (3, 3),    # pr-37: (9-2)//2 = 3
        (5, 6),    # pr-37: (15-2)//2 = 6
        (9, 13),   # pr-49 / PR #240: d*(9) = 13
        (10, 14),  # pr-37: (30-2)//2 = 14
        (15, 21),  # pr-37: (45-2)//2 = 21
        (16, 24),  # pr-37 gives 23, pr-24 (k>15 -> d>=24) gives 24
        (20, 29),  # pr-37: (60-2)//2 = 29
    ],
)
def test_width_bound(k, expected):
    assert int(_width_bound(genlayer.u32(k))) == expected


# ---------------------------------------------------------------- GF(2) rank
def test_rank_identity():
    assert int(_rank_gf2(unit_vectors(9), genlayer.u32(13))) == 9


def test_rank_duplicate_reduces_rank():
    masks = unit_vectors(4) + [genlayer.u256(1)]  # e0 twice
    assert int(_rank_gf2(masks, genlayer.u32(8))) == 4


def test_rank_zero_vector():
    masks = [genlayer.u256(0), genlayer.u256(1), genlayer.u256(2)]
    assert int(_rank_gf2(masks, genlayer.u32(8))) == 2


def test_rank_dependent_triple():
    # 0b011, 0b101, 0b110 are dependent (x ^ y == z)
    masks = [genlayer.u256(0b011), genlayer.u256(0b101), genlayer.u256(0b110)]
    assert int(_rank_gf2(masks, genlayer.u32(8))) == 2


def test_rank_empty():
    assert int(_rank_gf2([], genlayer.u32(8))) == 0


# ---------------------------------------------------------------- submit_packing
def test_submit_consistent_nine_channel_width_13(registry):
    pid = registry.submit_packing(
        genlayer.u32(9), genlayer.u32(13), unit_vectors(9)
    )
    assert int(pid) == 0
    assert registry.get_packing_status(genlayer.u32(0)) == "consistent"
    assert int(registry.get_packing_rank(genlayer.u32(0))) == 9
    assert "width laws" in registry.get_packing_reason(genlayer.u32(0))
    assert int(registry.get_packing_count()) == 1
    assert int(registry.get_packing_mask(genlayer.u32(0), genlayer.u32(3))) == 8


def test_submit_rejected_below_credited_bound(registry):
    # k=9, d=12: vectors are independent, but pr-49/PR #240 says d*(9)=13.
    pid = registry.submit_packing(
        genlayer.u32(9), genlayer.u32(12), unit_vectors(9)
    )
    assert registry.get_packing_status(genlayer.u32(pid)) == "rejected"
    assert "below credited bound" in registry.get_packing_reason(genlayer.u32(pid))
    assert int(registry.get_packing_rank(genlayer.u32(pid))) == 9


def test_submit_rejected_rank_deficient(registry):
    masks = unit_vectors(4) + [genlayer.u256(1)]  # 5 masks, rank 4
    pid = registry.submit_packing(genlayer.u32(5), genlayer.u32(8), masks)
    assert registry.get_packing_status(genlayer.u32(pid)) == "rejected"
    assert "rank deficient" in registry.get_packing_reason(genlayer.u32(pid))
    assert int(registry.get_packing_rank(genlayer.u32(pid))) == 4


def test_submit_rejects_bad_inputs(registry):
    with pytest.raises(genlayer.gl.vm.UserError):
        registry.submit_packing(genlayer.u32(0), genlayer.u32(8), [])
    with pytest.raises(genlayer.gl.vm.UserError):
        registry.submit_packing(genlayer.u32(33), genlayer.u32(8), [])
    with pytest.raises(genlayer.gl.vm.UserError):
        registry.submit_packing(genlayer.u32(2), genlayer.u32(65), [])
    with pytest.raises(genlayer.gl.vm.UserError):
        # length mismatch
        registry.submit_packing(genlayer.u32(3), genlayer.u32(8), unit_vectors(2))
    with pytest.raises(genlayer.gl.vm.UserError):
        # mask exceeds width: bit 8 set while d == 8
        registry.submit_packing(
            genlayer.u32(1), genlayer.u32(8), [genlayer.u256(1 << 8)]
        )


def test_views_reject_unknown_id(registry):
    with pytest.raises(genlayer.gl.vm.UserError):
        registry.get_packing_status(genlayer.u32(99))
    with pytest.raises(genlayer.gl.vm.UserError):
        registry.get_packing_mask(genlayer.u32(0), genlayer.u32(0))


# ---------------------------------------------------------------- justification
def test_attest_justification_sound(registry):
    registry.submit_packing(genlayer.u32(9), genlayer.u32(13), unit_vectors(9))
    verdict = registry.attest_justification(
        genlayer.u32(0),
        "Nine unit vectors are independent, so rank is 9; width 13 meets the "
        "credited bound d*(9)=13 from PR #240.",
    )
    assert verdict == "sound"
    assert registry.get_packing_verdict(genlayer.u32(0)) == "sound"


def test_attest_justification_rejects_bad_input(registry):
    registry.submit_packing(genlayer.u32(2), genlayer.u32(2), unit_vectors(2))
    with pytest.raises(genlayer.gl.vm.UserError):
        registry.attest_justification(genlayer.u32(0), "")
    with pytest.raises(genlayer.gl.vm.UserError):
        registry.attest_justification(genlayer.u32(7), "some text")


# ---------------------------------------------------------------- llm json helper
def test_parse_llm_json_dict_passthrough():
    assert _parse_llm_json({"verdict": "sound"}) == {"verdict": "sound"}


def test_parse_llm_json_fenced_string():
    raw = '```json\n{"verdict": "unsound", "reason": "x"}\n```'
    assert _parse_llm_json(raw) == {"verdict": "unsound", "reason": "x"}


def test_parse_llm_json_single_quotes():
    assert _parse_llm_json("{'verdict': 'sound'}") == {"verdict": "sound"}

"""Direct-mode end-to-end tests: the real contract runs in the GenVM
direct runner (no simulator, no Docker, no network).

Run:  python3 -m pytest tests-direct/ -v
"""

import pytest


@pytest.fixture()
def registry(direct_deploy):
    return direct_deploy("contracts/keccak_packing_registry.py")


def test_deploy_and_owner(registry, direct_owner):
    assert registry.get_packing_count() == 0
    assert registry.get_owner() == direct_owner


def test_width_bound_view(registry):
    assert registry.width_bound(9) == 13
    assert registry.width_bound(10) == 14
    assert registry.width_bound(16) == 24


def test_submit_consistent_and_rejected(registry):
    unit9 = [1 << i for i in range(9)]
    pid = registry.submit_packing(9, 13, unit9)
    assert pid == 0
    assert registry.get_packing_status(0) == "consistent"
    assert registry.get_packing_rank(0) == 9
    assert registry.get_packing_count() == 1

    # Same vectors at width 12: independent, but below the credited bound.
    pid2 = registry.submit_packing(9, 12, unit9)
    assert pid2 == 1
    assert registry.get_packing_status(1) == "rejected"
    assert "below credited bound" in registry.get_packing_reason(1)

    # Rank-deficient: e0 twice.
    pid3 = registry.submit_packing(5, 8, [1, 2, 4, 8, 1])
    assert registry.get_packing_status(2) == "rejected"
    assert "rank deficient" in registry.get_packing_reason(2)


def test_submit_rejects_bad_input(registry):
    import gltest  # noqa: F401  (ensures plugin context)
    from genlayer_py.exceptions import GenLayerError  # noqa: F401

    with pytest.raises(Exception):
        registry.submit_packing(0, 8, [])
    with pytest.raises(Exception):
        registry.submit_packing(3, 8, [1, 2])  # length mismatch


def test_attest_justification_mocked_llm(registry, direct_vm):
    registry.submit_packing(9, 13, [1 << i for i in range(9)])
    # Judgment prompts contain "judging a justification"; the comparative
    # template call does not, so it falls through to the "true" mock.
    direct_vm.mock_llm(
        "judging a justification",
        '{"verdict": "sound", "reason": "rank and bound stated correctly"}',
    )
    direct_vm.mock_llm(".*", "true")
    verdict = registry.attest_justification(
        0,
        "Nine unit vectors are independent, so rank is 9; width 13 meets the "
        "credited bound d*(9)=13 from PR #240.",
    )
    assert verdict == "sound"
    assert registry.get_packing_verdict(0) == "sound"

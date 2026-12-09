import importlib.util
from pathlib import Path

from ask_study.stats import bootstrap_mean

spec = importlib.util.spec_from_file_location("analyze", Path(__file__).resolve().parents[1] / "scripts" / "analyze.py")
analyze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze)


def fake(asks_p2_k0: bool, asks_p3_k0: bool, n: int = 50) -> dict:
    asked = {}
    for i in range(n):
        uid = f"u{i}"
        for k in (0, 1, 2):
            asked[(uid, "P1", k)] = True
            asked[(uid, "P2", k)] = asks_p2_k0 if k == 0 else True
            asked[(uid, "P3", k)] = asks_p3_k0 if k == 0 else True
    return asked


def test_bootstrap_of_constant_has_zero_width():
    out = bootstrap_mean([1.0] * 20)
    assert out["estimate"] == out["ci_low"] == out["ci_high"] == 1.0


def test_gap_first_that_stops_over_asking_supports_h1_and_h2():
    result = analyze.analyze(fake(asks_p2_k0=True, asks_p3_k0=False))
    assert result["H1"]["supported"]
    assert result["H2a_drop_at_k0"]["met"] and result["H2b_noninferior_at_k_ge_1"]["met"]
    assert not result["H3"]["supported"]   # P2 asks at every k, so asking does not rise with k


def test_no_over_asking_fails_h1_and_passes_h3():
    result = analyze.analyze(fake(asks_p2_k0=False, asks_p3_k0=False))
    assert not result["H1"]["supported"] and result["H3"]["supported"]
    assert not result["H2a_drop_at_k0"]["met"]


def test_missing_calls_are_dropped_pairwise():
    asked = fake(True, False)
    del asked[("u0", "P3", 0)]
    assert analyze.analyze(asked)["H2a_drop_at_k0"]["n"] == 49

"""Paired example-level bootstrap (PREREGISTRATION.md section 6)."""

from __future__ import annotations

import numpy as np

N_BOOT = 2000
SEED = 20261209


def bootstrap_mean(values: list[float], n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Mean with a 95% percentile CI, resampling examples (one value per example)."""
    data = np.asarray(values, dtype=float)
    if data.size == 0:
        return {"n": 0, "estimate": None, "ci_low": None, "ci_high": None}
    rng = np.random.default_rng(seed)
    draws = data[rng.integers(0, data.size, size=(n_boot, data.size))].mean(axis=1)
    low, high = np.percentile(draws, [2.5, 97.5])
    return {"n": int(data.size), "estimate": float(data.mean()), "ci_low": float(low), "ci_high": float(high)}


def cohen_kappa(left: list[str], right: list[str]) -> float:
    """Cohen's kappa for two raters over the same items (used for matcher validation)."""
    if len(left) != len(right) or not left:
        raise ValueError("kappa needs two non-empty label lists of equal length")
    n = len(left)
    observed = sum(a == b for a, b in zip(left, right)) / n
    categories = set(left) | set(right)
    expected = sum((left.count(c) / n) * (right.count(c) / n) for c in categories)
    if expected == 1.0:
        return 1.0
    return (observed - expected) / (1.0 - expected)

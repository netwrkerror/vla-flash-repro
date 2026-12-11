"""Summary statistics, speedup-ratio confidence intervals, and success-rate intervals.

Pure Python (stdlib only), so results don't depend on a numpy version.

Conventions:
- Percentiles use linear interpolation between closest ranks: for sorted x[0..n-1],
  the p-th percentile sits at fractional index h = (n - 1) * p / 100. This is
  numpy.percentile's default ("linear") method.
- `std` is the sample standard deviation (n - 1 denominator); it is 0.0 when n == 1.
- A speedup ratio is baseline / treatment, so > 1 means the treatment is faster.
"""

from __future__ import annotations

import math
import random
import statistics
from collections.abc import Sequence


def percentile(sorted_xs: Sequence[float], p: float) -> float:
    """Linear-interpolation percentile of an already sorted, non-empty sequence."""
    if not sorted_xs:
        raise ValueError("percentile of empty sequence")
    if not 0.0 <= p <= 100.0:
        raise ValueError(f"p must be in [0, 100], got {p}")
    n = len(sorted_xs)
    h = (n - 1) * p / 100.0
    lo = math.floor(h)
    hi = min(lo + 1, n - 1)
    return float(sorted_xs[lo] + (h - lo) * (sorted_xs[hi] - sorted_xs[lo]))


def summarize(samples: Sequence[float]) -> dict[str, float | int]:
    """Return n, mean, std, p50, p90, p99, min, max for a non-empty sample list."""
    if len(samples) == 0:
        raise ValueError("summarize needs at least one sample")
    xs = sorted(float(x) for x in samples)
    n = len(xs)
    return {
        "n": n,
        "mean": statistics.fmean(xs),
        "std": statistics.stdev(xs) if n > 1 else 0.0,
        "p50": percentile(xs, 50),
        "p90": percentile(xs, 90),
        "p99": percentile(xs, 99),
        "min": xs[0],
        "max": xs[-1],
    }


def _stat(xs: Sequence[float], stat: str) -> float:
    if stat == "mean":
        return statistics.fmean(xs)
    if stat == "median":
        return statistics.median(xs)
    raise ValueError(f"unknown stat {stat!r}; use 'mean' or 'median'")


def bootstrap_ratio_ci(
    baseline: Sequence[float],
    treatment: Sequence[float],
    *,
    stat: str = "mean",
    n_boot: int = 10_000,
    confidence: float = 0.95,
    seed: int = 0,
) -> dict[str, float | int | str]:
    """Percentile-bootstrap CI for stat(baseline) / stat(treatment).

    Resamples each group independently, with replacement. This assumes the samples
    within each group are exchangeable. Requests within one episode are correlated,
    so for the final verdict, resample whole episodes (pass per-episode means) rather
    than individual requests.
    """
    if not baseline or not treatment:
        raise ValueError("both groups need at least one sample")
    rng = random.Random(seed)
    b = [float(x) for x in baseline]
    t = [float(x) for x in treatment]
    point = _stat(b, stat) / _stat(t, stat)
    ratios = []
    for _ in range(n_boot):
        bs = rng.choices(b, k=len(b))
        ts = rng.choices(t, k=len(t))
        ratios.append(_stat(bs, stat) / _stat(ts, stat))
    ratios.sort()
    alpha = (1.0 - confidence) / 2.0
    return {
        "ratio": point,
        "lo": percentile(ratios, 100.0 * alpha),
        "hi": percentile(ratios, 100.0 * (1.0 - alpha)),
        "confidence": confidence,
        "stat": stat,
        "n_boot": n_boot,
        "seed": seed,
        "n_baseline": len(b),
        "n_treatment": len(t),
    }


def wilson_ci(k: int, n: int, confidence: float = 0.95) -> dict[str, float | int]:
    """Wilson score interval for a binomial proportion k / n."""
    if n <= 0 or not 0 <= k <= n:
        raise ValueError(f"need 0 <= k <= n and n > 0, got k={k}, n={n}")
    z = statistics.NormalDist().inv_cdf(1.0 - (1.0 - confidence) / 2.0)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return {
        "k": k,
        "n": n,
        "rate": p,
        # Exact at the edges: centre - half cancels to ~1e-17, not 0, on some libm builds.
        "lo": 0.0 if k == 0 else max(0.0, centre - half),
        "hi": 1.0 if k == n else min(1.0, centre + half),
        "confidence": confidence,
    }

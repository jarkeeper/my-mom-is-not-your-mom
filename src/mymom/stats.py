"""The statistics the study reports. Standard library only.

- `wilson`: the Wilson score interval for a proportion.
- `mcnemar_exact`: the exact two-sided McNemar test from the two discordant counts.
- `paired_bootstrap`: a percentile interval for a paired difference, resampling whole units.
- `pct`: a percentage rounded half up to one decimal (the convention every table uses).
"""

from __future__ import annotations

import math
import random
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable, Sequence

Z95 = 1.959963984540054


def wilson(successes: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for successes out of n. (0, 1) when n is 0."""
    if n < 0 or successes < 0 or successes > n:
        raise ValueError(f"bad counts: {successes} of {n}")
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value from the discordant counts b and c (binomial, p = 1/2)."""
    if b < 0 or c < 0:
        raise ValueError("discordant counts must be non-negative")
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def paired_bootstrap(
    units: Sequence[object],
    statistic: Callable[[Sequence[object]], float],
    resamples: int = 10_000,
    seed: int = 20261213,
    level: float = 0.95,
) -> tuple[float, float, float]:
    """The statistic on all units and a percentile interval from resampling whole units with replacement."""
    if not units:
        raise ValueError("no units")
    rng = random.Random(seed)
    n = len(units)
    values = sorted(statistic([units[rng.randrange(n)] for _ in range(n)]) for _ in range(resamples))
    lo = values[int(math.floor((1 - level) / 2 * resamples))]
    hi = values[min(resamples - 1, int(math.ceil((1 + level) / 2 * resamples)) - 1)]
    return (statistic(units), lo, hi)


def pct(numerator: int, denominator: int) -> str:
    """A percentage with one decimal, rounded half up (39 of 48 gives 81.3)."""
    if denominator == 0:
        return "n/a"
    value = Decimal(numerator * 100) / Decimal(denominator)
    return str(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

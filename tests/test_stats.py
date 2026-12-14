import pytest

from mymom import stats


def test_wilson_matches_known_values():
    lo, hi = stats.wilson(15, 30)
    assert lo == pytest.approx(0.3315, abs=1e-4)
    assert hi == pytest.approx(0.6685, abs=1e-4)
    lo, hi = stats.wilson(0, 30)
    assert lo == 0.0
    assert hi == pytest.approx(0.1135, abs=1e-4)


def test_wilson_rejects_bad_counts():
    with pytest.raises(ValueError):
        stats.wilson(5, 3)


def test_mcnemar_exact():
    assert stats.mcnemar_exact(0, 0) == 1.0
    assert stats.mcnemar_exact(5, 0) == pytest.approx(0.0625)
    assert stats.mcnemar_exact(6, 0) == pytest.approx(0.03125)
    assert stats.mcnemar_exact(3, 3) == 1.0
    assert stats.mcnemar_exact(2, 8) == pytest.approx(0.109375)


def test_paired_bootstrap_is_seeded_and_brackets_the_estimate():
    units = [1] * 30 + [0] * 70
    mean = lambda xs: sum(xs) / len(xs)  # noqa: E731
    a = stats.paired_bootstrap(units, mean, resamples=2000)
    b = stats.paired_bootstrap(units, mean, resamples=2000)
    assert a == b
    est, lo, hi = a
    assert est == pytest.approx(0.3)
    assert lo < est < hi


def test_pct_rounds_half_up():
    assert stats.pct(39, 48) == "81.3"
    assert stats.pct(233, 1612) == "14.5"
    assert stats.pct(1, 0) == "n/a"

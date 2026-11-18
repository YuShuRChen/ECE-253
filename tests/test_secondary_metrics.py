import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.secondary_metrics import (bootstrap_mean_ci, holm, mcnemar_exact, sign_flip_p,  # noqa: E402
                                        true_ball_confidence)


def test_true_ball_confidence_takes_best_overlapping_box_or_zero():
    ref = [0, 0, 10, 10]
    assert true_ball_confidence([[0, 0, 10, 10], [1, 1, 10, 10], [50, 50, 60, 60]], [0.3, 0.6, 0.9], ref) == 0.6
    assert true_ball_confidence([[50, 50, 60, 60]], [0.9], ref) == 0.0


def test_mcnemar_exact_matches_binomial_tail():
    assert mcnemar_exact(0, 0) == 1.0
    # 0 vs 11 discordant: p = 2 * 0.5**11
    assert mcnemar_exact(0, 11) == pytest.approx(2 / 2 ** 11)
    assert mcnemar_exact(3, 12) == pytest.approx(2 * sum(math.comb(15, i) for i in range(4)) / 2 ** 15)
    assert mcnemar_exact(5, 5) == 1.0


def test_bootstrap_is_deterministic_and_brackets_the_mean():
    d = [0.1, -0.2, 0.05, 0.3, -0.1, 0.0, 0.2, -0.05]
    a, b = bootstrap_mean_ci(d, n=2000), bootstrap_mean_ci(d, n=2000)
    assert a == b and a[0] <= sum(d) / len(d) <= a[1]


def test_sign_flip_detects_consistent_shift_and_not_symmetric_noise():
    assert sign_flip_p([-0.2] * 20, n=2000) < 0.01
    assert sign_flip_p([0.1, -0.1] * 10, n=2000) > 0.5


def test_holm_is_monotone_and_capped():
    adj = holm([0.01, 0.04, 0.03, 0.5])
    assert adj[0] == pytest.approx(0.04) and adj[3] == 0.5 and all(a <= 1 for a in adj)
    assert adj[2] == pytest.approx(0.09) and adj[1] == pytest.approx(0.09)

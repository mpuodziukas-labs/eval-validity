import math
import random

import pytest

from evalvalidity import stats

CFG = {"alpha": 0.05, "power": 0.8, "max_mde": 0.08, "bootstrap_resamples": 2000,
       "ci_level": 0.95, "seed": 1}


def vecs(n10, n01, both, neither):
    a = [1] * n10 + [0] * n01 + [1] * both + [0] * neither
    b = [0] * n10 + [1] * n01 + [1] * both + [0] * neither
    return a, b


def test_mcnemar_known_value():
    a, b = vecs(8, 2, 45, 45)
    assert stats.mcnemar_exact(a, b) == pytest.approx(112 / 1024, abs=1e-15)


def test_mcnemar_ignores_concordant_pairs():
    a1, b1 = vecs(8, 2, 0, 0)
    a2, b2 = vecs(8, 2, 500, 500)
    assert stats.mcnemar_exact(a1, b1) == stats.mcnemar_exact(a2, b2)


def test_mcnemar_edges():
    assert stats.mcnemar_exact([1, 0], [1, 0]) == 1.0
    a, b = vecs(10, 0, 0, 0)
    assert stats.mcnemar_exact(a, b) == pytest.approx(2 / 1024, abs=1e-15)
    a, b = vecs(5, 5, 0, 0)
    assert stats.mcnemar_exact(a, b) == 1.0


def test_mcnemar_length_mismatch():
    with pytest.raises(ValueError):
        stats.mcnemar_exact([1, 0], [1])


def test_mcnemar_matches_scipy():
    st = pytest.importorskip("scipy.stats")
    rng = random.Random(5)
    for _ in range(25):
        n10, n01 = rng.randrange(0, 60), rng.randrange(0, 60)
        if n10 + n01 == 0:
            continue
        a, b = vecs(n10, n01, 3, 3)
        ref = st.binomtest(min(n10, n01), n10 + n01, 0.5).pvalue
        assert stats.mcnemar_exact(a, b) == pytest.approx(ref, abs=1e-9)


def test_bootstrap_preserves_pairing():
    a = [1, 0, 1, 1, 0, 1, 0, 0] * 5
    assert stats.paired_bootstrap_ci(a, list(a), seed=3, resamples=300) == (0.0, 0.0)


def test_bootstrap_deterministic_and_brackets_diff():
    a, b = vecs(30, 10, 100, 60)
    ci1 = stats.paired_bootstrap_ci(a, b, seed=9, resamples=2000)
    ci2 = stats.paired_bootstrap_ci(a, b, seed=9, resamples=2000)
    assert ci1 == ci2
    diff = (sum(a) - sum(b)) / len(a)
    assert ci1[0] < diff < ci1[1]


def test_mde_value_and_monotone():
    assert stats.mde(400, 0.2) == pytest.approx(0.062647, abs=1e-5)
    assert stats.mde(100, 0.2) > stats.mde(400, 0.2) > stats.mde(1600, 0.2)


def test_verdict_significant():
    a, b = vecs(80, 20, 200, 100)
    r = stats.evaluate_pair(a, b, CFG)
    assert r["verdict"] == "SIGNIFICANT"
    assert r["n10"] == 80 and r["n01"] == 20


def test_verdict_not_significant():
    a, b = vecs(30, 28, 200, 142)
    assert stats.evaluate_pair(a, b, CFG)["verdict"] == "NOT_SIGNIFICANT"


def test_verdict_underpowered_even_when_p_small():
    a, b = vecs(12, 1, 10, 7)
    r = stats.evaluate_pair(a, b, CFG)
    assert r["p_value"] < 0.05
    assert r["mde"] > CFG["max_mde"]
    assert r["verdict"] == "UNDERPOWERED"


def clustered_vectors(n_clusters=40, size=10, gap_clusters=0, wins=8):
    """Cluster j: a beats b on `wins` of 10 items in the first gap_clusters clusters."""
    a, b, cl = [], [], []
    for j in range(n_clusters):
        for i in range(size):
            win = j < gap_clusters and i < wins
            a.append(1 if win else i % 2)
            b.append(0 if win else i % 2)
            cl.append(j)
    return a, b, cl


def test_cluster_bootstrap_identity_clusters_equal_paired():
    a, b = vecs(30, 10, 100, 60)
    ident = list(range(len(a)))
    c = stats.cluster_bootstrap_ci(a, b, ident, seed=9, resamples=2000)
    p = stats.paired_bootstrap_ci(a, b, seed=9, resamples=2000)
    assert abs(c[0] - p[0]) < 1e-9 and abs(c[1] - p[1]) < 1e-9


def test_design_effect_identity_is_one():
    a, b = vecs(30, 10, 100, 60)
    assert stats.design_effect(a, b, list(range(len(a))), seed=9, resamples=2000) == 1.0


def test_cluster_ci_wider_when_gap_sits_in_few_clusters():
    a, b, cl = clustered_vectors(gap_clusters=3)
    lo, hi = stats.paired_bootstrap_ci(a, b, seed=3, resamples=2000)
    clo, chi = stats.cluster_bootstrap_ci(a, b, cl, seed=3, resamples=2000)
    assert chi - clo > hi - lo
    assert stats.design_effect(a, b, cl, seed=3, resamples=2000) > 2.0


def test_cluster_ci_length_mismatch():
    with pytest.raises(ValueError):
        stats.cluster_bootstrap_ci([1, 0], [0, 1], [0], seed=1, resamples=10)


def test_verdict_clustered_is_not_significant_clustered():
    a, b, cl = clustered_vectors(gap_clusters=3)
    r = stats.evaluate_pair(a, b, CFG, cl)
    assert r["p_value"] < 0.05 and r["ci_lo"] > 0
    assert r["cl_lo"] <= 0 <= r["cl_hi"]
    assert r["verdict"] == "NOT_SIGNIFICANT_CLUSTERED"
    assert r["design_effect"] > 2.0


def test_verdict_real_cluster_level_gap_stays_significant():
    a, b, cl = clustered_vectors(gap_clusters=30, wins=2)
    r = stats.evaluate_pair(a, b, CFG, cl)
    assert r["cl_lo"] > 0
    assert r["verdict"] == "SIGNIFICANT"


def test_verdict_without_clusters_unchanged_and_has_no_cluster_fields():
    a, b = vecs(80, 20, 200, 100)
    r = stats.evaluate_pair(a, b, CFG)
    assert r["verdict"] == "SIGNIFICANT" and "design_effect" not in r


def test_holm_hand_computed():
    got = stats.holm([0.01, 0.04, 0.03, 0.005])
    assert got == pytest.approx([0.03, 0.06, 0.06, 0.02], abs=1e-12)


def test_holm_monotone_capped_and_order_preserving():
    assert stats.holm([0.5, 0.9]) == [1.0, 1.0]
    assert stats.holm([0.02]) == [0.02]
    assert stats.holm([]) == []
    adj = stats.holm([0.001, 0.2, 0.0004, 0.04])
    order = sorted(range(4), key=lambda i: [0.001, 0.2, 0.0004, 0.04][i])
    assert [adj[i] for i in order] == sorted(adj)
    assert all(a >= p for a, p in zip(adj, [0.001, 0.2, 0.0004, 0.04]))


def test_evaluate_pair_uses_holm_p_for_significance():
    a, b = vecs(80, 20, 200, 100)
    assert stats.evaluate_pair(a, b, CFG, p_holm=0.2)["verdict"] == "NOT_SIGNIFICANT"
    r = stats.evaluate_pair(a, b, CFG, p_holm=1e-6)
    assert r["verdict"] == "SIGNIFICANT" and r["p_holm"] == 1e-6


def test_agreement_flag_both_directions():
    a, b = vecs(80, 20, 200, 100)
    assert stats.evaluate_pair(a, b, CFG)["agreement"] == "AGREE"
    a, b = vecs(30, 28, 200, 142)
    assert stats.evaluate_pair(a, b, CFG)["agreement"] == "AGREE"
    from evalvalidity import gen_data
    sn = gen_data.pair(303, 30, 0.80, 0.60, "small_n", True)
    r = stats.evaluate_pair(sn["a"], sn["b"], dict(CFG, seed=20261105, bootstrap_resamples=10000))
    assert r["ci_lo"] > 0 and r["p_value"] > 0.05 and r["agreement"] == "DISAGREE"


def _cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def test_clopper_pearson_upper_closed_form_and_edges():
    assert stats.clopper_pearson_upper(0, 50) == pytest.approx(1 - 0.05 ** (1 / 50), abs=1e-9)
    assert round(stats.clopper_pearson_upper(0, 50), 4) == 0.0582
    assert stats.clopper_pearson_upper(50, 50) == 1.0


def test_clopper_pearson_upper_solves_the_binomial_tail():
    for k, n in ((3, 20), (5, 20), (1, 60), (30, 60)):
        u = stats.clopper_pearson_upper(k, n)
        assert _cdf(k, n, u) == pytest.approx(0.05, abs=1e-9)
        assert u > k / n


def test_clopper_pearson_lower_all_recovered():
    assert stats.clopper_pearson_lower(10, 10) == pytest.approx(0.05 ** (1 / 10), abs=1e-9)
    assert round(stats.clopper_pearson_lower(10, 10), 3) == 0.741
    assert stats.clopper_pearson_lower(0, 10) == 0.0


def test_evaluate_pairs_missing_clusters_raises_named_error():
    a, b = vecs(5, 5, 20, 20)
    pairs = [{"name": "p1", "a": a, "b": b}, {"name": "p2", "a": a, "b": b, "independent": True},
             {"name": "p3", "a": a, "b": b, "clusters": list(range(len(a)))}]
    with pytest.raises(stats.MissingClusterIds) as e:
        stats.evaluate_pairs(pairs, CFG)
    assert e.value.names == ["p1"]
    out = stats.evaluate_pairs(pairs, CFG, assume_independent=True)
    assert [r["independence"] for r in out] == ["assumed", "assumed", "clusters"]

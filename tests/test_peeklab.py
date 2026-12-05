import math

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import sim, stats
from app.main import app

client = TestClient(app)


def test_normal_tail_and_critical_values():
    assert stats.z_crit(0.05) == pytest.approx(1.95996, abs=1e-4)
    assert stats.z_crit(0.01) == pytest.approx(2.57583, abs=1e-4)
    assert stats.p_two_sided(1.96) == pytest.approx(0.0500, abs=1e-3)


def test_z_stat_hand_computed():
    # A 100/1000 (10%), B 130/1000 (13%): pooled 0.115, se = sqrt(.115*.885*(2/1000))
    z = float(stats.z_stat(100, 1000, 130, 1000))
    assert z == pytest.approx(0.03 / math.sqrt(0.115 * 0.885 * 0.002), rel=1e-9)
    assert float(stats.z_stat(0, 100, 0, 100)) == 0.0
    assert float(stats.z_stat(100, 100, 100, 100)) == 0.0


def test_z_stat_sign_follows_b_minus_a():
    assert float(stats.z_stat(100, 1000, 80, 1000)) < 0 < float(stats.z_stat(80, 1000, 100, 1000))


def test_diff_ci_contains_difference_and_is_symmetric():
    lo, hi = stats.diff_ci(500, 5000, 560, 5000)
    assert lo < 0.012 < hi and (lo + hi) / 2 == pytest.approx(0.012, abs=1e-12)


def test_sample_size_matches_textbook_value():
    # 10% base, 10% relative lift, 95% / 80%: roughly 14,700 per arm
    assert 14000 < stats.sample_size_per_arm(0.10, 0.10) < 15500
    assert stats.sample_size_per_arm(0.10, 0.20) < stats.sample_size_per_arm(0.10, 0.10)
    with pytest.raises(ValueError):
        stats.sample_size_per_arm(0.10, 0.0)


def test_simulation_is_deterministic():
    a = sim.run(seed=3, sims=300, lift=0.1)
    b = sim.run(seed=3, sims=300, lift=0.1)
    assert a["results"] == b["results"] and a["paths"] == b["paths"]


def test_peeking_inflates_false_positives_and_fixed_stays_near_five_percent():
    r = sim.run(seed=11, sims=3000, lift=0.0)["results"]
    assert r["peek"]["declared_pct"] > 15
    assert 3.0 < r["fixed"]["declared_pct"] < 7.0
    assert r["bonferroni"]["declared_pct"] < 4.0
    assert 3.0 < r["obf"]["declared_pct"] < 7.0


def test_with_true_effect_peeking_stops_earlier_and_power_ordering():
    r = sim.run(seed=5, sims=2000, lift=0.2)["results"]
    assert r["peek"]["avg_stop_day"] < r["fixed"]["avg_stop_day"]
    assert r["bonferroni"]["declared_pct"] < r["obf"]["declared_pct"] + 3


def test_boundaries_shape():
    b = sim.boundaries(14)
    assert b["fixed"][:-1] == [None] * 13 and b["fixed"][-1] == pytest.approx(1.96, abs=0.01)
    assert b["bonferroni"][0] > b["peek"][0]
    assert b["obf"][0] > b["obf"][-1] > 1.9


def test_decide_uses_first_crossing():
    z = np.array([[0.0, 3.0, 0.0, 3.0]])
    hit, stop = sim.decide(z, 4)["peek"]
    assert bool(hit[0]) and int(stop[0]) == 2


def test_api_run_validation_and_shape():
    r = client.get("/api/run?lift=0.1&seed=2").json()
    assert set(r["results"]) == set(sim.POLICIES) and len(r["paths"]) == 12 and len(r["paths"][0]) == 14
    for q in ("lift=2", "daily=10", "days=2"):
        assert client.get("/api/run?" + q).status_code == 400


def test_api_check_ok_and_errors():
    j = client.post("/api/check", json={"a_conv": 500, "a_n": 5000, "b_conv": 560, "b_n": 5000}).json()
    # pooled 0.106, se = sqrt(.106*.894*(2/5000)), z = 0.012 / se
    assert j["z"] == pytest.approx(0.012 / math.sqrt(0.106 * 0.894 * 0.0004), rel=1e-9)
    assert j["p"] == pytest.approx(stats.p_two_sided(j["z"])) and 0.05 < j["p"] < 0.06
    assert client.post("/api/check", json={"a_conv": 600, "a_n": 500, "b_conv": 1, "b_n": 500}).status_code == 400
    assert client.post("/api/check", json={"a_conv": 1, "a_n": 10, "b_conv": 1, "b_n": 10}).status_code == 400


def test_api_sample_size_errors_and_health():
    assert client.get("/api/sample-size?base=0.1&lift=0").status_code == 400
    assert client.get("/api/sample-size?base=0.1&lift=0.1").json()["per_arm"] > 10000
    assert client.get("/api/health").json()["ok"] is True
    assert set(client.get("/api/benchmark").json()["by_lift"]) == {"0.0", "0.05", "0.1", "0.2"}

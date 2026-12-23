from harvester.energy_model import estimate_battery_life_days


def test_battery_life_and_harvesting_gain():
    # Mixed solar: 1h outdoor (~8 mW) + 7h indoor (~0.1 mW) -> ~2.3 mAh/day at 3.7V
    res = estimate_battery_life_days(battery_mah=200.0, harvested_mah_per_day=2.3)
    assert res["days_without_harvest"] >= 7.0
    assert res["days_with_harvest"] > res["days_without_harvest"]
    assert res["harvesting_gain_pct"] > 10.0

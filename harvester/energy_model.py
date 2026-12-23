"""Energy budget calculator for nRF52840 wearable + BQ25570 harvester."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PowerProfile:
    sleep_ua: float = 15.0
    sleep_hours: float = 22.5
    active_ma: float = 1.2
    active_hours: float = 1.4
    ble_avg_ma: float = 0.5
    ble_hours: float = 24.0
    alarm_ma: float = 75.0
    alarm_seconds: float = 20.0

    def daily_mah(self) -> float:
        sleep_mah = (self.sleep_ua / 1000.0) * self.sleep_hours
        active_mah = self.active_ma * self.active_hours
        ble_mah = self.ble_avg_ma * self.ble_hours
        alarm_mah = self.alarm_ma * (self.alarm_seconds / 3600.0)
        return sleep_mah + active_mah + ble_mah + alarm_mah


def estimate_battery_life_days(
    battery_mah: float = 200.0,
    usable_fraction: float = 0.90,
    profile: PowerProfile = PowerProfile(),
    harvested_mah_per_day: float = 0.0,
) -> dict:
    usable_mah = battery_mah * usable_fraction
    daily_load = profile.daily_mah()
    net_load = max(0.1, daily_load - harvested_mah_per_day)

    days_no_harvest = usable_mah / daily_load
    days_with_harvest = usable_mah / net_load
    gain_pct = ((days_with_harvest - days_no_harvest) / days_no_harvest) * 100.0

    return {
        "daily_load_mah": round(daily_load, 2),
        "harvested_mah_per_day": round(harvested_mah_per_day, 2),
        "days_without_harvest": round(days_no_harvest, 2),
        "days_with_harvest": round(days_with_harvest, 2),
        "harvesting_gain_pct": round(gain_pct, 2),
    }

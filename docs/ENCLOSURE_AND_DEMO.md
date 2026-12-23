# Enclosure Notes & Demo Script

## 1. Enclosure Design (Waist-Worn Clip)
- **Dimensions:** ~50 × 40 × 16 mm (3D-printed PETG/ABS).
- **Solar Window:** Top face recessed 1.5 mm for the 30 × 40 mm solar panel with clear polycarbonate cover.
- **Buttons:** Recessed **SOS** (red, tactile) and **Cancel** (large, raised) to prevent accidental presses while remaining easy to hit during a 20 s countdown.
- **Acoustic & Haptic:** Buzzer port on bottom edge; coin vibration motor bonded directly to inner back wall for strong skin/belt coupling.

## 2. Demo Script (5-Minute Walkthrough)
1. **Sleep & Wake:** Show device in `STATE_SLEEP` (~15 µA on power analyzer, *UNVERIFIED on bench*). Shake/drop onto mat to trigger `EVT_WOM_IRQ`.
2. **Fall & Cancel:** Drop waist-mounted unit onto mat → 20 s buzzer + vibration countdown starts → press **Cancel** → returns to `STATE_SLEEP`, no SMS sent.
3. **Confirmed Fall Alert:** Drop unit → wait 20 s → BLE sends encrypted packet → Android app sends SMS with GPS to primary contact and shows `CONFIRMED`.
4. **SOS Override:** Press **SOS** from sleep → immediate `STATE_ALERT_TX` without 20 s delay.
5. **Energy Harvesting:** Shine desk lamp / sunlight on solar panel → show BQ25570 charging current.

# Energy-Harvesting Wearable Fall Detection & Alert Device

## Project Structure
- `sim/simulator.py` — Phase 1: 50 Hz 6-axis IMU + barometer synthetic & CSV replay simulator
- `ml/detector.py` — Phase 2: 4-stage threshold detector & TinyML logistic classifier (person-wise split)
- `firmware/` — Phase 3: nRF52840 C state machine (`power_state.c`), HAL (`drivers_hal.h`, hardware parts marked `UNVERIFIED`), and host C tests
- `protocol/alert_protocol.py` — Phase 4: Encrypted BLE alert payload (HMAC-SHA256 + CTR) & retry/fallback `AlertManager`
- `harvester/energy_model.py` — Phase 5: Daily power budget & solar/piezo harvesting gain model
- `docs/ENCLOSURE_AND_DEMO.md` — Phase 6: Enclosure notes & 5-minute demo script

## Limitations
- **Simulated vs. Real Falls:** All Phase 1–2 evaluations use synthetic waist-worn IMU/barometer data; real elderly falls can be slower or multi-stage and must be validated with real recordings.
- **Hardware Drivers:** `firmware/drivers_hal.h` is **UNVERIFIED** on physical nRF52840/BMI270/BQ25570 hardware until bench-tested with a power analyzer.

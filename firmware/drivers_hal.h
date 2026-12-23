#ifndef DRIVERS_HAL_H
#define DRIVERS_HAL_H

#include <stdbool.h>
#include <stdint.h>

/*
 * Hardware Abstraction Layer (HAL) for nRF52840 + BMI270 + BMP390 + MAX17048.
 * STATUS: UNVERIFIED on physical hardware.
 * Bench test: Flash to nRF52840 DK / XIAO nRF52840, verify I2C ACK (0x68 BMI270,
 * 0x77 BMP390, 0x36 MAX17048) and measure current in each state with PPK2.
 */

int hal_bmi270_init_wom_fifo(uint16_t odr_hz, uint8_t wom_threshold_mg);
int hal_bmp390_read_pressure_pa(int32_t *pressure_pa);
int hal_max17048_read_soc_pct(uint8_t *soc_pct);
int hal_ble_send_encrypted_alert(const uint8_t *payload, uint16_t len);
void hal_actuator_set_alarm(bool enable);

#endif /* DRIVERS_HAL_H */

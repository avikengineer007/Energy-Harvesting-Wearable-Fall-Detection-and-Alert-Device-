#ifndef POWER_STATE_H
#define POWER_STATE_H

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    STATE_SLEEP = 0,       /* nRF52 System ON sleep, BMI270 WoM armed */
    STATE_ACTIVE_FIFO,     /* Batching IMU FIFO at 50 Hz */
    STATE_COUNTDOWN_20S,   /* 20 s buzzer + vibration countdown */
    STATE_ALERT_TX,        /* Transmitting encrypted BLE alert, awaiting ACK */
    STATE_FAULT            /* Low battery, lost BLE link, or sensor fault */
} fw_state_t;

typedef enum {
    EVT_NONE = 0,
    EVT_WOM_IRQ,
    EVT_INACTIVITY_TIMEOUT,
    EVT_FALL_CONFIRMED,
    EVT_CANCEL_BTN,
    EVT_SOS_BTN,
    EVT_COUNTDOWN_20S_EXPIRED,
    EVT_ALERT_ACK_RX,
    EVT_LOW_BATT,
    EVT_BLE_LOST,
    EVT_SENSOR_FAULT
} fw_event_t;

typedef struct {
    fw_state_t state;
    bool alarm_active;
    bool alert_confirmed;
    uint8_t fault_flags; /* bit 0: low_batt, bit 1: ble_lost, bit 2: sensor_fault */
    uint32_t countdown_ms;
} fw_context_t;

void fw_init(fw_context_t *ctx);
void fw_handle_event(fw_context_t *ctx, fw_event_t evt);

#endif /* POWER_STATE_H */

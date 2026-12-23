#include "power_state.h"

void fw_init(fw_context_t *ctx) {
    ctx->state = STATE_SLEEP;
    ctx->alarm_active = false;
    ctx->alert_confirmed = false;
    ctx->fault_flags = 0;
    ctx->countdown_ms = 0;
}

void fw_handle_event(fw_context_t *ctx, fw_event_t evt) {
    /* SOS button works at any time */
    if (evt == EVT_SOS_BTN) {
        ctx->state = STATE_ALERT_TX;
        ctx->alarm_active = true;
        ctx->alert_confirmed = false;
        return;
    }

    /* Fault events */
    if (evt == EVT_LOW_BATT) {
        ctx->fault_flags |= 0x01U;
    } else if (evt == EVT_BLE_LOST) {
        ctx->fault_flags |= 0x02U;
    } else if (evt == EVT_SENSOR_FAULT) {
        ctx->fault_flags |= 0x04U;
        ctx->state = STATE_FAULT;
        return;
    }

    switch (ctx->state) {
        case STATE_SLEEP:
            if (evt == EVT_WOM_IRQ) {
                ctx->state = STATE_ACTIVE_FIFO;
            }
            break;

        case STATE_ACTIVE_FIFO:
            if (evt == EVT_FALL_CONFIRMED) {
                ctx->state = STATE_COUNTDOWN_20S;
                ctx->alarm_active = true;
                ctx->countdown_ms = 20000U;
            } else if (evt == EVT_INACTIVITY_TIMEOUT) {
                ctx->state = STATE_SLEEP;
            }
            break;

        case STATE_COUNTDOWN_20S:
            if (evt == EVT_CANCEL_BTN) {
                ctx->alarm_active = false;
                ctx->countdown_ms = 0;
                ctx->state = STATE_SLEEP;
            } else if (evt == EVT_COUNTDOWN_20S_EXPIRED) {
                ctx->state = STATE_ALERT_TX;
                ctx->alert_confirmed = false;
            }
            break;

        case STATE_ALERT_TX:
            if (evt == EVT_ALERT_ACK_RX) {
                ctx->alert_confirmed = true;
                ctx->alarm_active = false;
                ctx->state = STATE_SLEEP;
            }
            break;

        case STATE_FAULT:
            if (evt == EVT_CANCEL_BTN) {
                ctx->fault_flags = 0;
                ctx->state = STATE_SLEEP;
            }
            break;
    }
}

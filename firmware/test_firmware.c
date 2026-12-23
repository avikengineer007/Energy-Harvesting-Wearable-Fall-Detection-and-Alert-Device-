#include <assert.h>
#include <stdio.h>
#include "power_state.h"

int main(void) {
    fw_context_t ctx;
    fw_init(&ctx);
    assert(ctx.state == STATE_SLEEP);

    /* Normal wake -> fall -> cancel */
    fw_handle_event(&ctx, EVT_WOM_IRQ);
    assert(ctx.state == STATE_ACTIVE_FIFO);

    fw_handle_event(&ctx, EVT_FALL_CONFIRMED);
    assert(ctx.state == STATE_COUNTDOWN_20S);
    assert(ctx.alarm_active == true);

    fw_handle_event(&ctx, EVT_CANCEL_BTN);
    assert(ctx.state == STATE_SLEEP);
    assert(ctx.alarm_active == false);

    /* Fall -> 20s timeout -> alert -> ACK */
    fw_handle_event(&ctx, EVT_WOM_IRQ);
    fw_handle_event(&ctx, EVT_FALL_CONFIRMED);
    fw_handle_event(&ctx, EVT_COUNTDOWN_20S_EXPIRED);
    assert(ctx.state == STATE_ALERT_TX);
    assert(ctx.alert_confirmed == false);

    fw_handle_event(&ctx, EVT_ALERT_ACK_RX);
    assert(ctx.state == STATE_SLEEP);
    assert(ctx.alert_confirmed == true);

    /* SOS from sleep */
    fw_handle_event(&ctx, EVT_SOS_BTN);
    assert(ctx.state == STATE_ALERT_TX);

    /* Fault flags */
    fw_handle_event(&ctx, EVT_LOW_BATT);
    assert((ctx.fault_flags & 0x01U) != 0);

    printf("All firmware state machine tests PASSED.\n");
    return 0;
}

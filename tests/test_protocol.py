import pytest
from protocol.alert_protocol import (
    AlertManager,
    decrypt_alert_payload,
    encrypt_alert_payload,
)


def test_encrypt_decrypt_and_tamper_rejection():
    key = b"0123456789abcdef0123456789abcdef"
    pkt = encrypt_alert_payload(key, alert_type="FALL", battery_pct=82, seq=1)
    data = decrypt_alert_payload(key, pkt)
    assert data["t"] == "FALL"
    assert data["b"] == 82

    # Tamper 1 byte
    bad_pkt = pkt[:-1] + bytes([pkt[-1] ^ 0xFF])
    with pytest.raises(ValueError, match="Authentication failed"):
        decrypt_alert_payload(key, bad_pkt)


def test_alert_fallback_and_strict_confirmation():
    mgr = AlertManager("+919800000001", "+919800000002", max_primary_retries=2)

    # Primary fails, secondary succeeds
    res = mgr.send_with_fallback(lambda c: c == "+919800000002")
    assert res.delivered is True
    assert res.contact_used == "+919800000002"
    assert res.attempts == 3
    assert res.status == "CONFIRMED"

    # Both fail -> must NOT report sent
    res_fail = mgr.send_with_fallback(lambda _c: False)
    assert res_fail.delivered is False
    assert res_fail.status == "UNCONFIRMED_FAILED"

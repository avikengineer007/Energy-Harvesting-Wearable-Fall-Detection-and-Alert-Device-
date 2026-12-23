"""Encrypted BLE alert payload and retry/fallback delivery manager.

Privacy & Security:
- Collects minimum location data (only on confirmed alert trigger).
- Authenticates and encrypts payload with a shared 32-byte key (HMAC-SHA256 + CTR).
- Never marks an alert as sent unless delivery is explicitly confirmed.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import dataclass
from typing import Callable, Optional


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_alert_payload(key: bytes, alert_type: str, battery_pct: int, seq: int) -> bytes:
    """Encrypt and authenticate a compact BLE alert packet."""
    nonce = os.urandom(12)
    body = json.dumps({"t": alert_type, "b": battery_pct, "s": seq}, separators=(",", ":")).encode("utf-8")
    ks = _keystream(key, nonce, len(body))
    ct = bytes(a ^ b for a, b in zip(body, ks))
    tag = hmac.new(key, nonce + ct, hashlib.sha256).digest()[:16]
    return nonce + tag + ct


def decrypt_alert_payload(key: bytes, packet: bytes) -> dict:
    """Verify HMAC tag and decrypt BLE alert packet."""
    if len(packet) < 28:
        raise ValueError("Packet too short")
    nonce, tag, ct = packet[:12], packet[12:28], packet[28:]
    expected_tag = hmac.new(key, nonce + ct, hashlib.sha256).digest()[:16]
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Authentication failed: tampered or wrong key")
    ks = _keystream(key, nonce, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, ks))
    return json.loads(pt.decode("utf-8"))


@dataclass
class AlertResult:
    delivered: bool
    contact_used: Optional[str]
    attempts: int
    status: str  # "CONFIRMED" or "UNCONFIRMED_FAILED"


class AlertManager:
    """Manages retries and secondary contact fallback; never fakes confirmation."""

    def __init__(self, primary_contact: str, secondary_contact: str, max_primary_retries: int = 2) -> None:
        self.primary_contact = primary_contact
        self.secondary_contact = secondary_contact
        self.max_primary_retries = max_primary_retries

    def send_with_fallback(self, transport_fn: Callable[[str], bool]) -> AlertResult:
        attempts = 0
        for _ in range(self.max_primary_retries):
            attempts += 1
            if transport_fn(self.primary_contact):
                return AlertResult(delivered=True, contact_used=self.primary_contact,
                                   attempts=attempts, status="CONFIRMED")

        attempts += 1
        if transport_fn(self.secondary_contact):
            return AlertResult(delivered=True, contact_used=self.secondary_contact,
                               attempts=attempts, status="CONFIRMED")

        return AlertResult(delivered=False, contact_used=None,
                           attempts=attempts, status="UNCONFIRMED_FAILED")

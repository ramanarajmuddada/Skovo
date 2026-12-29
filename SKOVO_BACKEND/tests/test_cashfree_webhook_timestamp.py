"""Cashfree signs timestamp + body and sends the timestamp in milliseconds; that must verify."""
import base64
import hashlib
import hmac
import time

from portal.helpers import cashfree


def _sign(secret, ts, body):
    return base64.b64encode(hmac.new(secret.encode(), f'{ts}'.encode() + body, hashlib.sha256).digest()).decode()


def test_millisecond_timestamp_is_accepted(monkeypatch):
    monkeypatch.setenv('CASHFREE_WEBHOOK_SECRET', 'test-secret')
    body = b'{"type":"PAYMENT_SUCCESS_WEBHOOK"}'
    ms = str(int(time.time() * 1000))
    assert cashfree.verify_webhook_signature(body, _sign('test-secret', ms, body), ms)
    sec = str(int(time.time()))
    assert cashfree.verify_webhook_signature(body, _sign('test-secret', sec, body), sec)


def test_old_or_forged_is_still_rejected(monkeypatch):
    monkeypatch.setenv('CASHFREE_WEBHOOK_SECRET', 'test-secret')
    body = b'{}'
    old = str(int((time.time() - 3600) * 1000))
    assert not cashfree.verify_webhook_signature(body, _sign('test-secret', old, body), old)
    ms = str(int(time.time() * 1000))
    assert not cashfree.verify_webhook_signature(body, _sign('other-secret', ms, body), ms)

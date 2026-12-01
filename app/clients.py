"""Stand-ins for the *external* systems (SMTP, SMS gateway, payment provider).

In production you would swap these for real clients. Unit tests replace them
with mocks, so no network, no real money, no real messages.
"""
import logging

log = logging.getLogger("clinic.clients")


class ConsoleEmailClient:
    def send_message(self, to, subject, body):
        log.info("EMAIL to=%s subject=%s body=%s", to, subject, body)


class ConsoleSmsClient:
    def send_sms(self, number, text):
        log.info("SMS to=%s text=%s", number, text)


class FakePaymentSDK:
    """Mimics a third-party SDK with its own awkward API (amounts in paisa)."""

    def __init__(self):
        self._n = 0

    def make_payment(self, amount_paisa, ref):
        self._n += 1
        return {"status": "OK", "txn": f"TXN-{self._n:05d}", "ref": ref}

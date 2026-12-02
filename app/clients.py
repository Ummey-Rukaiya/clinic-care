"""Stand-ins and real clients for the *external* systems (SMTP, SMS gateway, payment).

ConsoleEmailClient / ConsoleSmsClient only write to the log, so they are safe
for development and tests. SmtpEmailClient really sends email. Unit tests
replace all of these with mocks, so no network, no real money, no real messages.
"""
import logging
import smtplib
from email.message import EmailMessage

log = logging.getLogger("clinic.clients")


class ConsoleEmailClient:
    def send_message(self, to, subject, body):
        log.info("EMAIL to=%s subject=%s body=%s", to, subject, body)


class SmtpEmailClient:
    """Sends real email through an SMTP server (Gmail, Outlook, ...)."""

    def __init__(self, host, port, user, password, sender=None):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.sender = sender or user

    def send_message(self, to, subject, body):
        if not to:
            log.warning("EMAIL skipped: patient has no email address")
            return
        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=15) as server:
            server.starttls()
            server.login(self.user, self.password)
            server.send_message(msg)
        log.info("EMAIL sent to=%s subject=%s", to, subject)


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

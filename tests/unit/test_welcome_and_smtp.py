"""Tests for the real SMTP client and the optional welcome message."""
from datetime import datetime
from unittest.mock import MagicMock, patch

from app import create_app
from app.clients import SmtpEmailClient

PATIENT = {"name": "Rahim", "phone": "01712345678", "age": 30, "email": "rahim@example.com"}


def _app(**kwargs):
    return create_app(":memory:", clock=lambda: datetime(2026, 12, 1, 8, 0), **kwargs)


def test_smtp_client_logs_in_and_sends_one_message():
    with patch("app.clients.smtplib.SMTP") as smtp:
        server = smtp.return_value.__enter__.return_value
        SmtpEmailClient("smtp.test", 587, "me@test", "secret").send_message(
            "to@test", "Hello", "Body")
    server.starttls.assert_called_once()
    server.login.assert_called_once_with("me@test", "secret")
    server.send_message.assert_called_once()


def test_smtp_client_skips_when_there_is_no_address():
    with patch("app.clients.smtplib.SMTP") as smtp:
        SmtpEmailClient("smtp.test", 587, "me@test", "secret").send_message(None, "Hi", "Body")
    smtp.assert_not_called()


def test_welcome_email_is_sent_when_enabled():
    email = MagicMock()
    _app(email_client=email, welcome_email=True).test_client().post("/api/patients", json=PATIENT)
    email.send_message.assert_called_once()
    assert email.send_message.call_args[0][0] == "rahim@example.com"


def test_no_welcome_email_by_default():
    email = MagicMock()
    _app(email_client=email).test_client().post("/api/patients", json=PATIENT)
    email.send_message.assert_not_called()

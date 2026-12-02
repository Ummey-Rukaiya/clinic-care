"""Start the app:  python run.py   then open http://127.0.0.1:5000

Real email is sent only when these environment variables are set
(PowerShell example, same terminal, before running this file):

    $env:SMTP_USER = "you@gmail.com"
    $env:SMTP_PASSWORD = "your-16-letter-app-password"

Optional: SMTP_HOST (default smtp.gmail.com), SMTP_PORT (default 587),
SMTP_FROM (default = SMTP_USER). Never write the password in the code or
commit it to GitHub. Without these variables, emails are only printed here.
"""
import logging
import os

from app import create_app
from app.clients import ConsoleEmailClient, SmtpEmailClient


def email_client_from_env():
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASSWORD")
    if user and password:
        print(f"Real email ON: sending through {os.environ.get('SMTP_HOST', 'smtp.gmail.com')} as {user}")
        return SmtpEmailClient(
            os.environ.get("SMTP_HOST", "smtp.gmail.com"),
            int(os.environ.get("SMTP_PORT", "587")),
            user, password, os.environ.get("SMTP_FROM", user))
    print("Real email OFF (SMTP_USER / SMTP_PASSWORD not set): messages are only printed below.")
    return ConsoleEmailClient()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    app = create_app("clinic.db", email_client=email_client_from_env(), welcome_email=True)
    app.run(debug=True)

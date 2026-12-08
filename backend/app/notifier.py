"""Delivery of password-reset codes, at zero cost.

* ConsoleNotifier (default): prints the code in the backend terminal window.
* SmtpNotifier: emails the code when FRACTIONPULSE_SMTP_* variables are set
  (e.g. a free Gmail account with an App Password). Mobile codes still go to
  the console because SMS gateways are paid services.
* MemoryNotifier: used by the test-suite.
"""

from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage

log = logging.getLogger("fractionpulse.notifier")


def _message(name: str, code: str, minutes: int) -> str:
    return (
        f"Hi {name},\n\n"
        f"Your FractionPulse password reset code is {code}. It expires in {minutes} minutes.\n"
        "If you didn't ask to reset your password, you can ignore this message.\n\n"
        f"வணக்கம் {name},\n"
        f"உங்கள் FractionPulse கடவுச்சொல் மீட்புக் குறியீடு {code}. இது {minutes} நிமிடங்களில் காலாவதியாகும்.\n"
    )


class ConsoleNotifier:
    def send(self, *, channel: str, destination: str, name: str, code: str, minutes: int) -> None:
        banner = "=" * 64
        print(
            f"\n{banner}\n FractionPulse password reset ({channel}: {destination})\n"
            f" Code: {code}   (expires in {minutes} min)\n{banner}\n",
            flush=True,
        )


class SmtpNotifier(ConsoleNotifier):
    def __init__(self, host: str, port: int, user: str | None, password: str | None, sender: str, starttls: bool):
        self.host, self.port, self.user, self.password = host, port, user, password
        self.sender, self.starttls = sender, starttls

    def send(self, *, channel: str, destination: str, name: str, code: str, minutes: int) -> None:
        if channel != "email":
            return super().send(channel=channel, destination=destination, name=name, code=code, minutes=minutes)
        msg = EmailMessage()
        msg["Subject"] = "Your FractionPulse reset code / கடவுச்சொல் மீட்புக் குறியீடு"
        msg["From"] = self.sender
        msg["To"] = destination
        msg.set_content(_message(name, code, minutes))
        try:
            with smtplib.SMTP(self.host, self.port, timeout=15) as smtp:
                if self.starttls:
                    smtp.starttls()
                if self.user:
                    smtp.login(self.user, self.password or "")
                smtp.send_message(msg)
        except Exception:  # never lose the code: fall back to the console
            log.exception("SMTP delivery failed; printing the code instead")
            super().send(channel=channel, destination=destination, name=name, code=code, minutes=minutes)


class MemoryNotifier:
    def __init__(self) -> None:
        self.messages: list[dict] = []

    def send(self, **kwargs) -> None:
        self.messages.append(kwargs)


def notifier_from_env():
    host = os.getenv("FRACTIONPULSE_SMTP_HOST")
    if not host:
        return ConsoleNotifier()
    user = os.getenv("FRACTIONPULSE_SMTP_USER")
    return SmtpNotifier(
        host=host,
        port=int(os.getenv("FRACTIONPULSE_SMTP_PORT", "587")),
        user=user,
        password=os.getenv("FRACTIONPULSE_SMTP_PASSWORD"),
        sender=os.getenv("FRACTIONPULSE_SMTP_FROM", user or "fractionpulse@localhost"),
        starttls=os.getenv("FRACTIONPULSE_SMTP_STARTTLS", "1") != "0",
    )

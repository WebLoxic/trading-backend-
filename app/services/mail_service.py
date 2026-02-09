
#mail_service.py 

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_reset_email(to_email: str, token: str):
    frontend_url = os.getenv("FRONTEND_URL")
    reset_link = f"{frontend_url}/reset-password?token={token}"

    msg = MIMEMultipart()
    msg["From"] = f'{os.getenv("SMTP_FROM_NAME")} <{os.getenv("SMTP_FROM_ADDRESS")}>'
    msg["To"] = to_email
    msg["Subject"] = "Reset your QuantX password"

    body = f"""
Hello,

You requested to reset your QuantX account password.

Click the link below to reset it:
{reset_link}

This link is valid for 30 minutes.

If you did not request this, ignore this email.
"""
    msg.attach(MIMEText(body, "plain"))

    # 🔥 SSL connection for port 465
    with smtplib.SMTP_SSL(
        os.getenv("SMTP_HOST"),
        int(os.getenv("SMTP_PORT"))
    ) as server:
        server.login(
            os.getenv("SMTP_USER"),
            os.getenv("SMTP_PASS")
        )
        server.send_message(msg)

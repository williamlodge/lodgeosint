"""Delivery email — link only, never an attachment (keeps inbox reputation clean).

SMTP via the DirectAdmin mail account, configured in .env. If SMTP is not
configured yet, the email body is written to reports/ as a .eml file so a
test order still shows exactly what the customer would get.
"""
import smtplib
from email.message import EmailMessage
from pathlib import Path

from . import config

SUBJECT_DONE = "Your LodgeOSINT report is ready"
SUBJECT_MANUAL = "LodgeOSINT order received"


def _status_url(order_uuid: str) -> str:
    return f"{config.PUBLIC_BASE_URL}/status.html?o={order_uuid}"


def send_delivery(order: dict, rows: list):
    found = sum(1 for r in rows if r["found"])
    body = f"""LodgeOSINT — report ready

Order:   {order['order_uuid']}
Target:  {order['target_value']}
Scope:   {len(rows)} curated sites
Result:  {found} account(s) found under this handle

Download (kept for 90 days, then purged):
{_status_url(order['order_uuid'])}

Open the link and enter the delivery email address on file
({order['email']}) to retrieve the PDF.

Remember: account existence is not identity. Same handle on two
sites is frequently two different people.

Defensive OSINT — authorized use only.
lodgeosint.com
"""
    _send(order["email"], SUBJECT_DONE, body,
          fallback_name=f"delivery_{order['order_uuid']}.eml")


def send_received_notice(order: dict):
    """Optional confirmation once payment is marked paid (manual crypto flow)."""
    body = f"""LodgeOSINT — payment confirmed, scan queued

Order:   {order['order_uuid']}
Target:  {order['target_value']}

Your scan is in the queue. Typical turnaround is under 30 minutes.
You'll get a second email with the download link when the report
is built.

Track status: {_status_url(order['order_uuid'])}
"""
    _send(order["email"], SUBJECT_MANUAL, body,
          fallback_name=f"received_{order['order_uuid']}.eml")


def _send(to: str, subject: str, body: str, fallback_name: str):
    if not (config.SMTP_HOST and config.SMTP_USER):
        # No SMTP login configured: hand the message to the server's own MTA
        # (exim via /usr/sbin/sendmail; lodgeosint.com has SPF, DKIM and DMARC).
        # Only if that fails, keep the honest file fallback below.
        msg = EmailMessage()
        msg["From"] = config.MAIL_FROM
        msg["To"] = to
        msg["Reply-To"] = "support@lodgeosint.com"
        msg["Subject"] = subject
        msg.set_content(body)
        try:
            import subprocess
            subprocess.run(["/usr/sbin/sendmail", "-t", "-i", "-f", config.MAIL_FROM],
                           input=msg.as_bytes(), check=True, timeout=30)
            print(f"[notify] sent via sendmail -> {to}")
            return
        except Exception as e:  # noqa: BLE001
            print(f"[notify] sendmail failed ({e}); writing file fallback")
        out = Path(config.REPORTS_DIR) / fallback_name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f"From: {config.MAIL_FROM}\nTo: {to}\nSubject: {subject}\n\n{body}")
        print(f"[notify] SMTP not configured — wrote {out}")
        return

    msg = EmailMessage()
    msg["From"] = config.MAIL_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as s:
        s.starttls()
        s.login(config.SMTP_USER, config.SMTP_PASS)
        s.send_message(msg)
    print(f"[notify] sent -> {to}")

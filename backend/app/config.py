"""LodgeOSINT backend configuration — all secrets via environment / .env file.

Never hardcode credentials here. On the VPS, copy .env.example to .env
and fill it in. .env is gitignored.
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:  # dotenv optional; env vars still work
    pass

BACKEND_DIR = Path(__file__).resolve().parent.parent          # backend/
PROJECT_DIR = BACKEND_DIR.parent                               # repo root on VPS: lodgeosint-report/

DB_PATH = Path(os.environ.get("LODL_DB", BACKEND_DIR / "data" / "lodgeosint.db"))
REPORTS_DIR = Path(os.environ.get("LODL_REPORTS", BACKEND_DIR / "reports"))
DATA_DIR = DB_PATH.parent

# user-scanner install (pip install user-scanner inside the same venv)
SCANNER_IMPORTABLE = os.environ.get("LODL_SCANNER", "1") == "1"

PUBLIC_BASE_URL = os.environ.get("LODL_PUBLIC_URL", "https://lodgeosint.com")
API_BASE_URL = os.environ.get("LODL_API_URL", "https://api.lodgeosint.com")

# --- payment ---
# Stripe = primary card rail (webhook auto-fulfills). Crypto = manual confirm.
BTC_ADDRESS = os.environ.get("LODL_BTC", "")
LTC_ADDRESS = os.environ.get("LODL_LTC", "")
STRIPE_SECRET_KEY = os.environ.get("LODL_STRIPE_SECRET", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("LODL_STRIPE_WEBHOOK", "")
ADMIN_TOKEN = os.environ.get("LODL_ADMIN_TOKEN", "change-me-in-env")

PRICES = {"basic": 9.0, "full": 19.0}

# --- delivery email (DirectAdmin SMTP account) ---
SMTP_HOST = os.environ.get("LODL_SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("LODL_SMTP_PORT", "587"))
SMTP_USER = os.environ.get("LODL_SMTP_USER", "")
SMTP_PASS = os.environ.get("LODL_SMTP_PASS", "")
MAIL_FROM = os.environ.get("LODL_MAIL_FROM", SMTP_USER or "reports@lodgeosint.com")

# --- scanning ---
PER_SITE_TIMEOUT = int(os.environ.get("LODL_SITE_TIMEOUT", "10"))     # spec §8: hard cap per site
JOB_TIMEOUT = int(os.environ.get("LODL_JOB_TIMEOUT", "1200"))         # spec §8: 20 min total
CONCURRENCY = int(os.environ.get("LODL_CONCURRENCY", "8"))
PER_DESTINATION_CONCURRENCY = int(os.environ.get("LODL_PER_DESTINATION_CONCURRENCY", "2"))
SCAN_PROFILE = os.environ.get("LODL_SCAN_PROFILE", "standard")
MAIGRET_DB = os.environ.get("LODL_MAIGRET_DB", "")
PROXY_URL = os.environ.get("LODL_PROXY", "")                          # empty = direct; never used to bypass blocks
EMAIL_REGISTRATION_CHECKS = os.environ.get("LODL_EMAIL_REGISTRATION_CHECKS", "0") == "1"

# --- guardrails (spec §9) ---
TARGET_RETENTION_DAYS = int(os.environ.get("LODL_RETENTION_DAYS", "90"))
HARASSMENT_WINDOW_HOURS = 24
HARASSMENT_DISTINCT_BUYERS = 3   # same target, N distinct delivery emails in window -> manual_review

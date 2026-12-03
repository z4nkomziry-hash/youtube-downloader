# -*- coding: utf-8 -*-
"""
Central settings loader.

Priority: environment variables -> config.json -> defaults.
On Vercel (serverless) secrets come from env vars; locally they come
from config.json.
"""

import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _file_config():
    p = BASE_DIR / "config.json"
    if p.exists():
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _json_env(name, default):
    raw = os.environ.get(name)
    if raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return default
    return default


def get_settings():
    f = _file_config()
    return {
        "app_name": os.environ.get("APP_NAME") or f.get("app_name", "YouTube Downloader"),
        "secret": os.environ.get("SECRET") or f.get("secret", ""),
        "prices": _json_env("PRICES", f.get("prices", {"monthly": 3.99, "yearly": 29.99})),
        "free_limit": int(os.environ.get("FREE_LIMIT") or f.get("free_limit", 10)),
        "free_quality": os.environ.get("FREE_QUALITY") or f.get("free_quality", "360p"),
        "payment": _json_env("PAYMENT", f.get("payment", {})),
        "admin_password": os.environ.get("ADMIN_PASSWORD") or f.get("admin_password", "admin123"),
        "contact": f.get("contact", {}),
    }

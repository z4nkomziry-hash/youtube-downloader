#!/usr/bin/env python3
"""
License system for the YouTube Downloader.

- HMAC-signed license keys (verified offline, no server required).
- Free tier: N free videos, then quality is reduced.
- Premium unlock via an activation key.

Key format:  XXXX-XXXX-XXXX-XXXX
  (plan code + expiry + HMAC signature, base32-encoded)

CLI usage:
  python license.py gen --plan monthly --count 5
  python license.py gen --plan yearly --count 1
  python license.py check --key XXXX-XXXX-XXXX-XXXX
  python license.py state
"""

import argparse
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"


def _data_dir():
    """Persistent writable dir for license/usage files (with fallbacks)."""
    if getattr(sys, "frozen", False):
        candidates = []
        for env in ("LOCALAPPDATA", "APPDATA"):
            val = os.environ.get(env)
            if val:
                candidates.append(Path(val) / "YouTubeDownloader")
        candidates.append(Path(sys.executable).parent / "data")
        candidates.append(Path.home() / ".youtube_downloader")
    else:
        candidates = [BASE_DIR / "data"]

    for base in candidates:
        try:
            base.mkdir(parents=True, exist_ok=True)
            return base
        except OSError:
            continue
    return BASE_DIR / "data"


DATA_DIR = _data_dir()
LICENSE_FILE = DATA_DIR / "license.json"
USAGE_FILE = DATA_DIR / "usage.json"

# Ambiguity-free alphabet (no I, L, O, 0, 1).
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

PLANS = {"M": "monthly", "Y": "yearly"}
PLAN_CODES = {v: k for k, v in PLANS.items()}

# Higher = better quality.
QUALITY_RANK = {
    "best": 7, "2160p": 6, "1440p": 5, "1080p": 4,
    "720p": 3, "480p": 2, "360p": 1,
}


# ---------------------------------------------------------------- config

def load_config():
    from settings import get_settings
    return get_settings()


def get_secret():
    return load_config().get("secret", "")


# --------------------------------------------------------- key internals

def _encode_int(value, min_chars):
    out = []
    v = int(value)
    while v:
        out.append(ALPHABET[v % len(ALPHABET)])
        v //= len(ALPHABET)
    while len(out) < min_chars:
        out.append(ALPHABET[0])
    return "".join(reversed(out))


def _decode_int(s):
    v = 0
    for c in s:
        v = v * len(ALPHABET) + ALPHABET.index(c)
    return v


def _sign(body, secret):
    digest = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return digest[:8].upper()


def generate_key(secret, plan="monthly", expiry_days=31, issued_at=None):
    """Return one formatted license key."""
    code = PLAN_CODES.get(plan, "M")
    expiry = int(issued_at or time.time()) + int(expiry_days) * 86400
    nonce = secrets.randbelow(len(ALPHABET) ** 4)
    body = code + _encode_int(expiry, 7) + _encode_int(nonce, 4)
    raw = (body + _sign(body, secret)).upper()
    groups = [raw[i:i + 4] for i in range(0, len(raw), 4)]
    return "-".join(groups)


def generate_keys(secret, plan="monthly", count=1, expiry_days=31):
    return [generate_key(secret, plan, expiry_days) for _ in range(count)]


def validate_key(secret, key):
    """Return dict(plan, expires, valid) or None if the key is invalid."""
    if not key:
        return None
    try:
        raw = key.replace("-", "").replace(" ", "").upper()
        if len(raw) != 20:
            return None
        body, sig = raw[:-8], raw[-8:]
        if _sign(body, secret) != sig:
            return None
        plan = PLANS.get(body[0])
        if not plan:
            return None
        expires = _decode_int(body[1:8])
        return {"plan": plan, "expires": expires, "valid": expires > time.time()}
    except Exception:
        return None


# ---------------------------------------------------------- state (app)

def _read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_license_state():
    """Return the app's current license + usage state."""
    cfg = load_config()
    secret = cfg.get("secret", "")
    lic = _read_json(LICENSE_FILE, {})
    usage = _read_json(USAGE_FILE, {"count": 0})

    info = None
    if lic.get("key"):
        info = validate_key(secret, lic["key"])

    premium = bool(info and info.get("valid"))
    return {
        "premium": premium,
        "plan": info.get("plan") if info else None,
        "expires": info.get("expires") if info else None,
        "free_count": int(usage.get("count", 0)),
        "free_limit": int(cfg.get("free_limit", 10)),
        "free_quality": cfg.get("free_quality", "360p"),
        "key": lic.get("key", ""),
    }


def activate_key(key):
    """Validate and save an activation key. Returns (ok, message)."""
    secret = get_secret()
    info = validate_key(secret, key)
    if not info:
        return False, "Invalid license key."
    if not info.get("valid"):
        return False, "This key has expired."
    _write_json(LICENSE_FILE, {"key": key.strip(), "activated_at": int(time.time())})
    plan = info["plan"]
    return True, f"Activated {plan} plan."


def deactivate():
    """Remove the saved key (back to free tier)."""
    _write_json(LICENSE_FILE, {})


def record_download():
    """Increment the free download counter (call after a finished download)."""
    usage = _read_json(USAGE_FILE, {"count": 0})
    usage["count"] = int(usage.get("count", 0)) + 1
    _write_json(USAGE_FILE, usage)


def get_effective_quality(requested):
    """Return the quality to actually use, enforcing the free tier."""
    state = get_license_state()
    if state["premium"]:
        return requested
    if state["free_count"] >= state["free_limit"]:
        cap = state["free_quality"]
        if QUALITY_RANK.get(requested, 0) > QUALITY_RANK.get(cap, 1):
            return cap
    return requested


# ------------------------------------------------------------------ CLI

def _cli():
    p = argparse.ArgumentParser(description="YouTube Downloader license tools")
    sub = p.add_subparsers(dest="cmd")

    g = sub.add_parser("gen", help="Generate license keys")
    g.add_argument("--plan", default="monthly", choices=["monthly", "yearly"])
    g.add_argument("--count", type=int, default=1)
    g.add_argument("--days", type=int, default=None,
                   help="Validity in days (default: 31 for monthly, 366 for yearly)")

    c = sub.add_parser("check", help="Validate a key")
    c.add_argument("--key", required=True)

    sub.add_parser("state", help="Show current app license state")

    args = p.parse_args()
    secret = get_secret()

    if args.cmd == "gen":
        days = args.days or (366 if args.plan == "yearly" else 31)
        for key in generate_keys(secret, args.plan, args.count, days):
            print(key)
    elif args.cmd == "check":
        info = validate_key(secret, args.key)
        print(info if info else "INVALID")
    elif args.cmd == "state":
        import pprint
        pprint.pprint(get_license_state())
    else:
        p.print_help()


if __name__ == "__main__":
    _cli()

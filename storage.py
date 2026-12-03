# -*- coding: utf-8 -*-
"""
Orders storage.

On Vercel (serverless) the filesystem is ephemeral, so orders are stored in
Vercel KV / Upstash Redis via its REST API. Locally we fall back to a JSON file.

Required env vars for KV (Vercel automatically provides these when you link a
KV database; Upstash Redis uses the UPSTASH_* names):

  KV_REST_API_URL / UPSTASH_REDIS_REST_URL
  KV_REST_API_TOKEN / UPSTASH_REDIS_REST_TOKEN
"""

import json
import os
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ORDERS_FILE = BASE_DIR / "data" / "orders.json"


def _kv_url():
    return os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL") or ""


def _kv_token():
    return os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN") or ""


def _kv_command(method, parts, args=None):
    url = _kv_url().rstrip("/") + "/" + "/".join(parts)
    body = json.dumps(args).encode("utf-8") if args is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "Bearer " + _kv_token())
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8")).get("result")


def load_orders():
    if _kv_url():
        raw = _kv_command("GET", ["get", "orders"])
        return json.loads(raw) if raw else []
    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("orders", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_orders(orders):
    if _kv_url():
        _kv_command("POST", ["set", "orders"], [json.dumps(orders)])
        return
    ORDERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump({"orders": orders}, f, indent=2, ensure_ascii=False)

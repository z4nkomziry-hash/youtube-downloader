#!/usr/bin/env python3
"""
Official website for the YouTube Downloader.

Run it with:  python app.py
Then open:    http://127.0.0.1:8000

Pages:
  /           Home
  /pricing    Free / Premium plans
  /payment    Payment via FastPay / FIB / Super Qi (manual)
  /download   Download the app
  /faq        FAQ
  /admin      Admin panel (login, view orders, generate keys)
"""

import io
import json
import time
import zipfile
from datetime import datetime
from pathlib import Path

from flask import Flask, redirect, render_template, request, send_file, session, url_for

import license as lic
from settings import get_settings
from storage import load_orders, save_orders
from translations import LANGS, translate

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)

cfg = get_settings()
app.secret_key = cfg.get("secret", "dev-secret")


# ------------------------------------------------------------- i18n

@app.context_processor
def inject_translations():
    lang = request.args.get("lang")
    if lang and any(lang == code for code, _ in LANGS):
        session["lang"] = lang
    else:
        lang = session.get("lang", "en")

    def t(key):
        return translate(key, lang)

    def url_lang(code):
        return request.path + "?lang=" + code

    return {"t": t, "lang": lang, "LANGS": LANGS, "cfg": cfg, "url_lang": url_lang,
            "now_year": time.localtime().tm_year}


@app.template_filter("dt")
def _dt(ts):
    return datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M")


@app.route("/get")
def get_app():
    files = ["youtube_downloader.py", "youtube_gui.py", "license.py", "Start_GUI.bat"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(BASE_DIR / f, arcname=f)
        # Minimal requirements for the desktop app only (no server deps).
        z.writestr("requirements.txt", "yt-dlp>=2024.4.9\n")
        # Ship config without the admin password (seller-only).
        app_cfg = dict(cfg)
        app_cfg["admin_password"] = ""
        z.writestr("config.json", json.dumps(app_cfg, indent=2, ensure_ascii=False))
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="YouTubeDownloader.zip")


# ------------------------------------------------------------- pages

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/pricing")
def pricing():
    return render_template("pricing.html")


@app.route("/payment", methods=["GET", "POST"])
def payment():
    success = request.args.get("success")
    if request.method == "POST":
        orders = load_orders()
        order = {
            "id": max([o.get("id", 0) for o in orders] + [0]) + 1,
            "name": request.form.get("name", "").strip(),
            "phone": request.form.get("phone", "").strip(),
            "plan": request.form.get("plan", "monthly"),
            "method": request.form.get("method", "").strip(),
            "txn": request.form.get("txn", "").strip(),
            "created_at": int(time.time()),
            "status": "pending",
            "key": "",
        }
        orders.append(order)
        save_orders(orders)
        return redirect(url_for("payment", success=1))
    return render_template("payment.html", success=bool(success))


@app.route("/download")
def download():
    return render_template("download.html")


@app.route("/faq")
def faq():
    return render_template("faq.html")


# ------------------------------------------------------------- admin

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        if request.form.get("password", "") == cfg.get("admin_password"):
            session["admin"] = True
        else:
            return render_template("admin_login.html", error=True)
    if not session.get("admin"):
        return render_template("admin_login.html", error=False)

    orders = load_orders()
    keys = session.pop("_keys", None)
    return render_template("admin.html", orders=orders, keys=keys)


@app.route("/admin/gen", methods=["POST"])
def admin_gen():
    if not session.get("admin"):
        return redirect(url_for("admin"))
    plan = request.form.get("plan", "monthly")
    try:
        count = max(1, min(50, int(request.form.get("count", 1))))
    except ValueError:
        count = 1
    days = 366 if plan == "yearly" else 31
    keys = lic.generate_keys(cfg["secret"], plan, count, days)
    session["_keys"] = keys
    return redirect(url_for("admin"))


@app.route("/admin/mark", methods=["POST"])
def admin_mark():
    if not session.get("admin"):
        return redirect(url_for("admin"))
    orders = load_orders()
    try:
        oid = int(request.form.get("id"))
    except (TypeError, ValueError):
        return redirect(url_for("admin"))
    key = request.form.get("key", "").strip()
    for o in orders:
        if o.get("id") == oid:
            o["status"] = "sent"
            if key:
                o["key"] = key
            break
    save_orders(orders)
    return redirect(url_for("admin"))


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin"))


if __name__ == "__main__":
    print("YouTube Downloader website running at http://127.0.0.1:8000")
    app.run(host="127.0.0.1", port=8000, debug=False)

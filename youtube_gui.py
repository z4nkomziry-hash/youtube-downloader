#!/usr/bin/env python3
"""
YouTube Downloader - GUI (Tkinter)
A small always-on-top window to download YouTube videos and playlists.

Run it with:  python youtube_gui.py
"""

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

try:
    import yt_dlp
except ImportError:
    raise SystemExit(
        "[ERROR] yt-dlp is not installed.\n"
        "        Install it with:  pip install -r requirements.txt"
    )

import license as lic
from youtube_downloader import find_deno, find_ffmpeg, human_size, is_playlist_url


def enable_paste(root, widget):
    """Add Ctrl+V paste and a right-click context menu to an entry widget."""
    def do_paste():
        try:
            text = root.clipboard_get()
        except tk.TclError:
            return
        if not text:
            return
        try:
            widget.insert("insert", text)
        except tk.TclError:
            pass

    def do_select_all():
        widget.focus_set()
        try:
            widget.selection_range(0, "end")
        except (tk.TclError, AttributeError):
            try:
                widget.event_generate("<<SelectAll>>")
            except tk.TclError:
                pass

    menu = tk.Menu(widget, tearoff=0)
    menu.add_command(label="Paste", command=do_paste)
    menu.add_command(label="Select All", command=do_select_all)

    def show_menu(event):
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    widget.bind("<Button-3>", show_menu)
    widget.bind("<Control-v>", lambda e: do_paste())
    widget.bind("<Control-V>", lambda e: do_paste())
    widget.bind("<Control-a>", lambda e: do_select_all())
    widget.bind("<Control-A>", lambda e: do_select_all())


class QueueLogger:
    """Redirect yt-dlp warnings/errors into the GUI log."""

    def __init__(self, q):
        self.q = q

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        self.q.put(("log", f"[WARN] {msg}"))

    def error(self, msg):
        self.q.put(("log", f"[ERROR] {msg}"))


class App:
    QUALITIES = ["best", "2160p", "1440p", "1080p", "720p", "480p", "360p"]
    AUDIO_FORMATS = ["mp3", "m4a", "flac", "wav", "opus"]
    MERGE_FORMATS = ["mp4", "mkv", "webm"]

    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.downloading = False
        self.current_title = None

        root.title("YouTube Downloader")
        root.geometry("620x640")
        root.minsize(560, 600)
        root.attributes("-topmost", True)

        self._build_vars()
        self._build_ui()
        self._apply_paste_support()
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.root.after(100, self.poll_queue)

    # ------------------------------------------------------------------ UI

    def _build_vars(self):
        self.url_var = tk.StringVar()
        self.mode_var = tk.StringVar(value="auto")
        self.quality_var = tk.StringVar(value="best")
        self.audio_only_var = tk.BooleanVar(value=False)
        self.audio_format_var = tk.StringVar(value="mp3")
        self.audio_quality_var = tk.StringVar(value="192")
        self.outdir_var = tk.StringVar(value="downloads")
        self.subs_var = tk.BooleanVar(value=False)
        self.sub_langs_var = tk.StringVar(value="")
        self.playlist_items_var = tk.StringVar(value="")
        self.cookies_browser_var = tk.StringVar(value="")
        self.cookies_file_var = tk.StringVar(value="")
        self.merge_format_var = tk.StringVar(value="mp4")
        self.topmost_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Ready")
        self.percent_var = tk.StringVar(value="0%")
        self.speed_var = tk.StringVar(value="")
        self.license_key_var = tk.StringVar(value="")
        self.license_status_var = tk.StringVar(value="")

    def _build_ui(self):
        pad = {"padx": 8, "pady": 4}

        # --- Top bar: always on top ---
        top = ttk.Frame(self.root)
        top.pack(fill="x", **pad)
        ttk.Label(top, text="YouTube Downloader", font=("Segoe UI", 14, "bold")).pack(side="left")
        ttk.Checkbutton(top, text="Always on top", variable=self.topmost_var,
                        command=self.toggle_topmost).pack(side="right")

        # --- License ---
        lic_frame = ttk.LabelFrame(self.root, text="License")
        lic_frame.pack(fill="x", **pad)
        lic_row = ttk.Frame(lic_frame)
        lic_row.pack(fill="x", padx=8, pady=4)
        ttk.Label(lic_row, textvariable=self.license_status_var, width=26).pack(side="left")
        self.license_entry = ttk.Entry(lic_row, textvariable=self.license_key_var)
        self.license_entry.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(lic_row, text="Activate", command=self.activate_license).pack(side="left")
        self.refresh_license_label()

        # --- URL ---
        url_frame = ttk.LabelFrame(self.root, text="Video / Playlist URL")
        url_frame.pack(fill="x", **pad)
        self.url_entry = ttk.Entry(url_frame, textvariable=self.url_var)
        self.url_entry.pack(fill="x", padx=8, pady=6)

        # --- Mode ---
        mode_frame = ttk.LabelFrame(self.root, text="Mode")
        mode_frame.pack(fill="x", **pad)
        for text, val in (("Auto (single + playlist)", "auto"),
                          ("Single video", "single"),
                          ("Playlist", "playlist")):
            ttk.Radiobutton(mode_frame, text=text, value=val,
                            variable=self.mode_var).pack(side="left", padx=8, pady=4)

        # --- Quality ---
        q_frame = ttk.LabelFrame(self.root, text="Quality")
        q_frame.pack(fill="x", **pad)

        self.video_row = ttk.Frame(q_frame)
        self.video_row.pack(fill="x", padx=8, pady=4)
        ttk.Label(self.video_row, text="Video quality:").pack(side="left")
        self.quality_box = ttk.Combobox(self.video_row, textvariable=self.quality_var,
                                        values=self.QUALITIES, state="readonly", width=10)
        self.quality_box.pack(side="left", padx=6)
        ttk.Label(self.video_row, text="Container:").pack(side="left", padx=(12, 0))
        ttk.Combobox(self.video_row, textvariable=self.merge_format_var,
                     values=self.MERGE_FORMATS, state="readonly", width=6).pack(side="left", padx=6)

        self.audio_row = ttk.Frame(q_frame)
        self.audio_row.pack(fill="x", padx=8, pady=4)
        ttk.Checkbutton(self.audio_row, text="Audio only", variable=self.audio_only_var,
                        command=self.toggle_audio).pack(side="left")
        ttk.Label(self.audio_row, text="Format:").pack(side="left", padx=(12, 0))
        self.audio_format_box = ttk.Combobox(self.audio_row, textvariable=self.audio_format_var,
                                             values=self.AUDIO_FORMATS, state="readonly", width=6)
        self.audio_format_box.pack(side="left", padx=6)
        ttk.Label(self.audio_row, text="Bitrate:").pack(side="left")
        ttk.Entry(self.audio_row, textvariable=self.audio_quality_var, width=6).pack(side="left", padx=6)

        # --- Output ---
        out_frame = ttk.LabelFrame(self.root, text="Output folder")
        out_frame.pack(fill="x", **pad)
        ttk.Entry(out_frame, textvariable=self.outdir_var).pack(side="left", fill="x", expand=True, padx=8, pady=6)
        ttk.Button(out_frame, text="Browse...", command=self.browse_outdir).pack(side="right", padx=8)

        # --- Options ---
        opt_frame = ttk.LabelFrame(self.root, text="Options")
        opt_frame.pack(fill="x", **pad)
        ttk.Checkbutton(opt_frame, text="Subtitles", variable=self.subs_var).grid(row=0, column=0, sticky="w", padx=8, pady=2)
        ttk.Label(opt_frame, text="Languages (en,ckb,ar):").grid(row=0, column=1, sticky="w")
        ttk.Entry(opt_frame, textvariable=self.sub_langs_var, width=18).grid(row=0, column=2, padx=6)
        ttk.Label(opt_frame, text="Playlist items (1,3-5):").grid(row=1, column=1, sticky="w")
        ttk.Entry(opt_frame, textvariable=self.playlist_items_var, width=18).grid(row=1, column=2, padx=6, pady=2)
        ttk.Label(opt_frame, text="Login (private videos):").grid(row=2, column=1, sticky="w")
        cookie_row = ttk.Frame(opt_frame)
        cookie_row.grid(row=2, column=2, sticky="w", pady=2)
        ttk.Combobox(cookie_row, textvariable=self.cookies_browser_var, state="readonly",
                     values=["", "chrome", "edge", "firefox", "brave", "opera"], width=10).pack(side="left")
        ttk.Button(cookie_row, text="cookies.txt...", command=self.browse_cookies).pack(side="left", padx=4)
        ttk.Label(opt_frame, textvariable=self.cookies_file_var, foreground="#666").grid(
            row=3, column=1, columnspan=2, sticky="w", padx=8)

        # --- Download button ---
        self.download_btn = ttk.Button(self.root, text="Download", command=self.start_download)
        self.download_btn.pack(fill="x", padx=16, pady=8)

        # --- Progress ---
        prog_frame = ttk.Frame(self.root)
        prog_frame.pack(fill="x", padx=12, pady=4)
        self.progress = ttk.Progressbar(prog_frame, mode="determinate", maximum=100)
        self.progress.pack(fill="x")
        row = ttk.Frame(self.root)
        row.pack(fill="x", padx=12)
        ttk.Label(row, textvariable=self.percent_var).pack(side="left")
        ttk.Label(row, textvariable=self.speed_var).pack(side="right")

        # --- Status + log ---
        ttk.Label(self.root, textvariable=self.status_var).pack(anchor="w", padx=12)
        self.log = scrolledtext.ScrolledText(self.root, height=12, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, padx=12, pady=8)

    def _all_widgets(self, parent):
        for child in parent.winfo_children():
            yield child
            yield from self._all_widgets(child)

    def _apply_paste_support(self):
        for widget in self._all_widgets(self.root):
            if isinstance(widget, ttk.Entry):
                enable_paste(self.root, widget)

    # ------------------------------------------------------------- actions

    def toggle_topmost(self):
        self.root.attributes("-topmost", self.topmost_var.get())

    def toggle_audio(self):
        state = "disabled" if self.audio_only_var.get() else "normal"
        self.quality_box.configure(state="disabled" if self.audio_only_var.get() else "readonly")

    def refresh_license_label(self):
        state = lic.get_license_state()
        if state["premium"]:
            self.license_status_var.set(f"PREMIUM ({state['plan']})")
        else:
            self.license_status_var.set(f"FREE  ({state['free_count']}/{state['free_limit']} videos)")
        self.license_key_var.set(state["key"])

    def activate_license(self):
        key = self.license_key_var.get().strip()
        if not key:
            messagebox.showwarning("License", "Enter a license key first.")
            return
        ok, msg = lic.activate_key(key)
        self.refresh_license_label()
        if ok:
            messagebox.showinfo("License", msg)
        else:
            messagebox.showerror("License", msg)

    def browse_outdir(self):
        chosen = filedialog.askdirectory(title="Choose output folder")
        if chosen:
            self.outdir_var.set(chosen)

    def browse_cookies(self):
        chosen = filedialog.askopenfilename(
            title="Select cookies.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if chosen:
            self.cookies_file_var.set(chosen)

    def log_text(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    # ----------------------------------------------------------- download

    def start_download(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please paste a YouTube URL first.")
            return
        if self.downloading:
            return

        self.downloading = True
        self.current_title = None
        self.download_btn.configure(state="disabled")
        self.progress.configure(mode="determinate", value=0)
        self.percent_var.set("0%")
        self.speed_var.set("")
        self.status_var.set("Starting...")
        self.log_text("-" * 50)

        opts = self._build_opts(url)
        threading.Thread(target=self._run, args=(url, opts), daemon=True).start()

    def _build_opts(self, url):
        out_dir = Path(self.outdir_var.get().strip() or "downloads")
        out_dir.mkdir(parents=True, exist_ok=True)

        mode = self.mode_var.get()
        playlist_mode = (mode == "playlist") or (mode == "auto" and is_playlist_url(url))
        audio_only = self.audio_only_var.get()

        if audio_only:
            template = out_dir / "%(title)s.%(ext)s"
        elif playlist_mode:
            template = out_dir / "%(playlist_title)s" / "%(playlist_index)03d - %(title)s.%(ext)s"
        else:
            template = out_dir / "%(title)s.%(ext)s"

        opts = {
            "outtmpl": str(template),
            "noplaylist": not playlist_mode,
            "noprogress": True,
            "progress_hooks": [self.progress_hook],
            "postprocessor_hooks": [self.post_hook],
            "logger": QueueLogger(self.q),
            "continuedl": True,
            "retries": 10,
            "ignoreerrors": True,
            "windowsfilenames": True,
        }

        if not audio_only:
            q = lic.get_effective_quality(self.quality_var.get())
            if q != self.quality_var.get():
                self.log_text(f"[FREE] Quality reduced to {q} (free limit reached). Activate a key for full quality.")
            if q == "best":
                fmt = "bv*+ba/b"
            else:
                h = q.rstrip("p")
                fmt = f"bv*[height<={h}]+ba/b[height<={h}]/b"
            opts["format"] = fmt
            opts["merge_output_format"] = self.merge_format_var.get()

        if audio_only:
            opts["format"] = "bestaudio/best"
            opts["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": self.audio_format_var.get(),
                "preferredquality": self.audio_quality_var.get() or "192",
            }]

        if self.subs_var.get():
            opts["writesubtitles"] = True
            opts["writeautomaticsub"] = True
            langs = [l.strip() for l in self.sub_langs_var.get().split(",") if l.strip()]
            opts["subtitleslangs"] = langs or ["all"]

        items = self.playlist_items_var.get().strip()
        if items:
            opts["playlist_items"] = items

        browser = self.cookies_browser_var.get().strip()
        if browser:
            opts["cookiesfrombrowser"] = (browser,)
        cookies_file = self.cookies_file_var.get().strip()
        if cookies_file:
            opts["cookiefile"] = cookies_file

        ffmpeg = find_ffmpeg()
        if ffmpeg:
            opts["ffmpeg_location"] = ffmpeg

        deno = find_deno()
        if deno:
            opts["js_runtimes"] = {"deno": {"path": deno}}

        return opts

    def _run(self, url, opts):
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            self.q.put(("done", None))
        except Exception as exc:
            self.q.put(("error", str(exc)))

    # -------------------------------------------------------- hook + poll

    def progress_hook(self, d):
        if d["status"] == "finished":
            lic.record_download()
            return
        if d["status"] == "downloading":
            info = d.get("info_dict") or {}
            title = info.get("title")
            if title and title != self.current_title:
                self.current_title = title
                self.q.put(("log", f"Downloading: {title}"))
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            pct = (done / total * 100) if total else 0
            self.q.put(("progress", {
                "pct": pct,
                "speed": human_size(d.get("speed")),
                "eta": d.get("eta"),
            }))

    def post_hook(self, d):
        if d["status"] == "started":
            self.q.put(("status", "Processing..."))
        elif d["status"] == "finished":
            self.q.put(("status", ""))

    def poll_queue(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "progress":
                    self.progress["value"] = payload["pct"]
                    self.percent_var.set(f"{payload['pct']:.1f}%")
                    eta = payload["eta"] or 0
                    self.speed_var.set(f"{payload['speed']}/s  |  ETA {eta}s")
                elif kind == "status":
                    if payload:
                        self.progress.configure(mode="indeterminate")
                        self.progress.start(12)
                        self.status_var.set(payload)
                    else:
                        self.progress.stop()
                        self.progress.configure(mode="determinate")
                elif kind == "log":
                    self.log_text(payload)
                elif kind == "done":
                    self._finish(True, "Done. All downloads completed.")
                elif kind == "error":
                    self._finish(False, f"Error: {payload}")
        except queue.Empty:
            pass
        self.root.after(100, self.poll_queue)

    def _finish(self, ok, msg):
        self.downloading = False
        self.download_btn.configure(state="normal")
        self.progress.stop()
        self.progress.configure(mode="determinate")
        if ok:
            self.progress["value"] = 100
            self.percent_var.set("100%")
        self.status_var.set(msg)
        self.log_text(msg)

    def on_close(self):
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()

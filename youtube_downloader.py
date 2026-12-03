#!/usr/bin/env python3
"""
YouTube Video Downloader (single video + playlist)
A command-line tool built on yt-dlp.

Features:
  - Download a single video or a full playlist (auto-detected).
  - Choose video quality (best / 2160p / 1440p / 1080p / 720p / 480p / 360p).
  - Audio-only mode (mp3 / m4a / flac / wav / opus) via FFmpeg.
  - Download subtitles (manual + auto-generated).
  - Select specific playlist items (e.g. "1,3-5").
  - Resume interrupted downloads.
  - Custom cookies file for age-restricted / private videos.
"""

import argparse
import shutil
import sys
from pathlib import Path

try:
    import yt_dlp
except ImportError:
    print("[ERROR] yt-dlp is not installed.")
    print("        Install it with:  pip install -r requirements.txt")
    sys.exit(1)

import license as lic


def human_size(num):
    if num is None:
        return "?"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num < 1024 or unit == "TB":
            return f"{num:.1f}{unit}"
        num /= 1024
    return f"{num:.1f}TB"


def make_progress_hook():
    """Return a progress hook that prints a compact progress bar."""

    def hook(d):
        if d["status"] == "finished":
            lic.record_download()
            print("\n[OK] Download finished. Processing...")
            return
        if d["status"] != "downloading":
            return

        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        done = d.get("downloaded_bytes") or 0
        pct = (done / total * 100) if total else 0
        speed = human_size(d.get("speed"))
        eta = d.get("eta")

        bar_len = 40
        filled = int(bar_len * pct / 100)
        bar = "#" * filled + "-" * (bar_len - filled)

        line = f"\r[{bar}] {pct:5.1f}% | {speed}/s | ETA {eta}s     "
        sys.stdout.write(line)
        sys.stdout.flush()

    return hook


def is_playlist_url(url):
    return "list=" in url


def find_ffmpeg(explicit=None):
    """Locate ffmpeg and return its folder (or the explicit path, if given)."""
    if explicit:
        return explicit

    found = shutil.which("ffmpeg")
    if found:
        return str(Path(found).parent)

    # Frozen (PyInstaller): look next to the exe and inside the bundle.
    if getattr(sys, "frozen", False):
        bundle_dirs = []
        if hasattr(sys, "_MEIPASS"):
            bundle_dirs.append(Path(sys._MEIPASS))
        bundle_dirs.append(Path(sys.executable).parent)
        for d in bundle_dirs:
            for rel in ("ffmpeg.exe", "bin/ffmpeg.exe"):
                p = d / rel
                if p.exists():
                    return str(p.parent)

    home = Path.home()
    candidates = [
        home / "AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe",
        home / "AppData/Local/Microsoft/WindowsApps/ffmpeg.exe",
    ]
    packages = home / "AppData/Local/Microsoft/WinGet/Packages"
    if packages.exists():
        for d in packages.glob("Gyan.FFmpeg*"):
            for exe in d.rglob("ffmpeg.exe"):
                candidates.append(exe)

    for c in candidates:
        if c.exists():
            return str(c.parent)
    return None


def find_deno(explicit=None):
    """Locate the deno JS runtime and return its executable path, if available."""
    if explicit:
        return explicit

    found = shutil.which("deno")
    if found:
        return found

    # Frozen (PyInstaller): look next to the exe and inside the bundle.
    if getattr(sys, "frozen", False):
        bundle_dirs = []
        if hasattr(sys, "_MEIPASS"):
            bundle_dirs.append(Path(sys._MEIPASS))
        bundle_dirs.append(Path(sys.executable).parent)
        for d in bundle_dirs:
            p = d / "deno.exe"
            if p.exists():
                return str(p)

    home = Path.home()
    candidates = [
        home / "AppData/Local/Microsoft/WinGet/Links/deno.exe",
        home / "AppData/Local/Microsoft/WindowsApps/deno.exe",
    ]
    packages = home / "AppData/Local/Microsoft/WinGet/Packages"
    if packages.exists():
        for d in packages.glob("DenoLand.Deno*"):
            for exe in d.rglob("deno.exe"):
                candidates.append(exe)

    for c in candidates:
        if c.exists():
            return str(c)
    return None


def parse_args():
    p = argparse.ArgumentParser(
        description="YouTube video/playlist downloader (built on yt-dlp).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("url", help="YouTube URL: a single video or a playlist.")
    p.add_argument("-o", "--output-dir", default="downloads",
                   help="Folder to save the downloaded files into.")
    p.add_argument("-q", "--quality", default="best",
                   choices=["best", "2160p", "1440p", "1080p", "720p", "480p", "360p"],
                   help="Video quality (ignored in audio-only mode).")
    p.add_argument("--audio-only", action="store_true",
                   help="Download audio only (no video).")
    p.add_argument("--audio-format", default="mp3",
                   choices=["mp3", "m4a", "flac", "wav", "opus"],
                   help="Audio format used together with --audio-only.")
    p.add_argument("--audio-quality", default="192",
                   help="Audio bitrate/quality for lossy codecs (e.g. 192, 320).")
    p.add_argument("--subtitles", action="store_true",
                   help="Download subtitles / closed captions.")
    p.add_argument("--subtitle-langs", default=None,
                   help="Comma list of languages, e.g. en,ar,ckb. Default: all.")
    p.add_argument("--merge-format", default="mp4",
                   choices=["mp4", "mkv", "webm"],
                   help="Container used when merging video+audio.")
    p.add_argument("--playlist", action="store_true",
                   help="Force playlist mode.")
    p.add_argument("--single", action="store_true",
                   help="Force single-video mode.")
    p.add_argument("--playlist-items", default=None,
                   help="Playlist items to download, e.g. 1,3-5 or 10.")
    p.add_argument("--keep-going", action="store_true",
                   help="Continue downloading the rest when one item fails.")
    p.add_argument("--cookies", default=None,
                   help="Path to a cookies.txt file (for age/private videos).")
    p.add_argument("--proxy", default=None,
                   help="Proxy URL, e.g. http://127.0.0.1:8080.")
    p.add_argument("--ffmpeg-location", default=None,
                   help="Path to ffmpeg.exe or its folder (auto-detected when omitted).")
    p.add_argument("--activate", default=None,
                   help="Activate a premium key, e.g. --activate XXXX-XXXX-XXXX-XXXX-XXXX.")
    return p.parse_args()


def build_options(args):
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    playlist_mode = args.playlist or (not args.single and is_playlist_url(args.url))

    if args.audio_only:
        template = out_dir / "%(title)s.%(ext)s"
    elif playlist_mode:
        template = out_dir / "%(playlist_title)s" / "%(playlist_index)03d - %(title)s.%(ext)s"
    else:
        template = out_dir / "%(title)s.%(ext)s"

    opts = {
        "outtmpl": str(template),
        "noplaylist": not playlist_mode,
        "noprogress": True,              # we print our own progress bar
        "progress_hooks": [make_progress_hook()],
        "continuedl": True,              # resume interrupted downloads
        "retries": 10,
        "ignoreerrors": args.keep_going,
        "windowsfilenames": True,        # sanitize names for Windows
    }

    # Video quality
    if not args.audio_only:
        q = lic.get_effective_quality(args.quality)
        if q != args.quality:
            print(f"[FREE] Quality reduced to {q} (free limit reached). Activate a key for full quality.")
        if q == "best":
            fmt = "bv*+ba/b"
        else:
            h = q.rstrip("p")
            fmt = f"bv*[height<={h}]+ba/b[height<={h}]/b"
        opts["format"] = fmt
        opts["merge_output_format"] = args.merge_format

    # Audio-only extraction
    if args.audio_only:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": args.audio_format,
            "preferredquality": args.audio_quality,
        }]

    # Subtitles
    if args.subtitles:
        opts["writesubtitles"] = True
        opts["writeautomaticsub"] = True
        if args.subtitle_langs:
            opts["subtitleslangs"] = [l.strip() for l in args.subtitle_langs.split(",")]
        else:
            opts["subtitleslangs"] = ["all"]

    # Playlist selection
    if args.playlist_items:
        opts["playlist_items"] = args.playlist_items

    # Optional extras
    if args.cookies:
        opts["cookiefile"] = args.cookies
    if args.proxy:
        opts["proxy"] = args.proxy

    # FFmpeg (needed for audio extraction and video+audio merging)
    ffmpeg = find_ffmpeg(args.ffmpeg_location)
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    else:
        print("[WARN] FFmpeg not found. Audio-only and high-quality merging may fail.")
        print("       Install with:  winget install --id Gyan.FFmpeg")

    # JS runtime (deno) for full YouTube format extraction
    deno = find_deno()
    if deno:
        opts["js_runtimes"] = {"deno": {"path": deno}}

    return opts, playlist_mode


def main():
    args = parse_args()

    if args.activate:
        ok, msg = lic.activate_key(args.activate)
        print(("[OK] " if ok else "[ERROR] ") + msg)
        if not ok:
            sys.exit(1)

    opts, playlist_mode = build_options(args)
    state = lic.get_license_state()

    mode = "PLAYLIST" if playlist_mode else "SINGLE VIDEO"
    print(f"Mode      : {mode}")
    print(f"Target    : {args.url}")
    print(f"Output    : {args.output_dir}")
    print(f"Quality   : {'audio-only (' + args.audio_format + ')' if args.audio_only else args.quality}")
    if state["premium"]:
        print(f"License   : PREMIUM ({state['plan']})")
    else:
        print(f"License   : FREE ({state['free_count']}/{state['free_limit']} videos used)")
    print("-" * 50)

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([args.url])
    except Exception as exc:
        print(f"\n[ERROR] {exc}")
        sys.exit(1)

    print("\n[OK] All done.")


if __name__ == "__main__":
    main()

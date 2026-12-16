#!/usr/bin/env python3
"""Pick the caption track to request from watch, for YouTube videos.

Usage: caption_lang.py URL

Prints one line on stdout: the value to pass as watch's `--sub-lang`
(e.g. `en-orig`), or nothing when watch's default (`auto`) is fine.
Reasons go to stderr. Always exits 0, so a failure here never blocks a run.

Why: YouTube now lists AI caption tracks in ~20 languages and marks each one
"-orig". watch 0.3.x, in auto mode, then takes the alphabetically first
"-orig" track (often `ar-orig`) instead of the video's spoken language.
This script reads the video's language from yt-dlp metadata and returns the
matching `<lang>-orig` track: YouTube's own speech recognition of the audio.
Stdlib only; needs yt-dlp on PATH.
"""
import json
import re
import subprocess
import sys

YOUTUBE = re.compile(r"^https?://([a-z0-9-]+\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com)/", re.I)


def note(msg):
    print(f"[caption_lang] {msg}", file=sys.stderr)


def choose(info):
    """Return (sub_lang or None, reason)."""
    auto = {k for k, v in (info.get("automatic_captions") or {}).items() if v}
    manual = {k for k, v in (info.get("subtitles") or {}).items() if v and k != "live_chat"}
    origs = sorted(k for k in auto if k.endswith("-orig"))
    lang = (info.get("language") or "").strip()
    base = lang.split("-")[0].lower()
    if base and any(k.split("-")[0].lower() == base for k in manual):
        return None, f"manual {lang} subtitles exist; watch prefers them"
    if len(origs) <= 1:
        return None, f"{len(origs)} original auto track(s); watch's auto choice is safe"
    if not lang:
        return None, f"{len(origs)} '-orig' tracks and no video language in metadata; leaving auto"
    exact = [k for k in origs if k[:-5].lower() == lang.lower()]
    same = [k for k in origs if k[:-5].split("-")[0].lower() == base]
    pick = (exact or same or [None])[0]
    if pick:
        return pick, f"video language {lang}; {len(origs)} '-orig' tracks; using {pick}"
    return None, f"video language {lang} has no matching '-orig' track among {len(origs)}; leaving auto"


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return
    url = sys.argv[1]
    if not YOUTUBE.match(url):
        note("not a YouTube URL; leaving auto")
        return
    try:
        out = subprocess.run(
            ["yt-dlp", "--no-warnings", "--skip-download", "--no-playlist", "-J", url],
            capture_output=True, text=True, timeout=120,
        )
        info = json.loads(out.stdout)
    except Exception as exc:  # network, 429, missing yt-dlp: fall back to watch's default
        note(f"metadata lookup failed ({str(exc)[:120]}); leaving auto")
        return
    pick, reason = choose(info)
    note(reason)
    if pick:
        print(pick)


if __name__ == "__main__":
    main()

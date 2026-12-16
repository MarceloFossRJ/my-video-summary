#!/usr/bin/env python3
"""Look up the video ID and the caption track for a video source.

Usage: video_info.py SOURCE [--save-meta FILE]

SOURCE is a URL yt-dlp supports, or a local video path. Prints two lines on
stdout, read by SKILL.md step 2:

  video_id=<id>     prefix for asset file names (see GLOSSARY.md, "Video ID")
  sub_lang=<track>  value for watch's `--sub-lang` (e.g. `en-orig`), or empty
                    when watch's default (`auto`) is fine

With --save-meta FILE, also writes the front matter's metadata as JSON
(see docs/specs/front-matter/spec.md), from the same yt-dlp call:

  {"title", "channel", "upload_date", "source", "description"}

source is yt-dlp's webpage_url, else the URL as given, else a local file's
name (never its path). Other keys are null when unknown. The file is always
written, also when metadata fails.

Reasons go to stderr. Always exits 0 for any SOURCE, so a failure here
(including one writing FILE) never blocks a run.

Video ID: yt-dlp's `id` field. When the metadata lookup fails (offline,
HTTP 429), a YouTube URL's ID is read from the URL itself and any other URL
uses its last path segment; with nothing usable, the ID is "video". A
SOURCE without a scheme is treated as https. An existing local file uses its
file name without the extension, with no network call. Every ID is cleaned for file names: [A-Za-z0-9_-]
kept, other characters become "-", at most 32 characters.

Caption track (YouTube only): YouTube lists AI caption tracks in ~20
languages and marks each one "-orig". watch 0.3.x, in auto mode, then takes
the alphabetically first "-orig" track (often `ar-orig`) instead of the
video's spoken language. This picks the `<lang>-orig` track matching the
video's language in yt-dlp metadata: YouTube's own speech recognition.

Stdlib only; needs yt-dlp on PATH for URLs.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse

YOUTUBE = re.compile(r"^https?://([a-z0-9-]+\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com)/", re.I)


def note(msg):
    print(f"[video_info] {msg}", file=sys.stderr)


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


FALLBACK_ID = "video"  # when no source yields an ID, so asset names are never malformed


def clean_id(raw):
    """Make an ID safe in a file name: keep [A-Za-z0-9_-], others become "-", max 32 characters."""
    return re.sub(r"[^A-Za-z0-9_-]", "-", raw)[:32]


def path_segments(parts):
    """The non-empty path segments of a parsed URL."""
    return [seg for seg in parts.path.split("/") if seg]


def youtube_id(url):
    """The video ID written in a YouTube URL, or "" when there is none."""
    parts = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parts.query).get("v", [""])[0]
    if query:
        return query
    segs = path_segments(parts)
    if parts.netloc.lower().endswith("youtu.be") and segs:
        return segs[0]
    if len(segs) >= 2 and segs[0] in ("shorts", "embed", "live", "v"):
        return segs[1]
    return ""


def last_segment(url):
    """The last path segment of url, percent-decoded, or "" when the path is empty."""
    segs = path_segments(urllib.parse.urlparse(url))
    return urllib.parse.unquote(segs[-1]) if segs else ""


def metadata(url):
    """yt-dlp's metadata for url, or None when the lookup fails."""
    try:
        out = subprocess.run(
            ["yt-dlp", "--no-warnings", "--skip-download", "--no-playlist", "-J", url],
            capture_output=True, text=True, timeout=120,
        )
        return json.loads(out.stdout)
    except Exception as exc:  # network, 429, missing yt-dlp: fall back
        note(f"metadata lookup failed ({str(exc)[:120]})")
        return None


def emit(video_id, sub_lang):
    print(f"video_id={clean_id(video_id) or FALLBACK_ID}")
    print(f"sub_lang={sub_lang or ''}")


def save_meta(path, info, source):
    """Write the fields the front matter needs as JSON to path."""
    info = info or {}
    meta = {
        "title": info.get("title"),
        "channel": info.get("channel") or info.get("uploader"),
        "upload_date": info.get("upload_date"),
        "source": info.get("webpage_url") or source,
        "description": info.get("description"),
    }
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=2)
    except OSError as exc:  # never block the run
        note(f"could not save metadata to {path} ({exc.strerror})")


def main():
    ap = argparse.ArgumentParser(description="Print the video ID and caption track for SOURCE.")
    ap.add_argument("source")
    ap.add_argument("--save-meta", metavar="FILE", help="also write the front matter's metadata as JSON")
    args = ap.parse_args()
    source = args.source
    if os.path.isfile(source):  # a local file: no host, no network
        note("local file; using its name as the video ID")
        emit(os.path.splitext(os.path.basename(source))[0], None)
        if args.save_meta:
            save_meta(args.save_meta, None, os.path.basename(source))  # never the full path
        return
    url = source if "://" in source else f"https://{source}"
    is_youtube = bool(YOUTUBE.match(url))
    info = metadata(url)
    sub_lang = None
    if not is_youtube:
        note("not a YouTube URL; leaving auto")
    elif info is None:
        note("no metadata; leaving auto")
    else:
        sub_lang, reason = choose(info)
        note(reason)
    candidates = [(info or {}).get("id"), youtube_id(url) if is_youtube else "", last_segment(url)]
    emit(next((c for c in candidates if c), ""), sub_lang)
    if args.save_meta:
        save_meta(args.save_meta, info, url)


if __name__ == "__main__":
    main()

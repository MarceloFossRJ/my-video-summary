#!/usr/bin/env python3
"""Report the state my-video-summary needs before a run, as JSON.

Fields:
  watch_installed   bool   a watch plugin skill was found in the plugin cache
  watch_skill_dir   str    newest watch skill dir (contains SKILL.md, scripts/)
  watch_setup       dict   output of `setup.py --json` (null if not installed)
  onboarded         bool   my-video-summary first-run confirmation is recorded
  config_file       str    where that confirmation lives
  binaries          dict   ffmpeg / ffprobe / yt-dlp paths (null when missing)

Stdlib only. Never prints keys or secrets.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

CONFIG = os.path.expanduser("~/.config/my-video-summary/config")
CACHE_GLOB = os.path.expanduser("~/.claude/plugins/cache/*/watch/*/skills/watch")


def version_key(path):
    ver = path.split(os.sep)[-3]
    return [int(p) if p.isdigit() else p for p in re.split(r"[.\-]", ver)]


def find_watch():
    dirs = [d for d in glob.glob(CACHE_GLOB) if os.path.isfile(os.path.join(d, "scripts", "watch.py"))]
    if not dirs:
        return None
    try:
        return sorted(dirs, key=version_key)[-1]
    except TypeError:
        return sorted(dirs)[-1]


def onboarded():
    try:
        with open(CONFIG, encoding="utf-8") as fh:
            return any(line.strip() == "ONBOARDED=true" for line in fh)
    except OSError:
        return False


def watch_setup(skill_dir):
    try:
        out = subprocess.run(
            [sys.executable, os.path.join(skill_dir, "scripts", "setup.py"), "--json"],
            capture_output=True, text=True, timeout=60,
        )
        return json.loads(out.stdout)
    except Exception as exc:  # report, never crash preflight
        return {"error": str(exc)[:300]}


def main():
    skill_dir = find_watch()
    setup = watch_setup(skill_dir) if skill_dir else None
    keep = ("engine", "configured_engine", "first_run", "setup_complete", "can_proceed",
            "watch_detail", "configured_backend", "whisper_backend", "whisperx_ready",
            "gemini_key_present", "missing_binaries", "config_file", "error")
    if isinstance(setup, dict):
        setup = {k: setup[k] for k in keep if k in setup}
    print(json.dumps({
        "watch_installed": bool(skill_dir),
        "watch_skill_dir": skill_dir,
        "watch_setup": setup,
        "onboarded": onboarded(),
        "config_file": CONFIG,
        "binaries": {b: shutil.which(b) for b in ("ffmpeg", "ffprobe", "yt-dlp")},
    }, indent=2))


if __name__ == "__main__":
    main()

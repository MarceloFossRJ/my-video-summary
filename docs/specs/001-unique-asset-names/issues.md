# Issues: unique asset names

Implementation breakdown for [spec.md](spec.md). Do them in order; each one leaves the skill working.

---

## 1. `video_info.py`: return the video ID with the caption track

**Blocked by:** nothing

Rename `scripts/caption_lang.py` to `scripts/video_info.py` (`git mv`, to keep history) and extend it.

- Print `video_id=<id>` and `sub_lang=<track or empty>` on stdout. Keep reasons on stderr and the always-exit-0 rule.
- Fetch yt-dlp metadata for any URL; keep the `-orig` caption logic for YouTube only.
- ID source, in order: yt-dlp `id` → YouTube ID parsed from the URL → last URL path segment → `video`. A SOURCE that exists on disk uses its file stem and skips the network; a URL without a scheme is treated as `https://`.
- Apply the cleanup rule (`[A-Za-z0-9_-]`, others → `-`, max 32 characters).
- Update the module docstring and the stderr tag (`[video_info]`).
- Update every reference to the old name in the same change, so the skill keeps working: `SKILL.md` step 2 (read both values, record the video ID), README "How it works" step 2, `AGENTS.md`.
- Tests: `tests/test_video_info.py`, stdlib `unittest`, driving the script as a command with a stub `yt-dlp` on `PATH`.

**Done when:**
- `video_info.py https://www.youtube.com/watch?v=dQw4w9WgXcQ` prints `video_id=dQw4w9WgXcQ`.
- With yt-dlp forced to fail (e.g. `PATH` without it), YouTube URLs still give the right ID; `youtu.be/`, `shorts/`, `embed/` and `live/` forms all parse.
- For an existing file `"/tmp/My Talk (final).mp4"`, `video_info.py` prints `video_id=My-Talk--final-` and `sub_lang=`.
- The caption-track choice for a known multi-`-orig` video is unchanged from `caption_lang.py`.
- `grep -rn caption_lang` finds it only in this spec and its issues.

---

## 2. `media.py`: build asset names from `--id`, stem and video time

**Blocked by:** nothing (independent of #1)

- `still` and `gif`: add `--id`; treat `out` as a stem; build `<id>_<stem-basename>_<M>m<SS>s.<ext>` in the stem's directory.
- Parse the time argument as seconds, `M:SS` or `H:MM:SS`; format as `<M>m<SS>s` (minutes may exceed 59). A GIF uses its start time.
- Drop a trailing `.jpg`/`.gif` from the stem. Without `--id`, omit the prefix.
- Apply the same ID cleanup rule as #1 (share nothing; both scripts are standalone stdlib, so a small duplicated helper is fine).
- Print the final path (`gif` keeps its size/width/fps suffix and exit code 3).
- Update the usage docstring at the top of `media.py`.
- A bad or negative time is a clean usage error (exit 2), not a traceback.
- Update the commands in `references/media.md` in the same change, so the skill keeps working: stills step 2 and the GIFs section use `--id="$VIDEO_ID"` and a stem, describe the name format, and say to link the printed path; stills step 4 notes that a retake gets a new name and step 6 sweeps the old file.
- Tests: `tests/test_media.py`, driving `still`/`gif` as commands with real ffmpeg on a generated test-pattern clip (skipped without ffmpeg).

**Done when:**
- `media.py still v.mp4 754 assets/03-caching --id=dQw4w9WgXcQ` writes `assets/dQw4w9WgXcQ_03-caching_12m34s.jpg`.
- `4512` (or `1:15:12`) formats as `75m12s`; `12:34.6` formats as `12m34s`.
- `assets/03-caching.jpg` as the stem gives the same name as `assets/03-caching`.
- `gif` prints the built name and still enforces the 1 MB budget.

---

## 3. Docs: the duplicate check and the remaining examples

**Blocked by:** #1, #2

- `SKILL.md` step 6: the missing-file and unreferenced-asset checks still work with the new names; confirm, don't change, unless they break.
- `references/media.md`:
  - Stills step 3: the review-sheet glob still matches (`assets/*.jpg`).
  - Stills review: add the duplicate rule (same slide as another still). GIFs section: a still that repeats a frame of the GIF for the same topic, checked against the GIF's opening and closing frames.
- `README.md`: update the example tree.
- Check that `references/template.md`'s alt-text example (`assets/05-race-condition.gif`) is updated to the new format.

**Done when:** every command in the docs matches the scripts' new CLI.

---

## 4. Release: bump to 0.4.0 and run it end to end

**Blocked by:** #3

- `.claude-plugin/plugin.json`: `0.3.1` → `0.4.0`.
- Run `/my-video-summary` on one YouTube video and one local file; check the spec's acceptance list.

**Done when:** every item in the spec's Acceptance section has been checked on a real run.

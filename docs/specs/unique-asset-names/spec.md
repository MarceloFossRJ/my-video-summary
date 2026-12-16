# Spec: unique asset names

Status: agreed, not yet implemented · Target version: 0.4.0 · Branch: `feat/unique-asset-names`

Terms (Summary, Asset, Still, GIF, Video ID, Video time) are defined in [GLOSSARY.md](../../../GLOSSARY.md).

## Problem

Asset names today are generic (`assets/03-caching.jpg`):

1. **Names collide across summaries.** Two videos both produce `00-intro.jpg`, which clash as soon as assets from several summaries share one folder (e.g. an Obsidian attachments folder).
2. **Names don't say where in the video the asset came from.** The slide scan already names its previews with the video time (`slide_042_37m58s.jpg`), but that is lost when the final asset is extracted.
3. **Nothing prevents duplicate images.** Two topics can each get a still of the same slide, or a still can repeat what a neighbouring GIF already shows.

## Decisions

### Asset name format

```
<video-id>_<nn>-<topic>_<M>m<SS>s.<ext>
```

Example: `dQw4w9WgXcQ_03-caching_12m34s.jpg`, `dQw4w9WgXcQ_08-race_4m10s.gif`.

- **`<video-id>`**: yt-dlp's `id` field for the video's host. For YouTube it is always 11 characters (`[A-Za-z0-9_-]`); Vimeo uses digits; other hosts vary.
  - **Local file:** the file name without its extension (`~/Videos/system-design-talk.mp4` → `system-design-talk`).
  - **Cleanup rule** (applied to every ID): keep letters, digits, `-` and `_`, replace any other character with `-`, cut to 32 characters. YouTube IDs pass through unchanged. A leading `-` is allowed: file paths are always written as `assets/...`, so a name never reaches a command as a flag. The bare ID does when passed to `media.py`, so it always goes as `--id=VALUE` (below).
- **`<nn>-<topic>`**: unchanged from today (topic order, `00-intro` … `99-recap`).
- **`<M>m<SS>s`**: the asset's video time in minutes and seconds only, so times past an hour read `75m12s`. This matches the slide scan's preview names and the GRID MAP. A GIF uses its **start** time.
- **Separators**: `_` between the three parts, so the ID (which may contain `-`) and the topic stay readable.

### Out of scope

- The summary `.md` file and its folder keep their names (`<slug>/<slug>-summary.md`); step 6 already handles folder collisions.
- Mermaid diagrams are inline, not files: unaffected.
- No automatic image comparison: duplicates are caught by eye.

### Getting the video ID

- `scripts/caption_lang.py` is renamed to **`scripts/video_info.py`**. One yt-dlp metadata call returns both the caption track and the video ID, so no extra network request.
- Output: two `KEY=value` lines on stdout, `video_id=<id>` and `sub_lang=<track or empty>`, readable from both bash and zsh. Reasons still go to stderr; it still always exits 0.
- Metadata is now fetched for **every** yt-dlp URL, not only YouTube (non-YouTube URLs need it for the ID; the caption-track logic stays YouTube-only).
- Fallbacks, so a metadata failure (offline, HTTP 429) never blocks a run:
  - **YouTube URL:** the ID is parsed from the URL itself (`watch?v=`, `youtu.be/`, `shorts/`, `embed/`, `live/`), without needing the metadata call.
  - **Any URL:** then the last non-empty URL path segment, percent-decoded and cleaned.
  - **Nothing usable** (e.g. a URL with no path): the ID is `video`, so an asset name is never malformed.
  - **Local file:** a SOURCE that exists on disk uses its file stem; no network call at all. Anything else is a URL; one without a scheme is treated as `https://`.

### Building the names in `media.py`

- `media.py still` and `media.py gif` take **`--id <video-id>`** and an **output stem** instead of a full path:
  ```bash
  media.py still "$VIDEO" 12:34 assets/03-caching --id="$VIDEO_ID"
  # → assets/dQw4w9WgXcQ_03-caching_12m34s.jpg
  ```
- The script applies the cleanup rule to the ID, formats the video time from the time argument (accepting seconds, `M:SS` and `H:MM:SS`), adds the extension (`.jpg` / `.gif`), and **prints the final path** on stdout (the GIF line keeps its size/width/fps details).
- If the stem already ends in `.jpg` / `.gif`, that extension is dropped before building the name, so old-style calls don't produce `….jpg_12m34s.jpg`.
- The ID is always passed as `--id=VALUE`: a YouTube ID can start with `-`, and `--id -aB…` would be read as a new option.
- Without `--id`, the name is `<nn>-<topic>_<M>m<SS>s.<ext>` (video time still added), so a missing ID degrades gracefully.
- **Retakes**: a retake at a different time gets a different name. The old file loses its link in the summary, and step 6's existing sweep for unreferenced assets deletes it. No new cleanup logic.

### Duplicate check (review step)

In `references/media.md`, reject:

- a still showing the **same slide or screen** as another still (stills review step, on the review sheet), and
- a still that only repeats a frame of the **GIF for the same topic** (GIFs section, once the GIF exists: its opening and closing frames are grabbed into the work dir and viewed beside the still, since GIFs never appear on the stills review sheet; a build-up GIF ends on the fully built moment a still would capture).

Keep the one that best fits its topic; drop the other or retake it at a moment that shows something new.

### Docs and version

- `SKILL.md` step 2 reads both values from `video_info.py`; steps 5–6 use the new names.
- `references/media.md`: new naming, `--id`/stem commands, duplicate rule.
- `README.md`: example tree and "How it works" step 2.
- `.claude-plugin/plugin.json` → `0.4.0` (`marketplace.json` carries no version).

## Acceptance

- A YouTube run produces only assets named `<11-char-id>_<nn>-<topic>_<M>m<SS>s.(jpg|gif)`, and every link in the `.md` resolves.
- A local-file run uses the cleaned file stem as the prefix.
- With the network off, a YouTube URL still yields the correct ID.
- A retake at a new time leaves no orphan file after step 6.
- The review sheet of the final summary shows no two stills of the same slide.

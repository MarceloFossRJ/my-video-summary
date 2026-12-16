# Media: stills, GIFs, Mermaid

All extraction goes through `SKILL_DIR/scripts/media.py`. Use the **source video** (the report's **Local media** path), not the report frames: those are 512px previews and only good for choosing timestamps.

## Source video

- **Local engine:** the report's **Local media** is the video. If it is audio-only or missing, skip stills and GIFs and say so in the evidence notes.
- **Gemini engine:** there are no frames. If ffmpeg and yt-dlp are available, download a copy into the work dir and use it:
  `yt-dlp -f "bv*[height<=720]+ba/b[height<=720]" -o "$WORK/source.%(ext)s" "<url>"`
  If that fails or the tools are missing, use **Mermaid diagrams only**, and note in the summary that there are no screenshots.

## Finding the slides

watch samples a fixed number of frames (100 at `balanced`), so on long videos it misses most slides: one 55-minute talk had about 100 slide segments, and the report caught one. Run a **slide scan** whenever the video is longer than about 15 minutes, or the frame sheet shows even a few slides between camera shots:

```bash
media.py slides "$VIDEO" "$WORK/slides"
media.py sheet "$WORK/slides-sheet.jpg" --from-dir "$WORK/slides" --cols 10 --width 240
```

It splits frames by brightness (dark slides vs bright camera, using an automatic threshold) and saves one preview per segment, grabbed at its last slide frame, when the animation is fully built. File names carry the time (`slide_042_37m58s.jpg`), and `index.tsv` lists each segment's start, end and grab time. If it finds no segments, or picks up camera shots, rerun with `--polarity bright` (light slides, dark camera) or a manual `--threshold` (the run prints the one it used).

**Read every sheet together with its GRID MAP.** `sheet` prints one line per row (`[n] time name`, left to right). Take times from the map, never by counting tiles: counting tiles is how stills end up one slide off.

## What to include

Decide per video. Every asset should help the reader understand something.

- **Stills:** for **visual** videos, one or two per topic, at the moment the on-screen diagram is fully built. For **talking-head** videos, only frames that carry real content (a slide, code, a chart); possibly none.
- **GIFs:** only where the motion itself explains something (a race, a request flowing through a system, a build-up). **At most 4**, each **≤ 1 MB** (`media.py gif` enforces this). Keep clips to 10–25 s around the animated sequence.
- **Mermaid:** one diagram for each process or flow the video describes (sequences, decision flows, architectures), plus an overview diagram when the topics connect. These are your additions: the summary's evidence notes must say so.

## Stills: extract, verify, retake

1. Pick timestamps from the slide scan's grab times when you ran one (they are already fully built), otherwise from the transcript blocks and the frame sheet's GRID MAP. Without a scan, a moment 1–3 s *after* a topic's caption starts is usually the fully built slide.
2. Extract each one: `media.py still "$VIDEO" <time> "assets/<nn>-<topic>" --id="$VIDEO_ID"`. Number stems in topic order (`00-intro`, `01-…`, `99-recap`). The script names the file `<video-id>_<nn>-<topic>_<M>m<SS>s.jpg` (e.g. `PsM_4WTuI8Y_03-status-codes_0m52s.jpg`) and prints its path: link that printed path in the summary. Always write `--id=` with the `=`, because a video ID can start with `-`.
3. Build a review sheet of all stills **in filename order** (`media.py sheet "$WORK/review.jpg" assets/*.jpg --cols 4`) and view it.
4. Reject any still that is blank, half-animated, mid-transition, or already showing the next topic, and retake it 1–3 s earlier or later.
5. Reject any **duplicate**: a still showing the same slide or screen as another still. Keep the one that best fits its topic; drop the other, or retake it at a moment that shows something new.
6. Rebuild a review sheet of just the retakes and view it again. A retake at a new time gets a new name; link the new one, and step 6 of `SKILL.md` sweeps the old file.

Done when every still on the latest review sheets shows its intended slide fully built, and no two stills show the same thing.

## GIFs

`media.py gif "$VIDEO" <start> <seconds> "assets/<nn>-<topic>" --id="$VIDEO_ID"`. The file is named like a still, using the start time (`<video-id>_<nn>-<topic>_<M>m<SS>s.gif`), and the script prints its path. It reduces width and fps until the clip is under 1 MB. On exit code 3, shorten the clip or drop it.

When a topic has both a GIF and a still, check that the still adds something. Grab the GIF's opening and closing frames into the work dir:

```bash
media.py still "$VIDEO" <start> "$WORK/gif-<nn>-start"
media.py still "$VIDEO" <end> "$WORK/gif-<nn>-end"
```

`<end>` is the GIF's start plus its length minus 1 second, written as plain seconds (start `2:08`, 13 s long: `140`). Each command prints the path it wrote. Put the topic's still and both printed paths on one sheet, `media.py sheet "$WORK/gif-check.jpg" <still-path> <start-path> <end-path> --cols 3`, and view it. The closing frame matters most: a build-up GIF ends on the fully built moment, which is exactly what a still captures. If the still only repeats a frame of the GIF for the same topic, drop the still.

**Picture-in-picture layouts** (slide panel beside a webcam): add `--crop left` or `--crop right` to keep only the slide side (65% of the width by default; `right:0.6` for a different share; `W:H:X:Y` for an exact pixel box). The webcam's constant motion wastes the size budget, and without it the slide fills the whole GIF width, so small labels stay readable. Choose the side from the slide's position at that moment, since some videos switch sides between slides, and check one frame of the result. `--crop` also works on `still`, but full-frame stills are usually fine because stills have no size budget.

Done when every GIF is under budget, and no still repeats the GIF for the same topic.

## Mermaid

- Use fenced ` ```mermaid ` blocks. Prefer `flowchart LR` for pipelines, `sequenceDiagram` for request/retry/concurrency stories, and `flowchart TB` for overviews.
- Keep node labels short; use `<br/>` for a second line.
- Put a short code or SQL snippet beside a diagram only when it makes the idea concrete, and mark it as an illustration.

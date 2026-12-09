# Media: stills, GIFs, Mermaid

All extraction goes through `SKILL_DIR/scripts/media.py`. Use the **source video** (the report's **Local media** path), not the report frames: those are 512px previews and only good for choosing timestamps.

## Source video

- **Local engine:** the report's **Local media** is the video. If it is audio-only or missing, skip stills and GIFs and say so in the evidence notes.
- **Gemini engine:** there are no frames. If ffmpeg and yt-dlp are available, download a copy into the work dir and use it:
  `yt-dlp -f "bv*[height<=720]+ba/b[height<=720]" -o "$WORK/source.%(ext)s" "<url>"`
  If that fails or the tools are missing, use **Mermaid diagrams only**, and note in the summary that there are no screenshots.

## What to include

Decide per video. Every asset should help the reader understand something.

- **Stills:** for **visual** videos, one or two per topic, at the moment the on-screen diagram is fully built. For **talking-head** videos, only frames that carry real content (a slide, code, a chart); possibly none.
- **GIFs:** only where the motion itself explains something (a race, a request flowing through a system, a build-up). **At most 4**, each **≤ 1 MB** (`media.py gif` enforces this). Keep clips to 10–25 s around the animated sequence.
- **Mermaid:** one diagram for each process or flow the video describes (sequences, decision flows, architectures), plus an overview diagram when the topics connect. These are your additions: the summary's evidence notes must say so.

## Stills: extract, verify, retake

1. Pick timestamps from the transcript blocks and the frame sheet. A moment 1–3 s *after* a topic's caption starts is usually the fully built slide.
2. Extract each one: `media.py still "$VIDEO" <time> "assets/<nn>-<topic>.jpg"`. Number files in topic order (`00-intro`, `01-…`, `99-recap`).
3. Build a review sheet of all stills **in filename order** (`media.py sheet "$WORK/review.jpg" assets/*.jpg --cols 4`) and view it.
4. Reject any still that is blank, half-animated, mid-transition, or already showing the next topic. Retake it 1–3 s earlier or later, rebuild a review sheet of just the retakes, and view it again.

Done when every still on the latest review sheets shows its intended slide fully built.

## GIFs

`media.py gif "$VIDEO" <start> <seconds> "assets/<nn>-<topic>.gif"`. It reduces width and fps until the clip is under 1 MB. On exit code 3, shorten the clip or drop it.

## Mermaid

- Use fenced ` ```mermaid ` blocks. Prefer `flowchart LR` for pipelines, `sequenceDiagram` for request/retry/concurrency stories, and `flowchart TB` for overviews.
- Keep node labels short; use `<br/>` for a second line.
- Put a short code or SQL snippet beside a diagram only when it makes the idea concrete, and mark it as an illustration.

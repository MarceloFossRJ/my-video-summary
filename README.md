# my-video-summary

A Claude Code skill that turns a video URL into a **presentation-style Markdown summary**. The summary includes screenshots (each one checked by eye), short GIF clips of the key animations, and Mermaid diagrams. When it's done, it deletes its working files.

```
/my-video-summary https://www.youtube.com/watch?v=PsM_4WTuI8Y "interview prep"
```

It's built on the [watch](https://github.com/bradautomates/claude-video) plugin, which downloads the video, extracts frames and gets the transcript.

## What you get

```
<current dir>/
└── dont-attend-a-backend-interview-before-watching-this-video/
    ├── dont-attend-a-backend-interview-before-watching-this-video-summary.md
    └── assets/
        ├── PsM_4WTuI8Y_00-small-failures-cascade_0m16s.jpg
        ├── PsM_4WTuI8Y_03-status-codes_0m52s.jpg
        ├── PsM_4WTuI8Y_05-race-condition_2m08s.gif
        └── …
```

Asset names carry the video ID, the topic and the video time they were taken from, so assets from different summaries never collide when you copy them into one folder, such as an Obsidian attachments folder.

Every summary opens with a YAML front matter block, so it drops straight into an Obsidian vault or a Jekyll site:

```yaml
---
title: "Don't Attend a Backend Interview Before Watching This Video"
source: "https://www.youtube.com/watch?v=PsM_4WTuI8Y"
author:
  - "[[Cloud X Berry]]"
published: 2026-07-23
created: 2026-12-16
description: "In this video, Cloud x Berry breaks down 10 essential backend concepts every developer should understand. We explore how HTTP requests and APIs work, how authentication protects resources, and how database indexes make large datasets faster to search."
tags:
---
```

The author is the video's channel, as an Obsidian link. The description comes from the video description when that opens with a real account of the content; otherwise Claude writes one. Either way it is a single line in English. `tags` is left empty for you to fill in.

For a local video file, `source` is just the file name, never its full path, so a summary you publish doesn't reveal your home folder or user name. The title is the file name without its extension, and `author` and `published` are left empty.

Each summary has these sections:
- **Front matter:** the YAML block shown above.
- **Header:** title, channel, length and source link, plus the focus if you gave one.
- **Overview:** what the video is and its main point.
- **Contents:** a table of the topics with their timestamps.
- **One section per topic:** the key points, with screenshots, a GIF where the animation explains something, and a Mermaid diagram for each process.
- **Recap:** the video's own wrap-up and closing message.
- **Takeaways:** 2–4 practical points, tailored to the focus if you gave one.
- **Evidence notes:** where the captions came from, any gaps, and which diagrams were added rather than taken from the video.

The summary is always written in English, even when the only captions available are in another language or script.

## Install

**As a plugin (recommended):**

```
/plugin marketplace add MarceloFossRJ/my-video-summary
/plugin install my-video-summary@my-video-summary
```

Installed this way, the command has a prefix: `/my-video-summary:my-video-summary <url>`.

**For the short `/my-video-summary` command,** clone the repo and symlink the skill:

```bash
git clone https://github.com/MarceloFossRJ/my-video-summary.git
ln -s "$PWD/my-video-summary/skills/my-video-summary" ~/.claude/skills/my-video-summary
```

## Usage

```
/my-video-summary <url> [focus] [--out DIR] [--setup]
```

| Argument | Meaning |
|---|---|
| `<url>` | A YouTube URL, any other URL yt-dlp supports, or a local video file |
| `[focus]` | Optional text such as `"interview prep"`. Passed to watch as the question, and used to tailor the Takeaways |
| `--out DIR` | Where to create the summary folder. Defaults to the current directory |
| `--setup` | Run the first-time setup questions again |

If the output folder already exists, the skill asks whether to overwrite it or save to `<slug>-2/`. If you don't answer, it saves to `<slug>-2/`.

## First run

| Your situation | What happens |
|---|---|
| watch isn't installed | It installs watch (`claude plugin install watch@claude-video`), then asks watch's setup questions |
| watch is installed but has never been set up | It asks watch's setup questions: engine, then detail level and transcription backend |
| watch is already set up | It shows your current settings preselected; you confirm them or change them |

Your answers are saved through watch's own `setup.py`, in `~/.config/watch/.env`. The fact that setup is done is saved in `~/.config/my-video-summary/config`, so later runs go straight to summarizing.

## Requirements

- Claude Code
- Python 3.10+
- `ffmpeg`, `ffprobe` and `yt-dlp`. watch's setup installs these with Homebrew on macOS.
- Optional: a Gemini API key (for watch's Gemini engine), or the one-time WhisperX download (about 1.5 GB) for transcribing videos without captions.

## How it works

1. `scripts/preflight.py` checks whether watch is installed, whether it has been set up, and which tools are available.
2. `scripts/video_info.py` looks up the video ID (used to name the images), saves the metadata the front matter needs, and picks the caption track for the video's spoken language. YouTube marks AI caption tracks in many languages as "original", and watch's automatic choice can then pick the wrong one. watch's `watch.py` then runs, and its report is saved to a file in a temporary working folder.
3. `scripts/transcript.py` merges the repeated lines of auto-captions into readable 30-second blocks.
4. `scripts/media.py` does all the image work:
   - `sheet`: review sheets, with a printed grid map of the time and file behind each tile
   - `slides`: finds every slide segment in long videos by frame brightness
   - `still`: full-size screenshots
   - `gif`: GIFs that stay under 1 MB, with `--crop` to keep only the slide panel in picture-in-picture videos
5. Claude views every screenshot, retakes any that are blank or caught mid-animation, and drops duplicates: two stills of the same slide, or a still that only repeats a GIF. Then it writes the summary.
6. `scripts/frontmatter.py` puts the front matter at the top of the summary, from the saved metadata and the description Claude chose. Claude then checks that the block is there and every image link points to a real file, and deletes the working folder.

## Privacy

With watch's **local** engine, nothing leaves your machine except the download from the video site. With the **Gemini** engine, YouTube URLs are sent to Google. The skill itself sends nothing anywhere.

## License

AGPL-3.0. See [LICENSE](LICENSE).

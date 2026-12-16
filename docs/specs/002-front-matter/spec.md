# Spec: front matter

Status: implemented in 0.5.0 · Target version: 0.5.0 · Branch: `feat/front-matter`

Terms (Summary, Front matter, Channel, Description, Video description) are defined in [GLOSSARY.md](../../../GLOSSARY.md).

## Problem

A summary is plain Markdown. Note apps and site generators (Obsidian, Jekyll) read a summary's properties from a YAML **front matter** block at the top of the file. Without one, every summary has to be tagged and dated by hand before it fits into a vault or a site.

## Decisions

### The block

Every summary starts with this block, every key always present:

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

| Key | Value | When unknown |
|---|---|---|
| `title` | The video title from yt-dlp metadata; for a local file, its file name **without the extension** (as the video ID does); else the watch report's **Title** | never unknown |
| `source` | yt-dlp's clean `webpage_url`; else the URL as given. A **local file: its file name only**, never the full path (it would expose the home folder and user name in a file that may be published) | never unknown |
| `author` | The **channel** as one Obsidian link, `- "[[<channel>]]"`; else the watch report's **Uploader**. Never the speaker | `author:` with nothing after it |
| `published` | yt-dlp's `upload_date` as `YYYY-MM-DD` | `published:` with nothing after it |
| `created` | The date the summary is made, `YYYY-MM-DD`, local time | never unknown |
| `description` | See below. One line, at most 400 characters, English | never unknown |
| `tags` | Always `tags:` with nothing after it; the user adds tags later | — |

Dates are bare `YYYY-MM-DD` with no time of day, so Obsidian reads them as date properties and YAML as dates. Every string value is double-quoted and escaped, so titles and descriptions with `:`, `"`, `#`, `[` or `'` stay valid YAML. Inside the `[[…]]` link, characters Obsidian can't use in a link target (`[`, `]`, `|`, `#`, `^`) are removed.

### The description

- **The agent chooses the text.** If the **video description** opens with a real account of the content (not links, sponsors, timestamps or calls to action), use its first paragraph. Otherwise, or when there is no video description (local files), write one in English. The agent writes the chosen text to `$WORK/description.txt`; a file, because quotes and `$` would break a command-line argument.
- **The script makes it fit.** It joins the text onto one line (collapsing whitespace), and if it is longer than 400 characters cuts it at the last sentence end (`.`, `!`, `?`) within 400. With no sentence end in range, it cuts at the last space within 399 characters and adds `…`. The script never judges whether the text is a real summary.

### The visible header stays

The summary's `# <title>` and its Channel / Length / Source / Focus bullets stay as they are, so the note still reads on its own wherever front matter is hidden (GitHub, plain viewers). The small duplication is accepted.

### Getting the data: `video_info.py --save-meta FILE`

`video_info.py` already makes the run's one yt-dlp metadata call (step 2). With `--save-meta FILE` it also writes a JSON file holding what the front matter needs:

```json
{"title": "...", "channel": "...", "upload_date": "20260723", "source": "https://www.youtube.com/watch?v=PsM_4WTuI8Y", "description": "..."}
```

- `source` is `webpage_url`, else the URL as given (with `https://` added when it had no scheme), else for a local file its file name. Every other key is `null` when unknown.
- The file is always written, even when metadata fails, so later steps can rely on it. Writing it never changes stdout and never makes the script exit non-zero (AGENTS.md: helpers on the main path degrade, never block).
- No second network call: `frontmatter.py` reads this file.

### Writing the block: `frontmatter.py`

```bash
frontmatter.py <summary.md> --meta "$WORK/meta.json" --description "$WORK/description.txt" --report "$WORK/report.md"
```

- Fills each key from `--meta`, falling back to the watch report's **Title** and **Uploader** lines (`--report`) as the table above says.
- Formats dates, trims the description, quotes every value.
- Puts the block at the very top of the summary. If the file already starts with a front-matter block (`---` … `---`), that block is **replaced**, so a re-run or an overwrite never stacks two.
- Prints the summary's path. A missing or unreadable input is a clean one-line error (exit 2), not a traceback.

### In the skill

- **Step 2** runs `video_info.py … --save-meta "$WORK/meta.json"`.
- **Step 6**, after the summary is written and before the link check: the agent writes `$WORK/description.txt` (reading the video description from `meta.json`), then runs `frontmatter.py`. Its Done when adds: the file's first line is `---` and the block holds all seven keys.
- **`references/template.md`**: one line saying the front matter is added by `frontmatter.py` in step 6, never written by hand.
- **README**: "What you get" shows the block.
- **Version**: `0.4.0` → `0.5.0` (a feature).

### Out of scope

- The speaker as a second author; tags of any kind; a `date` or `layout` key for Jekyll (Jekyll reads front matter without them).
- Front matter for summaries made before 0.5.0.

## Acceptance

- A YouTube run's summary starts with the block; all seven keys are present; it loads with a YAML parser (Ruby's Psych, the one Jekyll uses) to the expected values; `published` and `created` load as dates.
- A title containing `: " # [ '` loads back unchanged.
- The description is one line of at most 400 characters; for `PsM_4WTuI8Y` it is the video description's first paragraph (445 characters) cut at its last sentence end within 400 (251 characters, as in the example above).
- A local-file run: `source` is the file name only, `author:` and `published:` are empty, and the block still loads.
- Running `frontmatter.py` twice on the same summary leaves exactly one block.
- With yt-dlp unavailable, the block is still written, from the watch report and the URL as given.

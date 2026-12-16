# Issues: front matter

Implementation breakdown for [spec.md](spec.md). Do them in order; each one leaves the skill working, and a CLI change updates its docs in the same commit (AGENTS.md).

---

## 1. `video_info.py --save-meta FILE`

**Blocked by:** nothing

- Add an optional `--save-meta FILE`; the single positional SOURCE stays. Arguments are hand-parsed, not argparse, so misuse still prints the usage line and exits 0, and a SOURCE starting with `-` is still a source.
- `channel` is yt-dlp's `channel` only (null when absent), never `uploader`; the Uploader fallback belongs to `frontmatter.py`.
- Write `{"title", "channel", "upload_date", "source", "description"}` as JSON. `source`: `webpage_url` → URL as given (with `https://` when it had no scheme) → a local file's name. Other keys `null` when unknown.
- Always write the file, also when metadata fails or SOURCE is a local file. A failure to write it is a note on stderr; stdout and the exit code (0) are unchanged.
- Update the module docstring.
- Tests in `tests/test_video_info.py`, same stub-`yt-dlp` seam.

**Done when:**
- With metadata, the file holds the stub's title, channel, upload date, `webpage_url` and description.
- With yt-dlp failing, it holds `source` = the URL as given and `null` elsewhere; stdout is unchanged from today.
- For a local file `/x/My Talk.mp4`, `source` is `My Talk.mp4` and no path appears anywhere in the file.
- Without `--save-meta`, behaviour and output are exactly as before.

---

## 2. `frontmatter.py`: write the block into a summary

**Blocked by:** nothing (independent of #1; it reads the JSON shape the spec defines)

- New standalone stdlib script `scripts/frontmatter.py <summary.md> --meta FILE --description FILE --report FILE`.
- Fill keys per the spec's table, with the watch report's **Title** / **Uploader** as fallbacks; `created` is today's local date.
- Description: one line, whitespace collapsed; over 400 characters, cut at the last sentence end within 400, else at the last space within 399 plus `…`.
- Double-quote and escape every string; strip `[ ] | # ^` from the name inside `[[…]]`.
- Replace an existing leading front-matter block, else prepend. Print the summary's path.
- Missing or unreadable inputs: a one-line error, exit 2.
- Tests in `tests/test_frontmatter.py`, driving the script as a command. When `ruby` is available, load the block with Psych and compare values (skip that check otherwise).

**Done when:**
- A summary gets the block with all seven keys, in the spec's order, and its body is unchanged below it.
- A title `A: "quoted" # not a comment [x] 'y'` loads back unchanged; `published`/`created` load as dates.
- A 1,500-character, multi-line description becomes one line ≤ 400 characters ending at a sentence end.
- With `channel`/`upload_date` null and no Uploader in the report, `author:` and `published:` are empty and the block still loads.
- Running it twice leaves one block.

---

## 3. Wire it into the skill

**Blocked by:** #1, #2

- `SKILL.md` step 2: add `--save-meta "$WORK/meta.json"` to the `video_info.py` call.
- `SKILL.md` step 6: after writing the summary, write `$WORK/description.txt` (the spec's rule: the video description's first paragraph when it is a real account of the content, else your own English text), run `frontmatter.py`, then the link check. Done when adds: first line is `---` and the block has all seven keys.
- `references/template.md`: one line that the front matter comes from `frontmatter.py` in step 6, never by hand.
- `README.md`: show the block under "What you get"; add `frontmatter.py` to "How it works".

**Done when:** every command in the docs matches the scripts' CLIs, and the step 6 snippet runs under bash and zsh.

---

## 4. Release: bump to 0.5.0 and run it end to end

**Blocked by:** #3

- `.claude-plugin/plugin.json`: `0.4.0` → `0.5.0`.
- Run the skill's steps on `PsM_4WTuI8Y` and on a local file; check the spec's Acceptance list item by item and record it in the PR.

**Done when:** every Acceptance item has been checked on a real run.

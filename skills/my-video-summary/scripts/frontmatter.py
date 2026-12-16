#!/usr/bin/env python3
"""Put the front matter block at the top of a summary.

Usage: frontmatter.py SUMMARY.md --meta META.json --description DESCRIPTION.txt --report REPORT.md

  META.json        written by `video_info.py --save-meta` (title, channel, upload_date, source)
  DESCRIPTION.txt  the description the agent chose (see GLOSSARY.md, "Description")
  REPORT.md        watch's report; its Title and Uploader lines are the fallbacks

Writes, in this order, every key always present (spec: docs/specs/002-front-matter/spec.md):

  ---
  title: "<title>"                 metadata title, else a local file's name without its extension, else the report's Title
  source: "<url or file name>"
  author:
    - "[[<channel>]]"              the channel, else the report's Uploader; empty when unknown
  published: YYYY-MM-DD            upload date; empty when unknown
  created: YYYY-MM-DD              today, local time
  description: "<one line>"        at most MAX_DESCRIPTION characters, cut at a sentence end
  tags:
  ---

Strings are YAML double-quoted (JSON string syntax, a subset of YAML's, with
DEL, C1 controls, U+2028/2029 and BOM escaped), so any title loads back
unchanged. Characters an Obsidian link can't hold ([ ] | # ^) are removed from
the link; a name with nothing left counts as unknown. A front matter block
already at the top of the summary (only key lines between its `---` rules) is
replaced, never stacked; any other `---` is body. Prints the summary's path.

Exits 2 with one line on stderr, leaving the summary untouched, when an input
is missing or unreadable, the metadata isn't a JSON object, the title, source
or description would be empty, or the summary can't be written. The file is
replaced atomically and keeps its permissions.
Stdlib only.
"""
import argparse
import datetime
import json
import os
import re
import tempfile


YAML_UNSAFE = re.compile("[\x7f-\x9f\u2028\u2029\ufeff]")  # json.dumps leaves these raw; YAML rejects or folds them


def quote(text):
    """A YAML double-quoted string: json.dumps (JSON string syntax is a subset of YAML's),
    with the characters YAML treats differently escaped as \\uXXXX."""
    return YAML_UNSAFE.sub(lambda m: f"\\u{ord(m[0]):04x}", json.dumps(text, ensure_ascii=False))


def link_target(name):
    """name without the characters an Obsidian link target can't hold; "" when nothing is left."""
    return re.sub(r"[][|#^]", "", name or "").strip()


MAX_DESCRIPTION = 400


def fit(text):
    """One line of at most MAX_DESCRIPTION characters: cut at the last sentence end within
    the limit, else at the last space before it, followed by an ellipsis."""
    text = " ".join(text.split())
    if len(text) <= MAX_DESCRIPTION:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?= |$)", text) if m.end() <= MAX_DESCRIPTION]
    if ends:
        return text[:ends[-1]]
    cut = text.rfind(" ", 0, MAX_DESCRIPTION)
    return text[:cut if cut > 0 else MAX_DESCRIPTION - 1] + "…"


def report_field(report, name):
    """A header field of the watch report (`- **Title:** …`), or None."""
    m = re.search(rf"^- \*\*{name}:\*\* *(.+?) *$", report, re.M)
    return m[1] if m else None


def local_file_title(source):
    """A local file's name without its extension, when source is a file name rather than a URL."""
    if not source or "://" in source:
        return None
    return os.path.splitext(source)[0] or None


class MissingValue(ValueError):
    """A key the spec says is never unknown came out empty."""


def front_matter(meta, description, report):
    """The front matter block, ending in a newline. Raises MissingValue for an empty title, source or description."""
    if not isinstance(meta, dict):
        raise MissingValue("the metadata file is not a JSON object")
    source = meta.get("source")
    title = meta.get("title") or local_file_title(source) or report_field(report, "Title")
    description = fit(description)
    for key, value in (("title", title), ("source", source), ("description", description)):
        if not value:
            raise MissingValue(f"no {key}: it is never left empty")
    author = link_target(meta.get("channel")) or link_target(report_field(report, "Uploader"))
    date = meta.get("upload_date") or ""
    lines = [
        "---",
        f"title: {quote(title)}",
        f"source: {quote(source)}",
        "author:" + (f"\n  - {quote('[[' + author + ']]')}" if author else ""),
        "published:" + (f" {date[:4]}-{date[4:6]}-{date[6:]}" if re.fullmatch(r"\d{8}", date) else ""),
        f"created: {datetime.date.today().isoformat()}",
        f"description: {quote(description)}",
        "tags:",
        "---",
    ]
    return "\n".join(lines) + "\n"


# Only key lines, indented list items or blank lines between the rules: a `---` rule that opens the
# body is not front matter. An empty block counts.
LEADING_BLOCK = re.compile(r"\A---\n(?:[\w-]+:.*\n|[ \t]+.*\n|\n)*?---(?:\n|\Z)\n?")


def without_front_matter(text):
    """text minus a front matter block at its very top (later `---` rules are body)."""
    return LEADING_BLOCK.sub("", text, count=1)


def write_atomically(path, text):
    """Replace path with text, or leave it untouched if anything fails."""
    data = text.encode("utf-8")  # fails here, before the summary is touched
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".frontmatter-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, os.stat(path).st_mode & 0o7777)  # mkstemp makes 0600; keep the summary's mode
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("summary")
    ap.add_argument("--meta", required=True)
    ap.add_argument("--description", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    try:
        meta = json.loads(read(args.meta))
        description = read(args.description)
        report = read(args.report)
        body = without_front_matter(read(args.summary))
    except (OSError, ValueError) as exc:  # missing, unreadable, or not JSON
        ap.exit(2, f"frontmatter.py: cannot read input: {exc}\n")
    try:
        text = front_matter(meta, description, report) + "\n" + body
    except MissingValue as exc:
        ap.exit(2, f"frontmatter.py: {exc}\n")
    try:
        write_atomically(args.summary, text)
    except (OSError, ValueError) as exc:  # unwritable file, or text that can't be encoded
        ap.exit(2, f"frontmatter.py: cannot write {args.summary}: {exc}\n")
    print(args.summary)


if __name__ == "__main__":
    main()

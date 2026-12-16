#!/usr/bin/env python3
"""Put the front matter block at the top of a summary.

Usage: frontmatter.py SUMMARY.md --meta META.json --description DESCRIPTION.txt --report REPORT.md

  META.json        written by `video_info.py --save-meta` (title, channel, upload_date, source)
  DESCRIPTION.txt  the description the agent chose (see GLOSSARY.md, "Description")
  REPORT.md        watch's report; its Title and Uploader lines are the fallbacks

Writes, in this order, every key always present (spec: docs/specs/front-matter/spec.md):

  ---
  title: "<title>"                 metadata title, else the report's Title
  source: "<url or file name>"
  author:
    - "[[<channel>]]"              the channel, else the report's Uploader; empty when unknown
  published: YYYY-MM-DD            upload date; empty when unknown
  created: YYYY-MM-DD              today, local time
  description: "<one line>"        at most 400 characters, cut at a sentence end
  tags:
  ---

Strings are YAML double-quoted (JSON string syntax, a subset of YAML's), so any
title stays valid. Characters an Obsidian link can't hold ([ ] | # ^) are
removed from the link. A front matter block already at the top of the summary
is replaced, never stacked; `---` rules further down are body. Prints the
summary's path. A missing or unreadable input exits 2 with one line on stderr,
and the summary is left untouched.
Stdlib only.
"""
import argparse
import datetime
import json
import re


def quote(text):
    """A YAML double-quoted string. JSON string syntax is a subset of YAML's, so json.dumps escapes correctly."""
    return json.dumps(text, ensure_ascii=False)


def link(name):
    """An Obsidian link to name, without the characters a link target can't hold."""
    return f"[[{re.sub(r'[][|#^]', '', name).strip()}]]"


MAX_DESCRIPTION = 400


def fit(text):
    """One line of at most 400 characters: cut at the last sentence end within 400,
    else at the last space within 399 with an ellipsis."""
    text = " ".join(text.split())
    if len(text) <= MAX_DESCRIPTION:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?= |$)", text[:MAX_DESCRIPTION])]
    if ends:
        return text[:ends[-1]]
    cut = text.rfind(" ", 0, MAX_DESCRIPTION)
    return text[:cut if cut > 0 else MAX_DESCRIPTION - 1] + "…"


def report_field(report, name):
    """A header field of the watch report (`- **Title:** …`), or None."""
    m = re.search(rf"^- \*\*{name}:\*\* *(.+?) *$", report, re.M)
    return m[1] if m else None


def block(meta, description, report):
    title = meta.get("title") or report_field(report, "Title") or ""
    author = meta.get("channel") or report_field(report, "Uploader")
    date = meta.get("upload_date") or ""
    lines = [
        "---",
        f"title: {quote(title)}",
        f"source: {quote(meta.get('source') or '')}",
        "author:" + (f"\n  - {quote(link(author))}" if author else ""),
        "published:" + (f" {date[:4]}-{date[4:6]}-{date[6:]}" if re.fullmatch(r"\d{8}", date) else ""),
        f"created: {datetime.date.today().isoformat()}",
        f"description: {quote(fit(description))}",
        "tags:",
        "---",
    ]
    return "\n".join(lines) + "\n"


LEADING_BLOCK = re.compile(r"\A---\n.*?\n---\n\n?", re.S)


def without_front_matter(text):
    """text minus a front matter block at its very top (later `---` rules are body)."""
    return LEADING_BLOCK.sub("", text, count=1)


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
    with open(args.summary, "w", encoding="utf-8") as fh:
        fh.write(block(meta, description, report) + "\n" + body)
    print(args.summary)


if __name__ == "__main__":
    main()

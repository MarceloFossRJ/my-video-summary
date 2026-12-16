"""Tests for scripts/frontmatter.py, run the way the skill runs it: as a command.

YAML checks load the block with Ruby's Psych (the parser Jekyll uses); they are skipped without ruby.
Run: python3 -m unittest discover tests
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "my-video-summary", "scripts", "frontmatter.py")
TODAY = datetime.date.today().isoformat()
BODY = "# Don't Attend a Backend Interview Before Watching This Video\n\n- **Channel:** Cloud X Berry\n"
META = {"title": "Don't Attend a Backend Interview Before Watching This Video", "channel": "Cloud X Berry",
        "upload_date": "20260723", "source": "https://www.youtube.com/watch?v=PsM_4WTuI8Y",
        "description": "In this video, we cover 10 concepts.\n\nSubscribe!"}
REPORT = "# Watch report\n\n- **Title:** Report Title\n- **Uploader:** Report Uploader\n- **Duration:** 05:10\n"

RUBY_LOAD = """
require "yaml"; require "json"; require "date"
block = STDIN.read.split(/^---\\n/)[1]
h = YAML.safe_load(block, permitted_classes: [Date])
puts JSON.dump(h.transform_values { |v| [v.class.name, v.is_a?(Date) ? v.to_s : v] })
"""


def load_yaml(text):
    """The front matter loaded by Psych, as {key: [ruby class, value]}."""
    out = subprocess.run(["ruby", "-e", RUBY_LOAD], input=text, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class FrontMatterCase(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.dir = work.name
        self.summary = self.write("x-summary.md", BODY)
        self.description = self.write("description.txt", "In this video, we cover 10 concepts.\n")
        self.meta = self.write("meta.json", json.dumps(META))
        self.report = self.write("report.md", REPORT)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def run_script(self, *extra):
        """Run frontmatter.py on the summary; return (stdout, stderr, exit code)."""
        out = subprocess.run([sys.executable, SCRIPT, self.summary, "--meta", self.meta,
                              "--description", self.description, "--report", self.report, *extra],
                             capture_output=True, text=True)
        return out.stdout.strip(), out.stderr, out.returncode

    def result(self):
        with open(self.summary, encoding="utf-8") as fh:
            return fh.read()


class Block(FrontMatterCase):
    def test_summary_gets_the_block_above_an_unchanged_body(self):
        stdout, _, code = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(stdout, self.summary)
        self.assertEqual(self.result(), f"""---
title: "Don't Attend a Backend Interview Before Watching This Video"
source: "https://www.youtube.com/watch?v=PsM_4WTuI8Y"
author:
  - "[[Cloud X Berry]]"
published: 2026-07-23
created: {TODAY}
description: "In this video, we cover 10 concepts."
tags:
---

{BODY}""")


    def test_without_metadata_title_and_author_come_from_the_report(self):
        self.write("meta.json", json.dumps({"title": None, "channel": None, "upload_date": None,
                                            "source": "https://youtu.be/PsM_4WTuI8Y", "description": None}))
        self.run_script()
        head = self.result().split("\n---\n")[0]
        self.assertIn('\ntitle: "Report Title"\n', head)
        self.assertIn('\nauthor:\n  - "[[Report Uploader]]"\n', head)
        self.assertIn('\nsource: "https://youtu.be/PsM_4WTuI8Y"\n', head)
        self.assertIn("\npublished:\n", head)

    def test_unknown_author_and_published_are_empty(self):
        self.write("meta.json", json.dumps({"title": None, "channel": None, "upload_date": None,
                                            "source": "My Talk.mp4", "description": None}))
        self.write("report.md", "- **Title:** My Talk\n- **Duration:** 01:00\n")
        self.run_script()
        self.assertEqual(self.result().split("\n---\n")[0], f"""---
title: "My Talk"
source: "My Talk.mp4"
author:
published:
created: {TODAY}
description: "In this video, we cover 10 concepts."
tags:""")
        if shutil.which("ruby"):
            loaded = load_yaml(self.result())
            self.assertEqual(loaded["author"], ["NilClass", None])
            self.assertEqual(loaded["published"], ["NilClass", None])

    def test_running_twice_leaves_one_block_and_the_body_intact(self):
        body = BODY + "\n---\n\n## 01 · HTTP (0:30)\n\n---\n\n## Recap\n"
        self.write("x-summary.md", body)
        self.run_script()
        first = self.result()
        self.write("description.txt", "A second, different description.")
        self.run_script()
        second = self.result()
        self.assertEqual(second.count("\ntitle: "), 1)
        self.assertTrue(second.endswith("\n---\n\n" + body))
        self.assertIn('description: "A second, different description."', second)
        self.assertEqual(second.replace("A second, different description.", "In this video, we cover 10 concepts."), first)
    def test_missing_or_unreadable_input_is_a_clean_error(self):
        cases = [("missing meta", "meta.json", None), ("broken meta", "meta.json", "{not json"),
                 ("missing description", "description.txt", None), ("missing report", "report.md", None)]
        for name, file, content in cases:
            with self.subTest(name):
                self.setUp()
                if content is None:
                    os.remove(os.path.join(self.dir, file))
                else:
                    self.write(file, content)
                _, stderr, code = self.run_script()
                self.assertEqual(code, 2)
                self.assertNotIn("Traceback", stderr)
                self.assertEqual(len(stderr.strip().splitlines()), 1)
                self.assertEqual(self.result(), BODY)
    def test_bad_metadata_never_empties_the_summary(self):
        with open(os.path.join(self.dir, "meta.json"), "w", encoding="utf-8") as fh:
            fh.write('{"title": "a\\ud800", "source": "s"}')  # a lone surrogate: valid JSON, unwritable text
        _, stderr, code = self.run_script()
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", stderr)
        self.assertEqual(self.result(), BODY)

    def test_a_never_unknown_key_left_empty_is_a_clean_error(self):
        cases = [("no title anywhere", {**META, "title": None}, "- **Uploader:** u\n", "text"),
                 ("no source", {**META, "source": None}, REPORT, "text"),
                 ("empty description", META, REPORT, " \n\n "),
                 ("meta not an object", [1, 2], REPORT, "text")]
        for name, meta, report, description in cases:
            with self.subTest(name):
                self.setUp()
                self.write("meta.json", json.dumps(meta))
                self.write("report.md", report)
                self.write("description.txt", description)
                _, stderr, code = self.run_script()
                self.assertEqual(code, 2)
                self.assertNotIn("Traceback", stderr)
                self.assertEqual(len(stderr.strip().splitlines()), 1)
                self.assertEqual(self.result(), BODY)

    def test_a_local_file_title_drops_the_extension_watch_reports(self):
        self.write("meta.json", json.dumps({"title": None, "channel": None, "upload_date": None,
                                            "source": "Backend Interview (2026).mp4", "description": None}))
        self.write("report.md", "- **Title:** Backend Interview (2026).mp4\n- **Duration:** 05:10\n")
        self.run_script()
        self.assertIn('\ntitle: "Backend Interview (2026)"\n', self.result())
        self.assertIn('\nsource: "Backend Interview (2026).mp4"\n', self.result())

    def test_a_local_file_without_any_title_uses_its_name(self):
        self.write("meta.json", json.dumps({"title": None, "channel": None, "upload_date": None,
                                            "source": "My Talk (final).mp4", "description": None}))
        self.write("report.md", "## Answer (from Gemini)\n\nNo header fields here.\n")
        _, _, code = self.run_script()
        self.assertEqual(code, 0)
        self.assertIn('\ntitle: "My Talk (final)"\n', self.result())

    def test_a_channel_with_nothing_linkable_counts_as_unknown(self):
        self.write("meta.json", json.dumps({**META, "channel": "#|^"}))
        self.run_script()
        self.assertIn('\nauthor:\n  - "[[Report Uploader]]"\n', self.result())
        self.setUp()
        self.write("meta.json", json.dumps({**META, "channel": "#|^"}))
        self.write("report.md", "- **Title:** t\n- **Uploader:** [|]\n")
        self.run_script()
        self.assertIn("\nauthor:\npublished: 2026-07-23\n", self.result())

    def test_the_summary_keeps_its_permissions(self):
        os.chmod(self.summary, 0o644)
        self.run_script()
        self.assertEqual(os.stat(self.summary).st_mode & 0o777, 0o644)

    def test_a_leading_rule_without_front_matter_is_body(self):
        body = "---\n\n# Intro\n\nkeep me\n\n---\n\n## Rest\n"
        self.write("x-summary.md", body)
        self.run_script()
        self.assertTrue(self.result().endswith("tags:\n---\n\n" + body))

    def test_an_empty_leading_block_is_replaced(self):
        self.write("x-summary.md", "---\n---\n\n" + BODY)
        self.run_script()
        self.assertEqual(self.result().count("---\n"), 2)
        self.assertTrue(self.result().endswith("tags:\n---\n\n" + BODY))

# First paragraph of PsM_4WTuI8Y's video description (445 characters on one line), and the spec's
# worked result: cut at its last sentence end within 400 characters (251 characters).
PARAGRAPH = ("In this video, Cloud x Berry breaks down 10 essential backend concepts every developer should\n"
             "understand. We explore how HTTP requests and APIs work, how authentication protects resources,  and how\n"
             "database indexes make large datasets faster to search. You will also learn why transactions prevent "
             "inconsistent data, how concurrency creates race conditions, and how caching with tools like Redis "
             "improves performance while reducing database load.")
CUT = ("In this video, Cloud x Berry breaks down 10 essential backend concepts every developer should understand. "
       "We explore how HTTP requests and APIs work, how authentication protects resources, and how database "
       "indexes make large datasets faster to search.")

class Description(FrontMatterCase):
    def description_written(self, text):
        self.write("description.txt", text)
        self.run_script()
        line = next(l for l in self.result().splitlines() if l.startswith("description: "))
        return json.loads(line[len("description: "):])

    def test_long_multiline_text_is_cut_at_a_sentence_end(self):
        text = PARAGRAPH + "\n\n" + "If this helped you, subscribe and share it with a friend. " * 18
        self.assertGreater(len(text), 1400)
        self.assertEqual(self.description_written(text), CUT)
        self.assertEqual(len(CUT), 251)

    def test_without_a_sentence_end_it_cuts_at_a_space_with_an_ellipsis(self):
        result = self.description_written("word " * 100)
        self.assertEqual(result, ("word " * 80).rstrip() + "…")
        self.assertEqual(len(result), 400)

    def test_a_period_inside_a_number_at_the_limit_is_not_a_sentence_end(self):
        text = "word " * 79 + "abc1.2 and more words after the limit"
        self.assertEqual(text[399], ".")
        self.assertEqual(self.description_written(text), ("word " * 79).rstrip() + "…")

    def test_short_text_is_joined_onto_one_line(self):
        self.assertEqual(self.description_written("  Two\nlines,   one   line.\n"), "Two lines, one line.")


@unittest.skipUnless(shutil.which("ruby"), "needs ruby for a real YAML parser")
class Yaml(FrontMatterCase):
    def test_hostile_title_loads_back_unchanged_and_dates_are_dates(self):
        title = "A: \"quoted\" # not a comment [x] 'y' \\ back {z}: — ünïcode"
        self.write("meta.json", json.dumps({**META, "title": title, "channel": "Ch: \"one\" #1"}))
        self.run_script()
        loaded = load_yaml(self.result())
        self.assertEqual(loaded["title"], ["String", title])
        self.assertEqual(loaded["author"], ["Array", ["[[Ch: \"one\" 1]]"]])
        self.assertEqual(loaded["published"], ["Date", "2026-07-23"])
        self.assertEqual(loaded["created"], ["Date", TODAY])
        self.assertEqual(loaded["tags"], ["NilClass", None])

    def test_control_characters_load_back_unchanged(self):
        title = "a\x7fb\x81c\x85d\u2028e\ufefff"
        self.write("meta.json", json.dumps({**META, "title": title}))
        self.run_script()
        self.assertEqual(load_yaml(self.result())["title"], ["String", title])


if __name__ == "__main__":
    unittest.main()

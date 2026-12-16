"""Tests for scripts/video_info.py, run the way the skill runs it: as a command.

A stub `yt-dlp` on PATH returns canned metadata (or fails), so no network is used.
Run: python3 -m unittest discover tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "my-video-summary", "scripts", "video_info.py")

# How the stub yt-dlp behaves.
STUB_OK = "ok"            # prints the given metadata as JSON
STUB_FAILS = "fails"      # exits 1, like an HTTP 429 or no network
NO_YTDLP = "missing"      # no yt-dlp on PATH at all


def run(source, metadata=None, ytdlp=STUB_OK, extra=(), cwd=None):
    """Run video_info.py on source (plus extra arguments); return (stdout fields as a dict, exit code)."""
    with tempfile.TemporaryDirectory() as bindir:
        if ytdlp != NO_YTDLP:
            stub = os.path.join(bindir, "yt-dlp")
            with open(stub, "w") as fh:
                if ytdlp == STUB_OK:
                    fh.write(f"#!{sys.executable}\nprint({json.dumps(json.dumps(metadata or {}))})\n")
                else:
                    fh.write(f"#!{sys.executable}\nimport sys; sys.stderr.write('HTTP Error 429'); sys.exit(1)\n")
            os.chmod(stub, 0o755)
        out = subprocess.run([sys.executable, os.path.abspath(SCRIPT), source, *extra], capture_output=True,
                             text=True, env={**os.environ, "PATH": bindir}, cwd=cwd)
    fields = dict(line.split("=", 1) for line in out.stdout.splitlines())
    return fields, out.returncode


class LocalFile(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def video(self, name):
        path = os.path.join(self.dir.name, name)
        open(path, "wb").close()
        return path

    def test_uses_its_stem_without_asking_ytdlp(self):
        fields, code = run(self.video("system-design-talk.mp4"), {"id": "WRONG"})
        self.assertEqual(fields, {"video_id": "system-design-talk", "sub_lang": ""})
        self.assertEqual(code, 0)

    def test_stem_is_cleaned(self):
        fields, _ = run(self.video("My Talk (final).mp4"), {"id": "WRONG"})
        self.assertEqual(fields.get("video_id"), "My-Talk--final-")


class VideoId(unittest.TestCase):
    def test_youtube_id_comes_from_metadata(self):
        fields, code = run("https://www.youtube.com/watch?v=dQw4w9WgXcQ", {"id": "dQw4w9WgXcQ"})
        self.assertEqual(fields["video_id"], "dQw4w9WgXcQ")
        self.assertEqual(code, 0)

    def test_youtube_id_parsed_from_url_when_ytdlp_fails(self):
        for url in ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s",
                    "https://youtu.be/dQw4w9WgXcQ?si=abc",
                    "https://www.youtube.com/shorts/dQw4w9WgXcQ",
                    "https://www.youtube.com/embed/dQw4w9WgXcQ",
                    "https://www.youtube.com/live/dQw4w9WgXcQ",
                    "https://m.youtube.com/watch?feature=share&v=dQw4w9WgXcQ"):
            for ytdlp in (STUB_FAILS, NO_YTDLP):
                with self.subTest(url=url, ytdlp=ytdlp):
                    fields, code = run(url, ytdlp=ytdlp)
                    self.assertEqual(fields, {"video_id": "dQw4w9WgXcQ", "sub_lang": ""})
                    self.assertEqual(code, 0)

    def test_url_without_scheme_still_goes_to_ytdlp(self):
        fields, _ = run("youtube.com/watch?v=dQw4w9WgXcQ", {"id": "dQw4w9WgXcQ"})
        self.assertEqual(fields.get("video_id"), "dQw4w9WgXcQ")

    def test_other_host_id_comes_from_metadata(self):
        meta = {"id": "76979871", "language": "en",
                "automatic_captions": {"en-orig": [{}], "ar-orig": [{}]}}
        fields, code = run("https://vimeo.com/76979871", meta)
        self.assertEqual(fields, {"video_id": "76979871", "sub_lang": ""})
        self.assertEqual(code, 0)

    def test_falls_back_to_last_path_segment(self):
        cases = [
            ("other host", "https://example.org/talks/system-design-101/?ref=feed", "system-design-101"),
            ("youtube page without an id", "https://www.youtube.com/@somechannel", "-somechannel"),
        ]
        for name, url, expected in cases:
            with self.subTest(name):
                fields, code = run(url, ytdlp=STUB_FAILS)
                self.assertEqual(fields.get("video_id"), expected)
                self.assertEqual(code, 0)

    def test_never_empty(self):
        for url in ("https://example.org/", "https://www.youtube.com/"):
            with self.subTest(url):
                fields, code = run(url, ytdlp=STUB_FAILS)
                self.assertEqual(fields.get("video_id"), "video")
                self.assertEqual(code, 0)

    def test_id_is_cleaned_and_capped(self):
        cases = [  # (name, source, metadata, stub mode, expected)
            ("metadata id", "https://example.org/v/1", {"id": "abc/def:ghi"}, STUB_OK, "abc-def-ghi"),
            ("long id", "https://example.org/v/1", {"id": "x" * 40}, STUB_OK, "x" * 32),
            ("url segment", "https://example.org/watch/caf%C3%A9 talk", None, STUB_FAILS, "caf--talk"),
            ("leading dash kept", "https://youtu.be/-aB_9cD3eF0", {"id": "-aB_9cD3eF0"}, STUB_OK, "-aB_9cD3eF0"),
        ]
        for name, source, meta, ytdlp, expected in cases:
            with self.subTest(name):
                fields, _ = run(source, meta, ytdlp)
                self.assertEqual(fields.get("video_id"), expected)


class CaptionTrack(unittest.TestCase):
    def test_spoken_language_orig_track_is_picked_among_many(self):
        meta = {"id": "dQw4w9WgXcQ", "language": "en",
                "automatic_captions": {"ar-orig": [{}], "de-orig": [{}], "en-orig": [{}], "en": [{}]}}
        fields, code = run("https://www.youtube.com/watch?v=dQw4w9WgXcQ", meta)
        self.assertEqual(fields, {"video_id": "dQw4w9WgXcQ", "sub_lang": "en-orig"})
        self.assertEqual(code, 0)

    def test_manual_subtitles_leave_watch_default(self):
        meta = {"id": "dQw4w9WgXcQ", "language": "en", "subtitles": {"en": [{}]},
                "automatic_captions": {"ar-orig": [{}], "en-orig": [{}]}}
        fields, _ = run("https://www.youtube.com/watch?v=dQw4w9WgXcQ", meta)
        self.assertEqual(fields.get("sub_lang"), "")


YOUTUBE_META = {"id": "PsM_4WTuI8Y", "title": "Don't Attend: A Backend \"Interview\"",
                "channel": "Cloud X Berry", "uploader": "Cloud X Berry", "upload_date": "20260723",
                "webpage_url": "https://www.youtube.com/watch?v=PsM_4WTuI8Y",
                "description": "In this video, we cover 10 concepts.\n\nSubscribe!"}


def unknown_except(source):
    """The saved metadata when only the source is known."""
    return {"title": None, "channel": None, "upload_date": None, "source": source, "description": None}


class SaveMeta(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.dir = work.name
        self.meta = os.path.join(work.name, "meta.json")

    def saved(self):
        with open(self.meta, encoding="utf-8") as fh:
            return json.load(fh)

    def test_writes_the_front_matter_fields_from_metadata(self):
        fields, code = run("https://youtu.be/PsM_4WTuI8Y?si=abc", YOUTUBE_META, extra=("--save-meta", self.meta))
        self.assertEqual(code, 0)
        self.assertEqual(fields, {"video_id": "PsM_4WTuI8Y", "sub_lang": ""})
        self.assertEqual(self.saved(), {
            "title": "Don't Attend: A Backend \"Interview\"",
            "channel": "Cloud X Berry",
            "upload_date": "20260723",
            "source": "https://www.youtube.com/watch?v=PsM_4WTuI8Y",
            "description": "In this video, we cover 10 concepts.\n\nSubscribe!",
        })

    def test_without_metadata_keeps_the_url_as_given(self):
        for ytdlp in (STUB_FAILS, NO_YTDLP):
            with self.subTest(ytdlp):
                fields, code = run("youtube.com/watch?v=PsM_4WTuI8Y&t=42s", ytdlp=ytdlp,
                                   extra=("--save-meta", self.meta))
                self.assertEqual(code, 0)
                self.assertEqual(fields, {"video_id": "PsM_4WTuI8Y", "sub_lang": ""})
                self.assertEqual(self.saved(), unknown_except("https://youtube.com/watch?v=PsM_4WTuI8Y&t=42s"))

    def test_local_file_saves_its_name_and_no_path(self):
        video = os.path.join(self.dir, "My Talk.mp4")
        open(video, "wb").close()
        _, code = run(video, {"id": "WRONG", "title": "WRONG"}, extra=("--save-meta", self.meta))
        self.assertEqual(code, 0)
        self.assertEqual(self.saved(), unknown_except("My Talk.mp4"))
        with open(self.meta, encoding="utf-8") as fh:
            self.assertNotIn(self.dir, fh.read())

    def test_unwritable_file_never_blocks_the_run(self):
        bad = os.path.join(self.dir, "no-such-dir", "meta.json")
        fields, code = run("https://youtu.be/PsM_4WTuI8Y", YOUTUBE_META, extra=("--save-meta", bad))
        self.assertEqual(code, 0)
        self.assertEqual(fields, {"video_id": "PsM_4WTuI8Y", "sub_lang": ""})

    def test_channel_is_never_the_uploader(self):
        meta = {**YOUTUBE_META, "channel": None, "uploader": "someone"}
        run("https://youtu.be/PsM_4WTuI8Y", meta, extra=("--save-meta", self.meta))
        self.assertIsNone(self.saved()["channel"])


class Usage(unittest.TestCase):
    def test_misuse_prints_usage_and_exits_0(self):
        for args in ([], ["a", "b"]):
            with self.subTest(args=args):
                out = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
                self.assertEqual(out.returncode, 0)
                self.assertEqual(out.stdout, "")
                self.assertIn("usage", out.stderr.lower())

    def test_source_starting_with_a_dash_is_a_source(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "-clip.mp4"), "wb").close()
            fields, code = run("-clip.mp4", cwd=d)
        self.assertEqual(code, 0)
        self.assertEqual(fields, {"video_id": "-clip", "sub_lang": ""})


if __name__ == "__main__":
    unittest.main()

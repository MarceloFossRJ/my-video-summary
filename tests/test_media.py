"""Tests for scripts/media.py `still` and `gif`, run the way the skill runs them: as commands.

Uses real ffmpeg on a small clip generated from ffmpeg's test pattern; skipped when ffmpeg is missing.
Run: python3 -m unittest discover tests
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "my-video-summary", "scripts", "media.py")
CLIP_SECONDS = 4600  # long enough for video times past an hour (75m12s)


@unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
class MediaCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clipdir = tempfile.TemporaryDirectory()
        cls.video = os.path.join(cls.clipdir.name, "clip.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"testsrc=size=160x90:rate=1:duration={CLIP_SECONDS}",
                        "-pix_fmt", "yuv420p", cls.video], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.clipdir.cleanup()

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.assets = os.path.join(work.name, "assets")
        os.mkdir(self.assets)

    def media(self, *args):
        """Run media.py; return (stdout, exit code)."""
        out = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
        return out.stdout.strip(), out.returncode

    def written(self):
        return sorted(os.listdir(self.assets))


class Still(MediaCase):
    def test_name_has_video_id_stem_and_video_time(self):
        stdout, code = self.media("still", self.video, "754", os.path.join(self.assets, "03-caching"),
                                  "--id=dQw4w9WgXcQ")
        self.assertEqual(code, 0)
        self.assertEqual(self.written(), ["dQw4w9WgXcQ_03-caching_12m34s.jpg"])
        self.assertEqual(stdout, os.path.join(self.assets, "dQw4w9WgXcQ_03-caching_12m34s.jpg"))

    def test_video_time_formats(self):
        cases = [("4512", "75m12s"), ("1:15:12", "75m12s"), ("12:34", "12m34s"),
                 ("12:34.6", "12m34s"), ("7.9", "0m07s"), ("0", "0m00s")]
        for time, expected in cases:
            with self.subTest(time):
                stdout, code = self.media("still", self.video, time, os.path.join(self.assets, "01-t"), "--id=x")
                self.assertEqual(code, 0)
                self.assertEqual(os.path.basename(stdout), f"x_01-t_{expected}.jpg")
                self.assertTrue(os.path.isfile(stdout))

    def test_stem_with_extension_gives_the_same_name(self):
        self.media("still", self.video, "754", os.path.join(self.assets, "03-caching.jpg"), "--id=dQw4w9WgXcQ")
        self.assertEqual(self.written(), ["dQw4w9WgXcQ_03-caching_12m34s.jpg"])

    def test_without_id_keeps_the_video_time(self):
        self.media("still", self.video, "754", os.path.join(self.assets, "03-caching"))
        self.assertEqual(self.written(), ["03-caching_12m34s.jpg"])

    def test_id_is_cleaned_and_capped(self):
        cases = [("abc/def:ghi", "abc-def-ghi"), ("y" * 40, "y" * 32), ("-aB_9cD3eF0", "-aB_9cD3eF0")]
        for given, expected in cases:
            with self.subTest(given):
                # --id=VALUE: a YouTube ID may start with "-", which argparse would read as an option
                stdout, _ = self.media("still", self.video, "5", os.path.join(self.assets, "00-intro"), f"--id={given}")
                self.assertEqual(os.path.basename(stdout), f"{expected}_00-intro_0m05s.jpg")
                self.assertTrue(os.path.isfile(stdout))

    def test_bad_time_is_a_clean_error(self):
        for time in ("abc", "1:xx", "-1"):
            with self.subTest(time):
                out = subprocess.run([sys.executable, SCRIPT, "still", self.video, time,
                                      os.path.join(self.assets, "01-t"), "--id=x"], capture_output=True, text=True)
                self.assertEqual(out.returncode, 2)
                self.assertIn("time", out.stderr)
                self.assertNotIn("Traceback", out.stderr)
                self.assertEqual(self.written(), [])

    def test_ffmpeg_failure_is_a_clean_error(self):
        cases = [("time past the end", str(CLIP_SECONDS + 10), os.path.join(self.assets, "01-t")),
                 ("missing folder", "5", os.path.join(self.assets, "no-such-dir", "01-t"))]
        for name, time, stem in cases:
            with self.subTest(name):
                out = subprocess.run([sys.executable, SCRIPT, "still", self.video, time, stem, "--id=x"],
                                     capture_output=True, text=True)
                self.assertEqual(out.returncode, 1)
                self.assertIn("ffmpeg", out.stderr)
                self.assertNotIn("Traceback", out.stderr)


class Gif(MediaCase):
    def test_name_uses_start_time_and_prints_size(self):
        stdout, code = self.media("gif", self.video, "4:10", "2", os.path.join(self.assets, "08-race"), "--id=dQw4w9WgXcQ")
        self.assertEqual(code, 0)
        self.assertEqual(self.written(), ["dQw4w9WgXcQ_08-race_4m10s.gif"])
        path, details = stdout.split(" ", 1)
        self.assertEqual(path, os.path.join(self.assets, "dQw4w9WgXcQ_08-race_4m10s.gif"))
        self.assertRegex(details, r"^\d+ bytes \(\d+px, \d+fps\)$")

    def test_over_budget_exits_3(self):
        _, code = self.media("gif", self.video, "10", "2", os.path.join(self.assets, "09-big"),
                             "--id=x", "--max-bytes", "100")
        self.assertEqual(code, 3)


if __name__ == "__main__":
    unittest.main()

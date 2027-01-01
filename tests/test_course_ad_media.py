"""Course-ad media preparation keeps legacy output and PWA assets bounded."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services.course_ad_media import (
    CourseAdVideoError,
    prepare_course_ad_video_file,
    prepare_pwa_course_ad_video_file,
)


class CourseAdVideoPreparationTests(unittest.TestCase):
    def test_pwa_video_uses_transcoded_mp4_and_atomic_server_filename(self):
        with tempfile.TemporaryDirectory(prefix="course-ad-pwa-video-") as media_root:
            def fake_run(command, *, check, timeout):
                self.assertTrue(command[0].endswith("ffmpeg"))
                self.assertIn("-nostdin", command)
                self.assertIn("libx264", command)
                self.assertEqual(timeout, 120)
                Path(command[-1]).write_bytes(b"encoded-mp4")

            with patch("app.services.course_ad_media.shutil.which", return_value="/usr/bin/ffmpeg"), \
                    patch("app.services.course_ad_media.subprocess.run", side_effect=fake_run):
                filename = prepare_pwa_course_ad_video_file(
                    b"source-video", raw_ext=".webm", media_root=media_root,
                )

            self.assertRegex(filename, r"^course_ad_pwa_[0-9a-f]{32}\.mp4$")
            self.assertEqual((Path(media_root) / filename).read_bytes(), b"encoded-mp4")
            self.assertEqual({path.name for path in Path(media_root).iterdir()}, {filename})

    def test_pwa_transcode_failure_removes_source_and_staging_files(self):
        with tempfile.TemporaryDirectory(prefix="course-ad-pwa-video-fail-") as media_root:
            with patch("app.services.course_ad_media.shutil.which", return_value="/usr/bin/ffmpeg"), \
                    patch("app.services.course_ad_media.subprocess.run",
                          side_effect=subprocess.CalledProcessError(1, ["ffmpeg"])):
                with self.assertRaisesRegex(CourseAdVideoError, "video_transcode_failed"):
                    prepare_pwa_course_ad_video_file(
                        b"invalid-video", raw_ext=".mp4", media_root=media_root,
                    )
            self.assertEqual(list(Path(media_root).iterdir()), [])

    def test_missing_ffmpeg_fails_closed_without_publishing_media(self):
        with tempfile.TemporaryDirectory(prefix="course-ad-no-ffmpeg-") as media_root:
            with patch("app.services.course_ad_media.shutil.which", return_value=None):
                with self.assertRaisesRegex(CourseAdVideoError, "ffmpeg_not_available"):
                    prepare_course_ad_video_file(
                        b"source-video", raw_ext=".mp4", telegram_id=123,
                        media_root=media_root,
                    )
            self.assertEqual(list(Path(media_root).iterdir()), [])


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class WholeVideoTests(unittest.TestCase):
    """The owner, 2026-12-28: the system cuts nothing off a video, neither its sides nor its end."""

    def _prepared(self, size, *sound, seconds=1):
        folder = tempfile.TemporaryDirectory(prefix="course-ad-whole-")
        self.addCleanup(folder.cleanup)
        source, width, height = Path(folder.name) / "source.mp4", *size
        # A red line at the left edge, a blue one at the right, green at the top and white at the bottom.
        edges = (f"color=black:s={width}x{height}:r=10:d={seconds},"
                 "drawbox=0:0:iw:40:green:fill,drawbox=0:ih-40:iw:40:white:fill,"
                 "drawbox=0:0:40:ih:red:fill,drawbox=iw-40:0:40:ih:blue:fill")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", edges, *sound,
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(source)], check=True)
        made = Path(folder.name) / prepare_pwa_course_ad_video_file(
            source.read_bytes(), raw_ext=".mp4", media_root=folder.name)
        facts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                                "stream=width,height,duration", "-of", "csv=p=0", str(made)],
                               check=True, capture_output=True, text=True).stdout.strip().split(",")
        return made, int(facts[0]), int(facts[1]), float(facts[2])

    def _colour(self, made, width, x, y):
        frame = subprocess.run(["ffmpeg", "-v", "error", "-i", str(made), "-frames:v", "1", "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
        at = (y * width + x) * 3
        red, green, blue = frame[at:at + 3]
        return ("white" if min(red, green, blue) > 170 else "red" if red > 150 else "blue" if blue > 150
                else "green" if green > 80 else "black")

    def test_every_shape_keeps_all_four_edges(self):
        for size, expected in (((1080, 1920), (720, 1280)), ((1080, 2400), (720, 1600)), ((1920, 1080), (1280, 720)),
                               ((1000, 1000), (720, 720)), ((640, 360), (640, 360))):
            with self.subTest(size=size):
                made, width, height, _ = self._prepared(size)
                self.assertEqual(expected, (width, height))
                middle, centre = height // 2, width // 2
                self.assertEqual(["red", "blue", "green", "white"], [
                    self._colour(made, width, *spot) for spot in (
                        (6, middle), (width - 7, middle), (centre, 6), (centre, height - 7))])

    def test_a_shorter_sound_does_not_cut_the_end(self):
        *_, seconds = self._prepared((720, 1280), "-f", "lavfi", "-i", "sine=duration=1", "-c:a", "aac", seconds=4)
        self.assertAlmostEqual(4, seconds, delta=0.2)


if __name__ == "__main__":
    unittest.main()

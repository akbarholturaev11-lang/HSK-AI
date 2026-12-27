import json
import unittest
from pathlib import Path

from app.services import story_content as content


class BearsSongContentTests(unittest.TestCase):
    def test_every_narrative_second_is_kept_without_opening_or_credits(self):
        source = json.loads((Path(__file__).parent / "fixtures/bears-song-timeline.json").read_text())
        series = content.load(content.ROOT / "bears-song.json")
        ranges = source["ranges"]
        self.assertEqual((source["story_from"], source["story_to"], source["story_seconds"]), (92, 692, 600))
        self.assertEqual(source["excluded_opening"], [0, 92])
        self.assertEqual(source["excluded_credits"], [692, source["source_seconds"]])
        self.assertEqual((ranges[0][0], ranges[-1][1], len(ranges)), (0, 600, 16))
        for previous, following in zip(ranges, ranges[1:]):
            self.assertEqual(previous[1], following[0])
        self.assertEqual(len(series.parts), len(ranges))
        self.assertAlmostEqual(sum(end-start for start,end in ranges), 600)
        self.assertAlmostEqual(sum(p.seconds for p in series.parts), source["story_seconds"], delta=.32)
        self.assertEqual([p.n for p in series.parts], list(range(1, len(ranges) + 1)))
        for part, (start, end) in zip(series.parts, ranges):
            self.assertAlmostEqual(part.seconds, end-start, delta=.12)
            self.assertEqual(part.height, 576)
            self.assertEqual(content.problems(series, part), [])
        lines = [line for part in series.parts for line in part.lines]
        self.assertEqual(len(lines), 135)
        self.assertIn("唱得真好", lines[0].zh)
        self.assertIn("我们接着唱歌去", lines[-1].zh)
        self.assertFalse(any("片头曲" in line.zh or "片尾曲" in line.zh or "字幕编辑" in line.zh for line in lines))

    def test_verified_media_matches_reviewed_source_and_current_names(self):
        source = json.loads((Path(__file__).parent / "fixtures/bears-song-timeline.json").read_text())
        verification = source["render_verification"]
        series = content.load(content.ROOT / "bears-song.json")
        self.assertEqual(verification["sample_count"], 6 * len(series.parts))
        self.assertGreater(verification["minimum_audio_correlation"], .9)
        self.assertLessEqual(verification["maximum_audio_lag_seconds"], .04)
        self.assertLess(verification["maximum_masked_picture_mae"], 17)
        for part, bounds, row in zip(series.parts, source["ranges"], verification["parts"]):
            self.assertEqual(part.n, row["n"])
            for duration in (row["main_seconds"], row["light_seconds"]):
                self.assertAlmostEqual(duration, bounds[1]-bounds[0], delta=.12)
            for filename, actual in ((f"{part.n}.mp4", part.video),
                                     (f"{part.n}-light.mp4", part.light),
                                     (f"{part.n}.webp", part.poster)):
                asset = row["assets"][filename]
                self.assertEqual(actual, asset["name"])
                self.assertIn(asset["sha256"][:12], actual)
                self.assertEqual(len(asset["sha256"]), 64)
                self.assertGreater(asset["bytes"], 0)

    def test_each_language_has_materials_and_the_same_original_lines(self):
        series = content.load(content.ROOT / "bears-song.json")
        for part in series.parts:
            for language in content.LANGUAGES:
                layer = content.layer(series, part, language, "https://media.hskai.app")
                self.assertEqual([row["zh"] for row in layer["lines"]], [row.zh for row in part.lines])
                self.assertTrue(all(row["tr"] and row["ask"] for row in layer["lines"]))
                self.assertTrue(all(row["p"] and row["g"] and row["m"] for row in layer["words"].values()))
                meanings = [getattr(part.words[word].g, language) for word in part.check]
                self.assertEqual(len(meanings), len(set(meanings)))

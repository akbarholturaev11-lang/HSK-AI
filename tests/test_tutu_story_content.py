"""Tutu episode: preserve every narrative frame, no non-story intro/credits."""
import json
import unittest
from pathlib import Path
from app.services import story_content as content


class TutuStoryTests(unittest.TestCase):
    def test_tutu_s1e01_preserves_full_story_and_excludes_closing_credits(self):
        series = content.load(content.ROOT / "tutu-s1e01.json")
        manifest = json.loads((Path(__file__).parent / "fixtures/tutu-s1e01-timeline.json").read_text())
        ranges = manifest["ranges"]
        self.assertEqual(len(manifest["sha256"]), 64)
        self.assertEqual(series.levels, ["hsk3", "nhsk3"])
        self.assertEqual(len(series.parts), 17)
        self.assertEqual(len(series.parts), len(ranges))
        self.assertTrue(manifest["ending_credits_excluded"])
        self.assertEqual(ranges[0][0], manifest["story_start"])
        self.assertAlmostEqual(ranges[-1][1], manifest["story_end"], places=3)
        self.assertEqual(manifest["story_end"], 700.2)
        self.assertGreater(manifest["seconds"], manifest["story_end"])
        for before, after in zip(ranges, ranges[1:]):
            self.assertEqual(before[1], after[0])
        self.assertAlmostEqual(sum(b - a for a, b in ranges), manifest["story_end"] - manifest["story_start"], places=3)
        for part, (start, end) in zip(series.parts, ranges):
            found = content.problems(series, part)
            if part.video:
                self.assertEqual(found, [], (series.id, part.n))
                self.assertAlmostEqual(part.seconds, end - start, delta=0.15)
                self.assertEqual(part.height, 526, "the whole 656x480 source frame is kept")
            else:
                self.assertEqual([one for one in found if one != content.NO_MEDIA], [], (series.id, part.n))
        self.assertTrue(manifest["opening_theme_excluded"])
        self.assertEqual(manifest["excluded_opening"], [0, manifest["story_start"]])
        self.assertAlmostEqual(manifest["story_end"] - manifest["story_start"], 600.0, places=3)
        self.assertEqual(series.parts[0].lines[0].zh, "这是院子。")
        self.assertEqual(series.parts[-1].lines[-1].zh, "拜拜！")
        self.assertTrue(series.parts[-1].end.gaps())
        self.assertFalse(any("出品人" in line.zh or "配音" in line.zh for p in series.parts for line in p.lines))


    def test_final_media_is_visible_and_matches_the_reviewed_manifest(self):
        series = content.load(content.ROOT / "tutu-s1e01.json")
        manifest = json.loads((Path(__file__).parent / "fixtures/tutu-s1e01-timeline.json").read_text())
        actual = {key for part in series.parts for key in (part.video, part.light, part.poster)}
        expected = {item["key"] for item in manifest["media"]}
        self.assertEqual(len(expected), 51)
        self.assertEqual(actual, expected)
        self.assertEqual([part.n for part in series.shown], list(range(1, 18)))
        self.assertEqual(manifest["source_alignment"]["checks"], 102)
        for item in manifest["media"]:
            self.assertIn(item["sha256"][:12], item["key"])

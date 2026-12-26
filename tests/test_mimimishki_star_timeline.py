"""Independent offline content/coverage contract for the owner-provided film."""
import json
from pathlib import Path
from app.services import story_content as content

def test_mimimishki_star_keeps_entire_story_dialogue_without_credits():
    f = json.loads((Path(__file__).parent / "fixtures/mimimishki-star-timeline.json").read_text())
    series = content.load(content.ROOT / "mimimishki-star.json")
    assert len(f["sha256"]) == 64 and f["source_size"] == [1280, 720]
    ranges = f["ranges"]
    assert len(ranges) == len(series.parts) == len(series.shown) == 9
    assert ranges[0][0] == 0 and ranges[-1][1] == f["story_end"] == 324.04
    assert f["seconds"] > f["story_end"] and f["ending_credits_excluded"]
    assert f["closing_credit_overlay_removed"]["dialogue_preserved"]
    assert all(a[1] == b[0] for a, b in zip(ranges, ranges[1:]))
    assert abs(sum(b - a for a, b in ranges) - f["story_end"]) < 1e-8
    expected = {x["key"]: x for x in f["objects"]}
    assert len(expected) == 27
    for part, (start, end) in zip(series.parts, ranges):
        assert abs(part.seconds - (end-start)) < .12
        assert part.height == 404
        assert content.problems(series, part) == []
        for key in (part.video, part.light, part.poster):
            assert key in expected
            assert expected[key]["sha256"][:12] == key.rsplit("-", 1)[1].split(".")[0]
        assert all(not line.tr.gaps() for line in part.lines)
    assert sum(len(p.lines) for p in series.parts) == 53
    assert len({word for p in series.parts for word in p.words}) == 195
    assert series.parts[-1].lines[-1].zh == "那好吧，晚安，小小白。晚安，小棕。"
    assert series.parts[-1].lines[-1].to <= series.parts[-1].seconds

"""The stroke data comes from the Arphic fonts; its licence has to stay beside it."""
import hashlib
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "android/app/src/main/assets"
LICENCES = ASSETS / "licenses"
# ARPHICPL.TXT of hanzi-writer-data 2.0.1. The licence allows no other wording.
SHA256 = "5590533436c70f10f2f524ee61456238c290175c6662fbe1c700b5f038a6d328"


def test_the_licence_text_is_the_unaltered_original():
    assert hashlib.sha256((LICENCES / "ARPHICPL.TXT").read_bytes()).hexdigest() == SHA256


def test_the_notice_names_the_source_and_what_was_changed():
    notice = (LICENCES / "strokes-NOTICE.txt").read_text(encoding="utf-8")
    for part in ("hanzi-writer-data 2.0.1", "Make Me a Hanzi", "Arphic Technology", "ARPHICPL.TXT", "2026-09-20", "radStrokes"):
        assert part in notice, part


def test_every_stroke_file_is_what_the_notice_says():
    files = sorted((ASSETS / "strokes").glob("*.json"))
    assert files
    for path in files:
        assert path.stem.isdecimal() and set(json.loads(path.read_text(encoding="utf-8"))) == {"strokes", "medians"}, path.name

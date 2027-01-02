import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("lenta", Path(__file__).resolve().parents[1] / "scripts/lenta_media_upload.py")
lenta = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lenta)
KEY = "sample/1-0123456789ab.mp4"
DATA = bytes(range(250)) * 2
SHA = lenta.digest(DATA)
COMMIT = "a" * 40
ENV = {"LENTA_R2_ACCOUNT_ID": "52007440b2ee923deee1ec11be0d1ab8", "AWS_ACCESS_KEY_ID": "fake", "AWS_SECRET_ACCESS_KEY": "fake"}

class Response(io.BytesIO):
    def __init__(self, data, status, headers=None):
        super().__init__(data)
        self.status = status
        self.headers = headers or {}

class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)

    def stage(self, manifest, data=DATA, count=1, expected=None):
        with patch.object(lenta, "index"), patch.object(lenta, "read_blob", side_effect=[manifest, data]):
            return lenta.stage(COMMIT, expected or lenta.digest(manifest), count, self.path)

    def test_valid_stage(self):
        self.assertEqual(self.stage(f"{SHA}  {KEY}\n".encode()), {KEY: SHA})
        self.assertEqual((self.path / KEY).read_bytes(), DATA)

    def test_bad_manifest_hash(self):
        with self.assertRaises(ValueError):
            self.stage(f"{SHA}  {KEY}\n".encode(), expected="0" * 64)

    def test_bad_blob_hash(self):
        with self.assertRaises(ValueError):
            self.stage(f"{SHA}  {KEY}\n".encode(), b"!" * 500)

    def test_unsafe_duplicate_and_count(self):
        for manifest, count in [(f"{SHA}  ../x.mp4\n", 1), (f"{SHA}  {KEY}\n" * 2, 2), (f"{SHA}  {KEY}\n", 2)]:
            with self.subTest(manifest=manifest), self.assertRaises(ValueError):
                self.stage(manifest.encode(), count=count)

    def test_symlink_rejected(self):
        with self.assertRaises(ValueError):
            lenta.read_blob({KEY: ("120000", "blob", COMMIT)}, KEY, 100)

    def test_upload_conditional(self):
        with patch.dict(os.environ, ENV), patch.object(lenta.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            lenta.upload(self.path, {KEY: SHA})
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[cmd.index("--if-none-match") + 1], "*")
        self.assertEqual(cmd[cmd.index("--bucket") + 1], "hsk-ai-lenta-media")
        self.assertNotIn("fake", cmd)

    def test_wrong_account_rejected(self):
        with patch.dict(os.environ, {**ENV, "LENTA_R2_ACCOUNT_ID": "1" * 32}), self.assertRaises(ValueError):
            lenta.upload(self.path, {KEY: SHA})

    def test_existing_collision_verified_and_conflict(self):
        self.stage(f"{SHA}  {KEY}\n".encode())
        for data, okay in [(DATA, True), (b"!" * len(DATA), False)]:
            def simulate(cmd, **kwargs):
                if "put-object" in cmd:
                    return subprocess.CompletedProcess(cmd, 1, "", "PreconditionFailed")
                Path(cmd[-1]).write_bytes(data)
                return subprocess.CompletedProcess(cmd, 0, json.dumps({"ContentType": "video/mp4", "CacheControl": lenta.CACHE}), "")
            with patch.dict(os.environ, ENV), patch.object(lenta.subprocess, "run", side_effect=simulate) as run:
                if okay:
                    lenta.upload(self.path, {KEY: SHA})
                else:
                    with self.assertRaisesRegex(RuntimeError, "not overwritten"):
                        lenta.upload(self.path, {KEY: SHA})
            self.assertEqual(run.call_count, 2)

    def test_public_range_and_full_hash(self):
        self.stage(f"{SHA}  {KEY}\n".encode())
        headers = {"Content-Range": f"bytes 100-199/{len(DATA)}", "Content-Type": "video/mp4", "Cache-Control": lenta.CACHE, "ETag": '"abcdef"'}
        for complete, okay in [(DATA, True), (b"!" * len(DATA), False)]:
            with patch.object(lenta.urllib.request, "build_opener") as opener:
                opener.return_value.open.side_effect = [Response(DATA[100:200], 206, headers), Response(complete, 200)]
                self.assertEqual(lenta.check(self.path, {KEY: SHA}), okay)
                self.assertEqual(opener.return_value.open.call_args_list[0].args[0].get_header("User-agent"), "hsk-story-part/1")

if __name__ == "__main__":
    unittest.main()

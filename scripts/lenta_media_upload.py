#!/usr/bin/env python3
"""Upload reviewed, hash-verified Lenta media blobs. Never execute source-branch code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request

BUCKET = "hsk-ai-lenta-media"
HOST = "https://media.hskai.app"
CACHE = "public, max-age=31536000, immutable"
KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*/[1-9][0-9]*-[0-9a-f]{12}\.(?:mp4|webp)")
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
MAX_FILE = 100 * 1024 * 1024
MAX_BATCH = 2 * 1024 * 1024 * 1024

def git(*args):
    return subprocess.check_output(["git", *args])

def digest(data):
    return hashlib.sha256(data).hexdigest()

def media_type(key):
    return "video/mp4" if key.endswith(".mp4") else "image/webp"

def index(commit):
    if not HEX40.fullmatch(commit):
        raise ValueError("Expected an immutable 40-character commit SHA")
    if git("rev-parse", "--verify", commit + "^{commit}").decode().strip() != commit:
        raise ValueError("Source is not the specified commit")
    files = {}
    for item in git("ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if item:
            info, path = item.split(b"\t", 1)
            mode, kind, obj = info.decode("ascii").split()
            files[path.decode("utf-8")] = mode, kind, obj
    return files

def read_blob(files, path, limit):
    mode, kind, obj = files[path]
    if (mode, kind) != ("100644", "blob") or not HEX40.fullmatch(obj):
        raise ValueError(f"Not a regular Git blob: {path}")
    size = int(git("cat-file", "-s", obj))
    if not 0 < size <= limit:
        raise ValueError(f"Invalid blob size: {path}")
    data = git("cat-file", "blob", obj)
    if len(data) != size:
        raise ValueError(f"Invalid Git blob length: {path}")
    return data

def stage(commit, manifest_hash, count, directory):
    if not HEX64.fullmatch(manifest_hash) or not 1 <= count <= 500:
        raise ValueError("Expected manifest SHA-256 and count 1..500")
    files = index(commit)
    manifest = read_blob(files, "SHA256SUMS", 128 * 1024)
    if digest(manifest) != manifest_hash:
        raise ValueError("Manifest SHA-256 mismatch")
    rows = {}
    for row in manifest.decode("ascii").splitlines():
        expected, separator, key = row.partition("  ")
        if not separator or not HEX64.fullmatch(expected) or not KEY.fullmatch(key) or key in rows:
            raise ValueError("Unsafe or duplicate manifest entry")
        rows[key] = expected
    if len(rows) != count:
        raise ValueError("Manifest count mismatch")
    total = 0
    for key, expected in rows.items():
        data = read_blob(files, key, MAX_FILE)
        total += len(data)
        if total > MAX_BATCH or len(data) < 200 or digest(data) != expected:
            raise ValueError(f"Media SHA-256 or size mismatch: {key}")
        target = directory / key
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
    return rows

def upload(directory, rows):
    account = os.environ.get("LENTA_R2_ACCOUNT_ID", "")
    if account != "52007440b2ee923deee1ec11be0d1ab8":
        raise ValueError("Missing/invalid R2 account ID")
    if not all(os.environ.get(k) for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")):
        raise ValueError("Missing scoped R2 credentials")
    endpoint = f"https://{account}.r2.cloudflarestorage.com"
    prefix = ["aws", "s3api"]
    common = ["--endpoint-url", endpoint, "--bucket", BUCKET, "--no-cli-pager"]
    for key, expected in rows.items():
        result = subprocess.run(prefix + [
            "put-object", *common, "--key", key, "--body", str(directory / key),
            "--content-type", media_type(key), "--cache-control", CACHE,
            "--if-none-match", "*",
        ], capture_output=True, text=True, timeout=180)
        if result.returncode:
            if "PreconditionFailed" not in result.stderr and "(412)" not in result.stderr:
                raise RuntimeError(f"Upload failed: {key} (AWS exit {result.returncode})")
            with tempfile.TemporaryDirectory() as temp:
                dest = Path(temp) / "existing"
                existing = subprocess.run(prefix + [
                    "get-object", *common, "--key", key, str(dest)
                ], capture_output=True, text=True, timeout=180)
                if existing.returncode or not dest.is_file():
                    raise RuntimeError(f"Could not verify existing object: {key}")
                metadata = json.loads(existing.stdout)
                if (dest.stat().st_size != (directory / key).stat().st_size
                        or digest(dest.read_bytes()) != expected
                        or metadata.get("ContentType") != media_type(key)
                        or metadata.get("CacheControl") != CACHE):
                    raise RuntimeError(f"Existing object differs; not overwritten: {key}")
            print(f"Already present and verified: {key}", flush=True)
        else:
            print(f"Uploaded: {key}", flush=True)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected redirect from public media host")

def check(directory, rows):
    opener = urllib.request.build_opener(NoRedirect())
    whole = 0
    for key, expected in rows.items():
        data = (directory / key).read_bytes()
        try:
            url = f"{HOST}/{key}"
            with opener.open(urllib.request.Request(url, headers={"Range": "bytes=100-199", "User-Agent": "hsk-story-part/1", "Accept-Encoding": "identity"}), timeout=45) as response:
                if (response.status != 206 or response.read(101) != data[100:200]
                        or response.headers.get("Content-Range") != f"bytes 100-199/{len(data)}"
                        or response.headers.get("Content-Type") != media_type(key)
                        or response.headers.get("Cache-Control") != CACHE
                        or not re.fullmatch(r'"[^"]+"', response.headers.get("ETag", ""))):
                    raise ValueError("Range or metadata mismatch")
            with opener.open(urllib.request.Request(url, headers={"User-Agent": "hsk-story-part/1", "Accept-Encoding": "identity"}), timeout=180) as response:
                actual = response.read(len(data) + 1)
                if response.status != 200 or len(actual) != len(data) or digest(actual) != expected:
                    raise ValueError("Full SHA-256 readback mismatch")
            whole += 1
            print(f"Verified: {key}", flush=True)
        except (OSError, ValueError) as exc:
            reason = str(exc) if isinstance(exc, ValueError) else f"HTTP {getattr(exc, 'code', 'request failure')}"
            print(f"Verification failed: {key} ({reason})", flush=True)
    print(f"{whole} of {len(rows)} are up and whole", flush=True)
    return whole == len(rows)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("validate", "upload", "check"))
    parser.add_argument("commit")
    parser.add_argument("manifest_sha256")
    parser.add_argument("count", type=int)
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="lenta-media-") as temp:
            directory = Path(temp)
            rows = stage(args.commit, args.manifest_sha256, args.count, directory)
            print(f"{len(rows)} validated media objects", flush=True)
            if args.mode == "upload":
                upload(directory, rows)
            if args.mode == "check":
                return 0 if check(directory, rows) else 1
        return 0
    except (KeyError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Stopped: {type(exc).__name__}: {exc}", flush=True)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

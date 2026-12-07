#!/usr/bin/env python3
"""Phase 1 gate: one bgutil + mweb attempt for a 1080p file.

This script builds its own yt-dlp argv. It must not call
``ytdlp_cli_js_prefix()``. That prefix loads ``wpc-headless``, which would
hide whether bgutil alone can fetch 1080p.

It writes only under the temp gate directory. It does not touch the library
copy of the video and it does not pass ``--download-archive``.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.quality_upgrade import probe_height
from utils.yt_dlp_js import ytdlp_js_runtime_bin_dir

VIDEO_ID = "S9NX1iS0Bm0"
VIDEO_URL = f"https://www.youtube.com/watch?v={VIDEO_ID}"
PROVIDER_PING = "http://127.0.0.1:4416/ping"
DEFAULT_OUT = Path(r"D:\music\Youtube\Playlists\_gate_1080") / VIDEO_ID
LIBRARY_DIR = Path(r"D:\music\Youtube\Playlists\News\Channel-STERNENKO")
FORMAT_1080 = (
    "bestvideo[ext=mp4][vcodec*=avc1][height>=2160]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4][vcodec*=avc1][height>=1440]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4][vcodec*=avc1][height>=1080]+bestaudio[ext=m4a]/"
    "137+140/"
    "bestvideo[height>=1080]+bestaudio"
)
FORBIDDEN_ARGV_MARKERS = ("youtubepot-wpc", "wpc-headless", "--plugin-dirs", "--cookies", "--user-agent")


def _library_snapshot() -> list[tuple[str, int]]:
    if not LIBRARY_DIR.exists():
        return []
    rows = []
    for path in LIBRARY_DIR.glob(f"*{VIDEO_ID}*"):
        if path.is_file():
            rows.append((path.name, path.stat().st_size))
    return sorted(rows)


def _ytdlp_exe() -> str:
    return shutil.which("yt-dlp") or "yt-dlp"


def _env() -> dict[str, str]:
    env = os.environ.copy()
    runtime_dir = ytdlp_js_runtime_bin_dir()
    if runtime_dir:
        env["PATH"] = runtime_dir + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _run(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    joined = " ".join(cmd)
    for marker in FORBIDDEN_ARGV_MARKERS:
        if marker in joined:
            raise SystemExit(f"refusing argv that contains {marker}")
    print("[cmd]", joined, flush=True)
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=_env(),
    )


def _print_stream(result: subprocess.CompletedProcess[str]) -> str:
    combined = f"{result.stdout or ''}\n{result.stderr or ''}"
    text = combined.strip()
    if text:
        print(text)
    return combined


def ping() -> dict:
    try:
        with urllib.request.urlopen(PROVIDER_PING, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        raise SystemExit(f"[FAIL] bgutil ping {PROVIDER_PING}: {exc}") from exc
    print(f"[PASS] bgutil ping {payload}")
    return payload


def assert_safe_out(out_dir: Path) -> Path:
    out_dir = out_dir.resolve()
    library = LIBRARY_DIR.resolve()
    if out_dir == library or library in out_dir.parents or out_dir in library.parents:
        raise SystemExit(f"[FAIL] gate output must not be the library folder: {out_dir}")
    if "_gate_1080" not in out_dir.parts:
        raise SystemExit(f"[FAIL] gate output must live under _gate_1080: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def list_has_1080(listing: str) -> bool:
    for line in listing.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("[") or "audio only" in stripped.lower():
            continue
        parts = stripped.split()
        if len(parts) < 3:
            continue
        for token in parts:
            if "x" not in token:
                continue
            width, _, height = token.partition("x")
            if width.isdigit() and height.isdigit() and int(height) >= 1080:
                return True
    return False


def find_media(out_dir: Path) -> Path | None:
    matches = [
        path
        for path in out_dir.glob(f"*{VIDEO_ID}*.mp4")
        if path.is_file() and ".below_target" not in path.name
    ]
    if not matches:
        return None
    return max(matches, key=lambda path: path.stat().st_size)


def main() -> int:
    parser = argparse.ArgumentParser(description="bgutil mweb 1080 gate, no wpc plugin")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--download", action="store_true", help="download after a 1080 format is listed")
    args = parser.parse_args()
    out_dir = assert_safe_out(args.out_dir)
    before = _library_snapshot()
    print(f"[info] library snapshot {before}")

    ping()
    version = _run([_ytdlp_exe(), "--version"], timeout=30)
    print(f"[info] yt-dlp {version.stdout.strip()}")

    verbose = _run(
        [_ytdlp_exe(), "-v", "--skip-download", "--print", "%(id)s", VIDEO_URL],
        timeout=180,
    )
    verbose_text = _print_stream(verbose)
    provider_line = ""
    for line in verbose_text.splitlines():
        if "PO Token Providers:" in line:
            provider_line = line.strip()
            print(f"[info] {provider_line}")
    if "wpc-headless" in verbose_text or "youtubepot-wpc" in verbose_text:
        raise SystemExit("[FAIL] bgutil candidate loaded wpc")
    if "bgutil" not in verbose_text.lower():
        raise SystemExit("[FAIL] yt-dlp -v did not list bgutil")

    listing = _run(
        [
            _ytdlp_exe(),
            "--skip-download",
            "-f",
            FORMAT_1080,
            "--extractor-args",
            "youtube:player_client=mweb",
            "--list-formats",
            VIDEO_URL,
        ],
        timeout=180,
    )
    listing_text = _print_stream(listing)
    if listing.returncode != 0 or not list_has_1080(listing_text):
        print("[FAIL] candidate 1: no listed video format with height >= 1080")
        _assert_library_unchanged(before)
        return 2

    print("[PASS] a video format with height >= 1080 is listed")
    if not args.download:
        print("[info] list-only stop; re-run with --download to fetch the file")
        _assert_library_unchanged(before)
        return 0

    download = _run(
        [
            _ytdlp_exe(),
            "-o",
            str(out_dir / "%(title)s [%(id)s].%(ext)s"),
            "-f",
            FORMAT_1080,
            "--merge-output-format",
            "mp4",
            "--no-playlist",
            "--windows-filenames",
            "--extractor-args",
            "youtube:player_client=mweb",
            VIDEO_URL,
        ],
        timeout=1200,
    )
    _print_stream(download)
    media = find_media(out_dir)
    if download.returncode != 0 or media is None:
        print("[FAIL] candidate 1 download did not write an mp4")
        _assert_library_unchanged(before)
        return 2
    height = probe_height(media)
    print(f"[info] file={media.name} bytes={media.stat().st_size} height={height}")
    _assert_library_unchanged(before)
    if height is None or height < 1080:
        print(f"[FAIL] probed height {height} is below 1080")
        return 2
    print(f"[PASS] candidate 1 height={height} provider={provider_line}")
    return 0


def _assert_library_unchanged(before: list[tuple[str, int]]) -> None:
    after = _library_snapshot()
    if after != before:
        raise SystemExit(f"[FAIL] library folder changed: before={before} after={after}")
    print("[PASS] library snapshot unchanged")


if __name__ == "__main__":
    sys.exit(main())

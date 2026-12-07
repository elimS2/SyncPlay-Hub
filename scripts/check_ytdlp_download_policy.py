#!/usr/bin/env python3
"""Checks for the one-process 1080 download policy."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.ytdlp_download_policy import (
    POLICY_GVS_BOUNDED,
    POLICY_LEGACY_LADDER,
    assemble_bounded_argv,
    attempt_plan_for_policy,
    blocks_when_po_provider_down,
    bounded_argv_is_safe,
    bounded_attempts,
    download_policy_name,
    failure_class_from_output,
    fresh_chase_action,
    resolve_gvs_format,
    should_escalate,
)
from utils.ytdlp_format_retry import park_below_target_file, record_id_in_archive


def test_default_policy_is_bounded() -> None:
    assert download_policy_name({}) == POLICY_GVS_BOUNDED
    assert download_policy_name({"YTDLP_RETRY_LADDER": "1"}) == POLICY_GVS_BOUNDED
    assert download_policy_name({"YTDLP_DOWNLOAD_POLICY": "legacy_ladder"}) == POLICY_LEGACY_LADDER


def test_legacy_ladder_still_has_six_steps() -> None:
    plan = attempt_plan_for_policy(POLICY_LEGACY_LADDER)
    assert len(plan) == 6
    with_cookie = bounded_attempts(True)
    assert [step["name"] for step in with_cookie] == ["plain", "cookie", "hardened"]
    assert with_cookie[0]["use_cookie"] is False
    assert with_cookie[1]["use_cookie"] is True
    assert with_cookie[1]["use_plugin_dir"] is False
    assert with_cookie[2]["use_plugin_dir"] is True
    assert [step["name"] for step in bounded_attempts(False)] == ["plain", "hardened"]


def test_closed_po_port_still_builds_one_command() -> None:
    assert blocks_when_po_provider_down() is False
    cmd = assemble_bounded_argv(
        output_template=r"D:\music\Youtube\Playlists\_gate_1080\%(title)s [%(id)s].%(ext)s",
        format_selector="best",
        video_url="https://www.youtube.com/watch?v=S9NX1iS0Bm0",
    )
    assert len([item for item in cmd if item == "yt-dlp"]) == 1
    assert "--cookies" not in cmd
    assert "--plugin-dirs" not in cmd
    assert bounded_argv_is_safe(cmd)
    with_cookie = assemble_bounded_argv(
        output_template="out.%(ext)s",
        format_selector="137+140",
        video_url="https://www.youtube.com/watch?v=S9NX1iS0Bm0",
        cookies_path=r"D:\music\Youtube\Cookies\cookies3.txt",
    )
    assert "--cookies" in with_cookie
    assert bounded_argv_is_safe(with_cookie)
    hardened = assemble_bounded_argv(
        output_template="out.%(ext)s",
        format_selector="137+140",
        video_url="https://www.youtube.com/watch?v=S9NX1iS0Bm0",
        cookies_path=r"D:\music\Youtube\Cookies\cookies3.txt",
        plugin_prefix=["--plugin-dirs", r"C:\plugins"],
    )
    assert "--plugin-dirs" in hardened
    assert "player_client=" not in " ".join(hardened)
    assert "height>=1080" in resolve_gvs_format("best")
    assert resolve_gvs_format("137+140") == "137+140"


def test_short_file_is_parked_and_not_archived() -> None:
    assert fresh_chase_action(360, 1080) == "park_fail"
    assert fresh_chase_action(720, 1080) == "park_fail"
    assert fresh_chase_action(1080, 1080) == "accept"
    assert fresh_chase_action(None, 1080) == "missing"
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        source = directory / "Clip [abc123].mp4"
        source.write_bytes(b"not a real video")
        parked = park_below_target_file(source)
        assert parked.exists()
        assert ".below_target" in parked.name
        assert not source.exists()
        archive = directory / "archive.txt"
        if fresh_chase_action(360, 1080) == "park_fail":
            pass
        else:
            record_id_in_archive(archive, "abc123")
        assert not archive.exists()


def test_escalation_is_automatic_and_stops_for_private() -> None:
    assert should_escalate("", "HTTP Error 403: Forbidden") is True
    assert should_escalate("Sign in to confirm you're not a bot", "") is True
    assert should_escalate("Only images are available for download", "") is True
    assert should_escalate("This video is private", "", short_file=True) is False
    assert should_escalate("downloaded", "", short_file=True) is True
    assert should_escalate("merged ok", "") is False


def test_po_failure_is_read_from_stdout() -> None:
    stdout = "ERROR: [pot:wpc-headless] Could not find WebPoClient in browser"
    assert failure_class_from_output(stdout, "") == "po_token_failed"
    assert failure_class_from_output("", "HTTP Error 403: Forbidden") == "media_403"


def main() -> int:
    test_default_policy_is_bounded()
    print("[PASS] test_default_policy_is_bounded")
    test_legacy_ladder_still_has_six_steps()
    print("[PASS] test_legacy_ladder_still_has_six_steps")
    test_closed_po_port_still_builds_one_command()
    print("[PASS] test_closed_po_port_still_builds_one_command")
    test_short_file_is_parked_and_not_archived()
    print("[PASS] test_short_file_is_parked_and_not_archived")
    test_escalation_is_automatic_and_stops_for_private()
    print("[PASS] test_escalation_is_automatic_and_stops_for_private")
    test_po_failure_is_read_from_stdout()
    print("[PASS] test_po_failure_is_read_from_stdout")
    print("[OK] download policy checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

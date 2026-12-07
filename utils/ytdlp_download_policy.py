"""One-process 1080p download policy for library ingest.

The 2026-12-07 gate showed that yt-dlp 2026.12.6 can save format 137
(AVC 1920x1080) when no player client is forced. Forcing ``mweb`` still
returned only storyboards and 360p. bgutil was running, but the successful
command did not mint a PO token and did not pass ``--plugin-dirs``.

``gvs_bounded`` is that one command. ``legacy_ladder`` keeps the six-client
ladder for rollback. ``YTDLP_RETRY_LADDER`` does not turn the itag loop back
on while ``gvs_bounded`` is selected.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from utils.quality_compare import effective_success_target_height, is_below_max_by_height
from utils.ytdlp_format_retry import default_403_attempt_plan

GVS_1080_FORMAT = (
    "bestvideo[ext=mp4][vcodec*=avc1][height>=2160]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4][vcodec*=avc1][height>=1440]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4][vcodec*=avc1][height>=1080]+bestaudio[ext=m4a]/"
    "137+140/"
    "bestvideo[height>=1080]+bestaudio"
)

POLICY_GVS_BOUNDED = "gvs_bounded"
POLICY_LEGACY_LADDER = "legacy_ladder"


def download_policy_name(config: Optional[dict] = None) -> str:
    """Default is the proven one-process route. Only an explicit legacy name rolls back."""
    raw = str((config or {}).get("YTDLP_DOWNLOAD_POLICY", POLICY_GVS_BOUNDED) or "").strip().lower()
    if raw in (POLICY_LEGACY_LADDER, "legacy"):
        return POLICY_LEGACY_LADDER
    return POLICY_GVS_BOUNDED


def uses_gvs_bounded(policy_name: str) -> bool:
    return policy_name == POLICY_GVS_BOUNDED


def blocks_when_po_provider_down() -> bool:
    """The winning route does not require the bgutil process.

    A closed port 4416 must not skip the one yt-dlp command. The earlier plan
    text that failed closed on a missing provider described the pre-gate guess.
    """
    return False


def resolve_gvs_format(format_selector: Optional[str]) -> str:
    text = (format_selector or "").strip()
    if not text or text == "best":
        return GVS_1080_FORMAT
    return text


def bounded_attempt() -> Dict[str, Any]:
    return {
        "name": "gvs-bounded",
        "player_client": None,
        "rotate_cookie": False,
        "rotate_proxy": False,
        "extra_flags": [],
        "skip_cookies": True,
    }


def attempt_plan_for_policy(policy_name: str) -> List[Dict[str, Any]]:
    if policy_name == POLICY_LEGACY_LADDER:
        return default_403_attempt_plan()
    return [bounded_attempt()]


def fresh_chase_action(probed_height: Any, target_height: Any) -> str:
    """``accept``, ``park_fail``, or ``missing`` for a file this chase just wrote.

    A short file is never accepted, including when no attempts remain.
    ``archive_skip`` is a different path and is not decided here.
    """
    if probed_height is None:
        return "missing"
    target = effective_success_target_height(target_height)
    if target is None:
        return "missing"
    if is_below_max_by_height(probed_height, target):
        return "park_fail"
    return "accept"


def failure_class_from_output(stdout: str = "", stderr: str = "") -> Optional[str]:
    """Classify provider failure from both streams. Job logs often keep yt-dlp on stdout."""
    text = f"{stdout or ''}\n{stderr or ''}"
    if "Could not find WebPoClient" in text or "Timed out waiting for WebPoClient" in text:
        return "po_token_failed"
    lowered = text.lower()
    if "http error 403" in lowered or "forbidden" in lowered:
        return "media_403"
    return None


def assemble_bounded_argv(
    *,
    output_template: str,
    format_selector: Optional[str],
    video_url: str,
) -> List[str]:
    """Argv for the one library download. No client force, cookie, user-agent, or plugin dir."""
    return [
        "yt-dlp",
        "-o",
        output_template,
        "-f",
        resolve_gvs_format(format_selector),
        "--merge-output-format",
        "mp4",
        "--no-playlist",
        "--write-info-json",
        "--write-thumbnail",
        "--embed-thumbnail",
        "--add-metadata",
        "--windows-filenames",
        "--extractor-retries",
        "3",
        "--fragment-retries",
        "10",
        video_url,
    ]


def bounded_argv_is_safe(cmd: List[str]) -> bool:
    joined = " ".join(cmd)
    banned = (
        "--user-agent",
        "--cookies",
        "po_token=",
        "player_client=mweb",
        "--plugin-dirs",
        "youtubepot-wpc",
        "wpc-headless",
    )
    return not any(token in joined for token in banned)

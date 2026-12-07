"""Automatic 1080p download policy for library ingest.

The first command is the one that saved format 137 on 2026-12-07: yt-dlp
2026.12.6, no forced player client, no account cookie. YouTube can accept
that for a while and then ask for a cookie, and later for a PO token.
Those harder steps run by themselves. There is no operator mode switch.

At most three yt-dlp processes per video:

1. plain — no cookie, no plugin dir
2. cookie — one healthy cookie, still no plugin dir
3. hardened — same cookie, plus the local plugin dir so a PO provider can mint

``mweb`` is never forced. A file under 1080 is not success. The six-client
itag ladder remains only as ``legacy_ladder``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from utils.quality_compare import effective_success_target_height, is_below_max_by_height
from utils.ytdlp_format_retry import (
    default_403_attempt_plan,
    is_permanent_download_error,
    output_has_403,
    output_has_bot_check,
)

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


def _bounded_step(name: str, *, use_cookie: bool, use_plugin_dir: bool) -> Dict[str, Any]:
    return {
        "name": name,
        "player_client": None,
        "rotate_cookie": False,
        "rotate_proxy": False,
        "extra_flags": [],
        "skip_cookies": not use_cookie,
        "use_cookie": use_cookie,
        "use_plugin_dir": use_plugin_dir,
    }


def bounded_attempts(cookie_available: bool) -> List[Dict[str, Any]]:
    """Plain first. Cookie and PO plugin follow only when that step is needed."""
    plain = _bounded_step("plain", use_cookie=False, use_plugin_dir=False)
    hardened = _bounded_step(
        "hardened",
        use_cookie=cookie_available,
        use_plugin_dir=True,
    )
    if not cookie_available:
        return [plain, hardened]
    cookie = _bounded_step("cookie", use_cookie=True, use_plugin_dir=False)
    return [plain, cookie, hardened]


def attempt_plan_for_policy(
    policy_name: str,
    *,
    cookie_available: bool = True,
) -> List[Dict[str, Any]]:
    if policy_name == POLICY_LEGACY_LADDER:
        return default_403_attempt_plan()
    return bounded_attempts(cookie_available)


def should_escalate(stdout: str = "", stderr: str = "", *, short_file: bool = False) -> bool:
    """True when the next automatic step is worth running. A private video is not."""
    if is_permanent_download_error(stdout, stderr):
        return False
    if short_file:
        return True
    if failure_class_from_output(stdout, stderr) in ("po_token_failed", "media_403"):
        return True
    if output_has_403(stdout, stderr) or output_has_bot_check(stdout, stderr):
        return True
    text = f"{stdout or ''}\n{stderr or ''}".lower()
    markers = (
        "sabr",
        "only images are available",
        "sign in",
        "login required",
        "confirm you're not a bot",
        "confirm you’re not a bot",
        "requested format is not available",
        "missing a url",
    )
    return any(marker in text for marker in markers)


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
    cookies_path: Optional[str] = None,
    plugin_prefix: Optional[List[str]] = None,
) -> List[str]:
    """Argv for one automatic step. No forced client, user-agent, or static PO token."""
    cmd = ["yt-dlp"]
    if plugin_prefix:
        cmd.extend(plugin_prefix)
    cmd.extend(
        [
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
        ]
    )
    if cookies_path:
        cmd.extend(["--cookies", cookies_path])
    cmd.append(video_url)
    return cmd


def bounded_argv_is_safe(cmd: List[str]) -> bool:
    """Identity rules that stay true on every automatic step, including cookie and plugin."""
    joined = " ".join(cmd)
    banned = (
        "--user-agent",
        "po_token=",
        "player_client=mweb",
        "player_client=",
    )
    return not any(token in joined for token in banned)

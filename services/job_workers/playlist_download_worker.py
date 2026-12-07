#!/usr/bin/env python3
"""
Playlist Download Worker

Worker for downloading individual YouTube playlists through Job Queue system.
Integrates with existing download_content.py.
"""

import sys
import subprocess
import sqlite3
from pathlib import Path
from typing import List
from datetime import datetime
import os
import shutil

# Add root folder to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from services.job_types import JobWorker, Job, JobType
from utils.cookies_manager import get_random_cookie_file, get_cookie_file, record_cookie_outcome
from utils.process_runner import run_logged_command
from utils.yt_dlp_js import extend_ytdlp_cli_cmd, ytdlp_cli_js_prefix, ytdlp_js_runtime_bin_dir

SINGLE_VIDEO_ATTEMPT_TIMEOUT_SECONDS = 1200


class PlaylistDownloadWorker(JobWorker):
    """Worker for downloading individual YouTube playlists."""
    
    def __init__(self):
        super().__init__("playlist_download_worker")
        self.supported_types = [
            JobType.PLAYLIST_DOWNLOAD,
            JobType.PLAYLIST_SYNC,
            JobType.SINGLE_VIDEO_DOWNLOAD
        ]
        self._yt_dlp_version_checked = False
    
    def get_supported_job_types(self) -> List[JobType]:
        """Returns supported job types."""
        return self.supported_types
    
    def execute_job(self, job: Job) -> bool:
        """
        Executes playlist or single video download.
        
        Expected parameters in job.job_data:
        - playlist_url: Playlist or video URL to download
        - target_folder: Target folder name for saving (optional)
        - download_archive: Whether to use archive (default: True)
        - max_downloads: Maximum number of downloads (optional)
        - playlist_start: Video number to start from (optional)
        - playlist_end: Video number to stop at (optional)
        - format_selector: Format for download (optional, default: best)
        - extract_audio: Extract audio only (default: False)
        
        Returns:
            True if download successful, False if not
        """
        try:
            # Extract parameters from job data
            playlist_url = job.job_data.get('playlist_url')
            target_folder = job.job_data.get('target_folder')
            download_archive = job.job_data.get('download_archive', True)
            max_downloads = job.job_data.get('max_downloads')
            playlist_start = job.job_data.get('playlist_start')
            playlist_end = job.job_data.get('playlist_end')
            format_selector = job.job_data.get('format_selector', 'best')
            extract_audio = job.job_data.get('extract_audio', False)
            
            if not playlist_url:
                raise ValueError("playlist_url is required")
            
            print(f"Starting playlist download: {playlist_url}")
            print(f"Target folder: {target_folder}")
            print(f"Download archive: {download_archive}, Max downloads: {max_downloads}")
            print(f"Playlist range: {playlist_start}-{playlist_end}")
            print(f"Format: {format_selector}, Extract audio: {extract_audio}")
            
            # Determine working directory (project root)
            project_root = Path(__file__).parent.parent.parent
            
            # Load configuration from .env
            config = self._load_config(project_root)
            
            # Determine paths
            if 'ROOT_DIR' in config:
                root_dir = Path(config['ROOT_DIR'])
                # If ROOT_DIR already contains path to Playlists, use it directly
                if root_dir.name == 'Playlists':
                    playlists_dir = root_dir
                else:
                    playlists_dir = root_dir / 'Playlists'
            else:
                root_dir = project_root  # fallback
            playlists_dir = root_dir / 'Playlists'
            
            # Create target folder if specified
            if target_folder:
                target_path = playlists_dir / target_folder
                target_path.mkdir(parents=True, exist_ok=True)
                print(f"Target directory: {target_path}")
            
            print(f"Using playlists directory: {playlists_dir}")
            
            # Determine download type
            if job.job_type == JobType.SINGLE_VIDEO_DOWNLOAD:
                success = self._download_single_video(
                    playlist_url, config, project_root, target_folder,
                    download_archive, format_selector, extract_audio, job.job_data,
                    job=job,
                )
            else:
                success = self._download_playlist(
                    playlist_url, config, project_root, target_folder,
                    download_archive, max_downloads, playlist_start, 
                    playlist_end, format_selector, extract_audio,
                    job=job,
                )
            
            return success
            
        except RuntimeError:
            raise
        except Exception as e:
            print(f"Exception during playlist download: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _download_playlist(self, playlist_url: str, config: dict, project_root: Path,
                          target_folder: str, download_archive: bool, max_downloads: int,
                          playlist_start: int, playlist_end: int, format_selector: str,
                          extract_audio: bool, job: Job | None = None) -> bool:
        """Downloads playlist."""
        try:
            # Check yt-dlp version once per worker lifecycle
            self._check_yt_dlp_version(config)
            # Use download_playlist.py for playlists
            script_path = project_root / 'download_playlist.py'
            if not script_path.exists():
                # Fallback to download_content.py
                script_path = project_root / 'download_content.py'
            
            cmd = [
                sys.executable,
                str(script_path),
                playlist_url
            ]
            
            # Add root directory
            if config.get('ROOT_DIR'):
                cmd.extend(['--root', config['ROOT_DIR']])
            
            # Add proxy support
            if config.get('PROXY_URL'):
                cmd.extend(['--proxy', config['PROXY_URL']])
                print(f"Using proxy for playlist: {config['PROXY_URL']}")
            
            # Add target folder
            if target_folder:
                cmd.extend(['--folder', target_folder])
            
            # Add optional parameters
            if not download_archive:
                cmd.append('--no-archive')
            
            if max_downloads:
                cmd.extend(['--max-downloads', str(max_downloads)])
            
            if playlist_start:
                cmd.extend(['--playlist-start', str(playlist_start)])
            
            if playlist_end:
                cmd.extend(['--playlist-end', str(playlist_end)])
            
            if extract_audio:
                cmd.append('--extract-audio')
            
            if format_selector != 'best':
                cmd.extend(['--format', format_selector])
            
            print(f"Executing command: {' '.join(cmd)}")
            
            # Run download with output capture
            result = run_logged_command(
                cmd,
                timeout=int(job.effective_timeout_seconds()) if job else 7200,
                cwd=str(project_root),
                job_id=job.id if job else None,
                cancel_check=(
                    (lambda: job.is_cancellation_requested() or job.should_timeout())
                    if job else None
                ),
            )
            
            # Output result for logging
            if result.stdout:
                print("=== STDOUT ===")
                print(result.stdout)
            
            if result.stderr:
                print("=== STDERR ===")
                print(result.stderr)
            
            print(f"Process exit code: {result.returncode}")
            
            # Check result
            if result.returncode == 0:
                print("Playlist download completed successfully")
                
                # Update database with scan
                self._update_database_scan(config.get('DB_PATH'))
                self._sync_published_dates_after_scan()
                
                # Persist sidecar metadata before cleanup deletes *.info.json
                if target_folder and config.get('ROOT_DIR'):
                    root_dir = Path(config['ROOT_DIR'])
                    playlists_dir = root_dir / 'Playlists' if root_dir.name != 'Playlists' else root_dir
                    target_path = playlists_dir / target_folder
                    self._persist_download_metadata(target_path)
                    self._sync_published_dates_after_scan()
                    self._cleanup_folder_temp_files(target_path)
                
                return True
            else:
                print(f"Playlist download failed with exit code {result.returncode}")
                if result.stderr:
                    print(f"Error output: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print("Playlist download timed out (2 hours)")
            return False
        except Exception as e:
            print(f"Exception during playlist download: {e}")
            return False
    
    def _download_single_video(self, video_url: str, config: dict, project_root: Path,
                              target_folder: str, download_archive: bool, 
                              format_selector: str, extract_audio: bool, job_data: dict,
                              job: Job | None = None) -> bool:
        """Downloads single video."""
        try:
            # Check yt-dlp version once per worker lifecycle
            self._check_yt_dlp_version(config)
            import time
            import random
            
            # Determine save path
            if config.get('ROOT_DIR'):
                root_dir = Path(config['ROOT_DIR'])
                # If ROOT_DIR already contains path to Playlists, use it directly
                if root_dir.name == 'Playlists':
                    playlists_dir = root_dir
                else:
                    playlists_dir = root_dir / 'Playlists'
            else:
                playlists_dir = project_root / 'Playlists'
            
            if target_folder:
                library_dir = playlists_dir / target_folder
            else:
                library_dir = playlists_dir / 'SingleVideos'

            safe_quality_upgrade = bool(job_data.get('safe_quality_upgrade'))
            if safe_quality_upgrade:
                from utils.quality_upgrade import staging_dir_for_video
                video_id = self._resolve_job_video_id(job_data)
                if not video_id:
                    raise ValueError("safe_quality_upgrade requires video_id")
                output_dir = staging_dir_for_video(playlists_dir, video_id)
                raw_job_data = job_data._data if hasattr(job_data, "_data") else job_data
                job_data = dict(raw_job_data)
                job_data['force_overwrites'] = False
                job_data['cleanup_old_variants'] = False
                print(f"[QualityUpgrade] Staging download for {video_id} at {output_dir}")
            else:
                output_dir = library_dir

            output_dir.mkdir(parents=True, exist_ok=True)
            retry_video_id = self._resolve_job_video_id(job_data)
            try:
                job_target_height = int(job_data.get('target_height', 1080))
            except (TypeError, ValueError):
                job_target_height = 1080
            
            # Output configuration
            output_template = str(output_dir / '%(title)s [%(id)s].%(ext)s')

            # Feature flags / configuration
            retry_ladder_enabled = str(config.get('YTDLP_RETRY_LADDER', '1')).strip() not in ('0', 'false', 'False')
            max_attempts = int(config.get('YTDLP_MAX_ATTEMPTS', '6'))
            backoff_min_ms = int(config.get('YTDLP_BACKOFF_MIN_MS', '1000'))
            backoff_max_ms = int(config.get('YTDLP_BACKOFF_MAX_MS', '5000'))
            align_ua_with_client = str(config.get('YTDLP_ALIGN_UA_WITH_CLIENT', '0')).strip() in ('1', 'true', 'True')

            # Helper to construct UA per client if alignment is enabled
            def user_agent_for_client(client: str | None) -> str:
                if not align_ua_with_client:
                    return 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
                if client == 'mweb':
                    return 'Mozilla/5.0 (Linux; Android 12; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Mobile Safari/537.36'
                if client == 'tv_embedded':
                    return 'Mozilla/5.0 (ChromiumStylePlatform) Cobalt/Version'
                # web/default
                return 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'

            # gvs_bounded is one yt-dlp process and no forced client.
            # legacy_ladder keeps the six-client cascade for rollback.
            # YTDLP_RETRY_LADDER does not reopen the itag loop on gvs_bounded.
            from utils.ytdlp_download_policy import (
                assemble_bounded_argv,
                attempt_plan_for_policy,
                download_policy_name,
                failure_class_from_output,
                fresh_chase_action,
                resolve_gvs_format,
                should_escalate,
                uses_gvs_bounded,
            )
            from utils.ytdlp_format_retry import default_403_attempt_plan

            policy_name = download_policy_name(config)
            use_bounded = uses_gvs_bounded(policy_name) and not extract_audio and not safe_quality_upgrade
            if use_bounded:
                format_selector = resolve_gvs_format(format_selector)
                print(f"[QualityRetry] policy=gvs_bounded format={format_selector}")
            else:
                attempt_plan = default_403_attempt_plan()
                if not retry_ladder_enabled:
                    attempt_plan = attempt_plan[:1]
                    max_attempts = 1

            # Build command per attempt
            def build_cmd(player_client: str | None, cookies_path: str | None, extra_flags: list[str], proxy_url: str | None, current_format_selector: str) -> list[str]:
                cmd = ['yt-dlp']
                extend_ytdlp_cli_cmd(cmd)
                cmd.extend(['-o', output_template])

                # Format selection
                if extract_audio:
                    cmd.extend(['-f', 'bestaudio', '--extract-audio', '--audio-format', 'mp3'])
                else:
                    cmd.extend(['-f', current_format_selector])
                    # Prefer MP4 container merge when possible (no re-encode)
                    if job_data.get('prefer_mp4', True):
                        cmd.extend(['--merge-output-format', 'mp4'])

                # Do not pass --download-archive during the 1080 chase.
                # A below-target hit used to record the ID, then the next
                # attempt archive-skipped and finish_success deleted the parked file.
                # The ID is appended in finish_success after a keepable file exists.

                # Common options
                cmd.extend([
                    '--write-info-json',
                    '--write-thumbnail', 
                    '--embed-thumbnail',
                    '--add-metadata',
                    '--windows-filenames',
                    '--user-agent', user_agent_for_client(player_client),
                    '--extractor-retries', '3',
                    '--fragment-retries', '10'
                ])
                # Extractor args for client switching / optional PO token (mweb high-quality HTTPS)
                extractor_args: list[str] = []
                if player_client:
                    extractor_args.append(f'player_client={player_client}')
                po_token = str(config.get('YOUTUBE_PO_TOKEN', '') or '').strip()
                if po_token:
                    extractor_args.append(f'po_token={po_token}')
                if extractor_args:
                    cmd.extend(['--extractor-args', 'youtube:' + ':'.join(extractor_args)])

                # Proxy support (attempt-specific)
                if proxy_url:
                    cmd.extend(['--proxy', proxy_url])

                # Cookies (android/ios/android_vr clients ignore cookies in yt-dlp)
                cookie_incompatible_clients = {'android', 'android_vr', 'ios'}
                if cookies_path and player_client not in cookie_incompatible_clients:
                    cmd.extend(['--cookies', cookies_path])

                # Extra flags for certain attempts
                if extra_flags:
                    cmd.extend(extra_flags)

                # Additional parameters
                if job_data.get('force_overwrites'):
                    cmd.append('--force-overwrites')

                # URL
                cmd.append(video_url)
                return cmd

            # Plain attempt uses no cookie. A later attempt in the same job may.
            if use_bounded:
                base_cookie = get_cookie_file(prefer_healthy=True)
                attempt_plan = attempt_plan_for_policy(
                    policy_name, cookie_available=bool(base_cookie)
                )
                max_attempts = len(attempt_plan)
                if base_cookie:
                    print(
                        "[QualityRetry] gvs_bounded: plain first, cookie ready "
                        f"({Path(base_cookie).name}) if YouTube asks"
                    )
                else:
                    print("[QualityRetry] gvs_bounded: plain first, no cookie file on disk")
            else:
                base_cookie = get_cookie_file(prefer_healthy=True)
                if base_cookie:
                    print(f"Using cookies file: {Path(base_cookie).name}")
                else:
                    print("No cookies available - download may fail for age-restricted content")

            # Proxy configuration: support PROXY_URLS (comma-separated) and fallback PROXY_URL
            proxy_urls_raw = str(config.get('PROXY_URLS', '')).strip()
            proxy_list = [p.strip() for p in proxy_urls_raw.split(',') if p.strip()] if proxy_urls_raw else []
            if not proxy_list and config.get('PROXY_URL'):
                proxy_list = [config.get('PROXY_URL')]
            proxy_index = 0

            # Environment
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'
            
            # Ensure the selected JS runtime (Deno preferred) is on PATH for yt-dlp EJS.
            js_runtime_dir = ytdlp_js_runtime_bin_dir()
            if js_runtime_dir:
                env['PATH'] = js_runtime_dir + os.pathsep + env.get('PATH', '')

            from utils.quality_compare import effective_success_target_height
            from utils.quality_upgrade import find_downloaded_video, probe_height
            from utils.ytdlp_format_retry import (
                delete_parked_if_keepable_exists,
                extract_selected_format,
                find_keepable_or_parked_video,
                format_quality_retry_summary,
                format_unavailable_fallback_selectors,
                format_ytdlp_attempt_line,
                height_locked_format_selectors,
                is_permanent_download_error,
                is_retryable_download_error,
                output_has_403,
                output_has_archive_skip,
                output_has_format_gate,
                park_below_target_file,
                record_id_in_archive,
                remove_id_from_archive,
                resolve_archive_skip_action,
                should_keep_trying_for_target_height,
                unpark_best_below_target,
            )

            # Attempt loop
            attempt_index = 0
            seen_sabr_or_403 = False
            cookies_for_attempt = None
            clients_tried: list[str] = []
            last_probed_height = None

            def emit_quality_summary(outcome: str, height=None) -> None:
                print(
                    format_quality_retry_summary(
                        video_id=retry_video_id,
                        target_height=job_target_height,
                        seen_403=seen_sabr_or_403,
                        clients=clients_tried,
                        final_height=height if height is not None else last_probed_height,
                        outcome=outcome,
                    )
                )
            for plan in attempt_plan:
                attempt_index += 1

                # Decide cookie for this attempt
                cookies_for_attempt = None if plan.get('skip_cookies') else base_cookie
                if plan['rotate_cookie'] and not plan.get('skip_cookies'):
                    # Prefer a different healthy cookie when rotating
                    rotated = get_cookie_file(prefer_healthy=True)
                    # Avoid picking the same cookie if possible
                    if rotated == base_cookie:
                        try_alt = get_cookie_file(prefer_healthy=True)
                        if try_alt:
                            rotated = try_alt
                    if rotated and rotated != base_cookie:
                        cookies_for_attempt = rotated

                # Decide proxy for this attempt
                proxy_for_attempt = None
                if proxy_list:
                    proxy_for_attempt = proxy_list[proxy_index % len(proxy_list)]
                # Rotate proxy if the plan indicates so
                if plan.get('rotate_proxy'):
                    proxy_index += 1
                    if proxy_list:
                        proxy_for_attempt = proxy_list[proxy_index % len(proxy_list)]

                def run_ytdlp(current_format_selector: str, extra_flags: list[str] | None = None):
                    nonlocal seen_sabr_or_403
                    flags = list(plan['extra_flags'] or [])
                    if extra_flags:
                        flags.extend(extra_flags)
                    if use_bounded:
                        cmd = assemble_bounded_argv(
                            output_template=output_template,
                            format_selector=current_format_selector,
                            video_url=video_url,
                            cookies_path=cookies_for_attempt if plan.get("use_cookie") else None,
                            plugin_prefix=ytdlp_cli_js_prefix() if plan.get("use_plugin_dir") else None,
                        )
                    else:
                        cmd = build_cmd(
                            plan['player_client'],
                            cookies_for_attempt,
                            flags,
                            proxy_for_attempt,
                            current_format_selector,
                        )
                    print(f"Executing command: {' '.join(cmd)}")
                    attempt_timeout = SINGLE_VIDEO_ATTEMPT_TIMEOUT_SECONDS
                    if job:
                        remaining = int(job.effective_timeout_seconds())
                        if job.started_at:
                            elapsed = (datetime.utcnow() - job.started_at).total_seconds()
                            remaining = max(1, int(job.effective_timeout_seconds() - elapsed))
                        attempt_timeout = min(SINGLE_VIDEO_ATTEMPT_TIMEOUT_SECONDS, remaining)
                    run_result = run_logged_command(
                        cmd,
                        timeout=attempt_timeout,
                        cwd=str(project_root),
                        env=env,
                        job_id=job.id if job else None,
                        cancel_check=(
                            (lambda: job.is_cancellation_requested() or job.should_timeout())
                            if job else None
                        ),
                    )
                    if run_result.stdout:
                        print("=== STDOUT ===")
                        print(run_result.stdout)
                    if run_result.stderr:
                        print("=== STDERR ===")
                        print(run_result.stderr)
                    print(f"Process exit code: {run_result.returncode}")
                    selected = extract_selected_format(run_result.stdout, run_result.stderr)
                    saw_403 = output_has_403(run_result.stdout, run_result.stderr)
                    saw_gate = output_has_format_gate(run_result.stdout, run_result.stderr)
                    if saw_403 or saw_gate:
                        seen_sabr_or_403 = True
                    print(
                        format_ytdlp_attempt_line(
                            client=plan['player_client'],
                            format_req=current_format_selector,
                            selected=selected,
                            exit_code=run_result.returncode,
                            saw_403=saw_403 or saw_gate,
                        )
                    )
                    if saw_gate and not saw_403:
                        print("[QualityRetry] format-gate: unable to download format / not available")
                    return run_result

                def finish_success(outcome: str = "accept") -> bool:
                    keepable = None
                    if retry_video_id:
                        keepable = find_keepable_or_parked_video(output_dir, retry_video_id)
                        if keepable:
                            delete_parked_if_keepable_exists(output_dir, retry_video_id)
                            if download_archive and not safe_quality_upgrade:
                                record_id_in_archive(output_dir / "archive.txt", retry_video_id)
                        elif not extract_audio:
                            print(
                                f"[QualityRetry] Refusing to finalize {retry_video_id}: "
                                "no keepable file on disk"
                            )
                            emit_quality_summary("failed")
                            return False
                    emit_quality_summary(outcome)
                    if cookies_for_attempt:
                        try:
                            record_cookie_outcome(cookies_for_attempt, success=True)
                        except Exception:
                            pass
                    if safe_quality_upgrade:
                        return self._finalize_safe_quality_upgrade(
                            config, playlists_dir, output_dir, job_data
                        )
                    self._finalize_single_video_download(config, output_dir, job_data)
                    return True

                def accept_or_continue_after_success(label: str, run_result=None) -> bool:
                    """Finalize a tall-enough file; park a short one and keep trying."""
                    nonlocal last_probed_height
                    attempts_remaining = min(max_attempts, len(attempt_plan)) - attempt_index
                    archive_skip = bool(
                        run_result is not None
                        and output_has_archive_skip(run_result.stdout, run_result.stderr)
                    )
                    if archive_skip and retry_video_id:
                        action = resolve_archive_skip_action(output_dir, retry_video_id)
                        print(f"[QualityRetry] archive_skip action={action}{label}")
                        if action == "keepable":
                            print(f"Single video download completed successfully{label}")
                            return finish_success("accept")
                        if action == "unpark":
                            print(
                                f"[QualityRetry] Archive skip with parked file only; "
                                f"installing last resort{label}"
                            )
                            return finish_success("last_resort")
                        removed = remove_id_from_archive(
                            output_dir / "archive.txt", retry_video_id
                        )
                        print(
                            f"[QualityRetry] Archive skip with no file "
                            f"(cleared_archive={removed}); continuing ladder{label}"
                        )
                        return False
                    if extract_audio or not retry_video_id:
                        print(f"Single video download completed successfully{label}")
                        return finish_success()
                    media = find_downloaded_video(output_dir, retry_video_id)
                    probed = probe_height(media) if media else None
                    last_probed_height = probed
                    if media is None:
                        print(
                            f"[QualityRetry] Exit 0 but no playable file for "
                            f"{retry_video_id}; not treating as success{label}"
                        )
                        return False
                    if use_bounded:
                        action = fresh_chase_action(probed, job_target_height)
                        if action != "accept":
                            if action == "park_fail":
                                parked = park_below_target_file(media)
                                print(
                                    f"[QualityRetry] below_target parked {parked.name} "
                                    f"height={probed} target={job_target_height} "
                                    "archive=not_written"
                                )
                            else:
                                print(
                                    f"[QualityRetry] Exit 0 but height {probed} is not "
                                    f"acceptable for {retry_video_id}{label}"
                                )
                            return False
                    if should_keep_trying_for_target_height(
                        probed, job_target_height, attempts_remaining
                    ):
                        success_target = effective_success_target_height(job_target_height)
                        print(
                            f"[QualityRetry] Got {probed}p but success target is "
                            f"{success_target}p ({attempts_remaining} attempts left); "
                            f"parking and retrying{label}"
                        )
                        parked = park_below_target_file(media)
                        print(f"[QualityRetry] Parked below-target file: {parked.name}")
                        return False
                    print(f"Single video download completed successfully{label}")
                    return finish_success()

                def try_height_locked_formats(reason: str) -> bool:
                    if use_bounded or extract_audio:
                        return False
                    success_target = effective_success_target_height(job_target_height)
                    if not success_target or success_target < 1080:
                        return False
                    locked = height_locked_format_selectors(job_target_height)[:3]
                    chunk_flags = ['--http-chunk-size', '10M']
                    for idx, fb_selector in enumerate(locked, start=1):
                        print(f"[QualityRetry] {reason} fallback #{idx}: -f {fb_selector}")
                        fb_result = run_ytdlp(fb_selector, extra_flags=chunk_flags)
                        if fb_result.returncode == 0:
                            if accept_or_continue_after_success(
                                f" (via {reason} {fb_selector})", fb_result
                            ):
                                return True
                    return False

                # Initial command with requested format
                attempt_log = (
                    f"attempt={attempt_index}/{min(max_attempts, len(attempt_plan))} "
                    f"step={plan.get('name') or 'legacy'} "
                    f"client={plan['player_client'] or 'web'} "
                    f"cookie={(Path(cookies_for_attempt).name if cookies_for_attempt else 'none')} "
                    f"proxy={(proxy_for_attempt or 'none')} "
                    f"skip_cookies={bool(plan.get('skip_cookies'))} "
                    f"format={format_selector}"
                )
                print(attempt_log)
                clients_tried.append(str(plan['player_client'] or 'web'))

                result = run_ytdlp(format_selector)

                if use_bounded:
                    if result.returncode == 0 and accept_or_continue_after_success("", result):
                        return True
                    short_file = (
                        result.returncode == 0
                        and fresh_chase_action(last_probed_height, job_target_height) == "park_fail"
                    )
                    if attempt_index < len(attempt_plan) and should_escalate(
                        result.stdout, result.stderr, short_file=short_file
                    ):
                        print(
                            f"[QualityRetry] {plan.get('name')} did not reach 1080; "
                            "trying the next automatic step"
                        )
                        continue
                    break

                if result.returncode == 0:
                    if accept_or_continue_after_success("", result):
                        return True
                    if try_height_locked_formats("short-download"):
                        return True
                    delay_ms = random.randint(backoff_min_ms, backoff_max_ms)
                    time.sleep(delay_ms / 1000.0)
                    continue

                stderr_lower = (result.stderr or '').lower()
                format_unavailable = (
                    'requested format is not available' in stderr_lower
                    or 'requested formats are incompatible' in stderr_lower
                    or 'format not available' in stderr_lower
                )
                sabr_marker = 'sabr' in stderr_lower or 'missing a url' in stderr_lower
                forbidden_403 = 'http error 403' in stderr_lower or 'forbidden' in stderr_lower
                if sabr_marker or forbidden_403:
                    seen_sabr_or_403 = True

                # 403 and --check-formats "not available" both need 1080 itags
                # before progressive 22/720 fallbacks.
                if (not extract_audio) and (forbidden_403 or sabr_marker or format_unavailable):
                    reason = "403" if (forbidden_403 or sabr_marker) else "format-unavailable"
                    if try_height_locked_formats(reason):
                        return True

                if (not extract_audio) and format_unavailable and not forbidden_403:
                    fallback_selectors = format_unavailable_fallback_selectors(
                        job_target_height, format_selector
                    )
                    for idx, fb_selector in enumerate(fallback_selectors, start=1):
                        print(f"[FormatFallback] Trying fallback #{idx}: -f {fb_selector}")
                        fb_result = run_ytdlp(fb_selector)
                        if fb_result.returncode == 0:
                            if accept_or_continue_after_success(
                                " (via format fallback)", fb_result
                            ):
                                return True
                            continue
                        result = fb_result
                        stderr_lower = (result.stderr or '').lower()
                        if 'http error 403' in stderr_lower or 'forbidden' in stderr_lower:
                            seen_sabr_or_403 = True
                            if try_height_locked_formats("403"):
                                return True
                            break

                # Decide if we should retry based on stdout/stderr markers
                retryable_marker = is_retryable_download_error(result.stdout, result.stderr)
                is_permanent = is_permanent_download_error(result.stdout, result.stderr)
                if output_has_403(result.stdout, result.stderr) or 'sabr' in stderr_lower:
                    seen_sabr_or_403 = True

                if is_permanent or attempt_index >= max_attempts:
                    if cookies_for_attempt and failure_class_from_output(result.stdout, result.stderr) == "po_token_failed":
                        print("[QualityRetry] po_token_failed; cookie health unchanged")
                    elif cookies_for_attempt:
                        try:
                            record_cookie_outcome(cookies_for_attempt, success=False)
                        except Exception:
                            pass
                    if safe_quality_upgrade and is_permanent:
                        from utils.quality_upgrade import cleanup_staging
                        cleanup_staging(output_dir)
                        raise ValueError(
                            "YouTube video unavailable; original library file was not modified"
                        )
                    # Stop retrying
                    break

                # Retry on transient YouTube client/cookie issues (incl. stale cookies).
                if retryable_marker:
                    if cookies_for_attempt and failure_class_from_output(result.stdout, result.stderr) == "po_token_failed":
                        print("[QualityRetry] po_token_failed; cookie health unchanged")
                    elif cookies_for_attempt:
                        try:
                            record_cookie_outcome(cookies_for_attempt, success=False)
                        except Exception:
                            pass
                    # backoff with jitter
                    delay_ms = random.randint(backoff_min_ms, backoff_max_ms)
                    time.sleep(delay_ms / 1000.0)
                    continue
                else:
                    if cookies_for_attempt and failure_class_from_output(result.stdout, result.stderr) == "po_token_failed":
                        print("[QualityRetry] po_token_failed; cookie health unchanged")
                    elif cookies_for_attempt:
                        try:
                            record_cookie_outcome(cookies_for_attempt, success=False)
                        except Exception:
                            pass
                    # Unknown error kind; do not spin endlessly
                    break

            if use_bounded:
                print("Single video download failed after the bounded attempt")
                emit_quality_summary("failed")
                return False

            restored = unpark_best_below_target(output_dir, retry_video_id) if retry_video_id else None
            if restored:
                last_probed_height = probe_height(restored)
                print(
                    f"[QualityRetry] 1080p not reached; installing last parked file "
                    f"{restored.name} as last resort"
                )
                return finish_success("last_resort")

            # If reached here, not successful
            print("Single video download failed after attempts")
            emit_quality_summary("failed")
            if safe_quality_upgrade:
                from utils.quality_upgrade import cleanup_staging
                cleanup_staging(output_dir)
            if seen_sabr_or_403:
                # Raise exception to classify as network error for queue retry policy
                raise RuntimeError("network: SABR/403 encountered across attempts")
            return False
                
        except subprocess.TimeoutExpired:
            print("Single video download timed out (1 hour)")
            if bool(job_data.get('safe_quality_upgrade')):
                try:
                    from utils.quality_upgrade import cleanup_staging
                    cleanup_staging(output_dir)
                except Exception:
                    pass
            return False
        except RuntimeError:
            raise
        except ValueError:
            raise
        except Exception as e:
            print(f"Exception during single video download: {e}")
            if bool(job_data.get('safe_quality_upgrade')):
                try:
                    from utils.quality_upgrade import cleanup_staging
                    cleanup_staging(output_dir)
                except Exception:
                    pass
            return False

    def _resolve_job_video_id(self, job_data: dict) -> str:
        """Return video_id from job data or parse it from the download URL."""
        video_id = (job_data.get('video_id') or '').strip()
        if video_id:
            return video_id
        try:
            from utils.youtube_channel_urls import extract_video_id_from_url
            return extract_video_id_from_url(job_data.get('playlist_url') or '') or ''
        except Exception:
            return ''

    def _persist_download_metadata(self, output_dir: Path, video_id: str | None = None) -> None:
        """Save youtube_video_metadata from yt-dlp info.json before sidecar cleanup."""
        try:
            from utils.metadata_utils import persist_download_metadata_from_directory
            persist_download_metadata_from_directory(
                output_dir,
                video_id=video_id or None,
                logger_func=print,
            )
        except Exception as e:
            print(f"[PostProcess] Warning: failed to persist download metadata: {e}")

    def _sync_published_dates_after_scan(self, video_id: str | None = None) -> None:
        """Copy publication dates onto track rows created by the library scan."""
        try:
            from utils.metadata_utils import sync_missing_published_dates_from_metadata
            sync_missing_published_dates_from_metadata(video_id=video_id or None, logger_func=print)
        except Exception as e:
            print(f"[PostProcess] Warning: failed to sync published_date: {e}")

    def _finalize_safe_quality_upgrade(
        self, config: dict, playlists_dir: Path, staging_dir: Path, job_data: dict
    ) -> bool:
        """Persist metadata, rotate only if better, never delete the original on failure."""
        from utils.quality_compare import parse_local_height
        from utils.quality_upgrade import cleanup_staging, find_downloaded_video, rotate_if_better

        video_id = self._resolve_job_video_id(job_data)
        print(f"[QualityUpgrade] Finalizing {video_id} from {staging_dir}")
        self._persist_download_metadata(staging_dir, video_id or None)

        new_file = find_downloaded_video(staging_dir, video_id) if video_id else None
        if not new_file:
            print("[QualityUpgrade] No staging media found; original file left untouched")
            cleanup_staging(staging_dir)
            return False

        from database import get_connection

        original_path = None
        old_height = None
        max_height = job_data.get('target_height')
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT t.relpath, t.resolution, yvm.max_available_height
                FROM tracks t
                LEFT JOIN youtube_video_metadata yvm ON yvm.youtube_id = t.video_id
                WHERE t.video_id = ?
                LIMIT 1
                """,
                (video_id,),
            ).fetchone()
            if row:
                relpath, resolution, db_max_height = row
                old_height = parse_local_height(resolution)
                if db_max_height:
                    try:
                        max_height = max(int(max_height or 0), int(db_max_height))
                    except (TypeError, ValueError):
                        max_height = db_max_height
                if relpath:
                    original_path = (playlists_dir / relpath).resolve()
        finally:
            conn.close()

        if original_path is None:
            print("[QualityUpgrade] Track path missing in DB; leaving original untouched")
            cleanup_staging(staging_dir)
            return False

        rotate = rotate_if_better(
            original_path=original_path,
            new_path=new_file,
            playlists_root=playlists_dir,
            old_height=old_height,
            max_height=int(max_height) if max_height else None,
        )
        surviving_path = original_path if original_path.exists() else None
        if rotate.get("rotated"):
            dest = Path(rotate["destination"])
            relpath = str(dest.resolve().relative_to(playlists_dir)).replace("\\", "/")
            conn = get_connection()
            try:
                conn.execute(
                    "UPDATE tracks SET relpath = ?, filetype = ? WHERE video_id = ?",
                    (relpath, dest.suffix.lstrip(".").lower(), video_id),
                )
                conn.commit()
            finally:
                conn.close()
            print(f"[QualityUpgrade] Updated track {video_id} -> {relpath}")
            surviving_path = dest
        else:
            print(f"[QualityUpgrade] No rotation ({rotate.get('reason')}); original kept")

        if video_id and surviving_path:
            try:
                from utils.media_probe import rescan_track_media_properties

                result = rescan_track_media_properties(
                    video_id=video_id,
                    file_path=surviving_path,
                    refresh_duration=True,
                    refresh_size=True,
                )
                if result.get("success"):
                    print(
                        f"[QualityUpgrade] Probed {video_id}: "
                        f"resolution={result.get('resolution')} bitrate={result.get('bitrate')}"
                    )
                else:
                    print(f"[QualityUpgrade] Probe warning: {result.get('error')}")
            except Exception as exc:
                print(f"[QualityUpgrade] Surviving-file probe failed: {exc}")

        if not rotate.get("rotated"):
            cleanup_staging(staging_dir)
            return rotate.get("reason") == "new_file_not_better"

        self._sync_published_dates_after_scan(video_id or None)
        cleanup_staging(staging_dir)
        return True

    def _finalize_single_video_download(self, config: dict, output_dir: Path, job_data: dict) -> None:
        """Persist metadata, update the track row, then remove yt-dlp sidecars."""
        video_id = self._resolve_job_video_id(job_data)
        skip_full_scan = bool(job_data.get('skip_full_scan'))
        print(f"[PostProcess] Debug: video_id='{video_id}', skip_full_scan={skip_full_scan}")
        print(f"[PostProcess] Debug: job_data keys: {list(job_data.keys())}")

        # Persist before cleanup deletes *.info.json
        self._persist_download_metadata(output_dir, video_id or None)

        try:
            if video_id and skip_full_scan:
                print(f"[PostProcess] Using optimized single-track update for {video_id}")
                print(f"[PostProcess] Running full scan first to ensure track {video_id} is in DB")
                self._update_database_scan(config.get('DB_PATH'))
                print(f"[PostProcess] Now updating media properties for {video_id}")
                self._update_single_track_path_and_probe(config, output_dir, video_id)
                try:
                    self._cleanup_old_variants_if_safe(config, video_id)
                except Exception as ce:
                    print(f"[PostProcess] Cleanup skipped due to error: {ce}")
            else:
                print(f"[PostProcess] Using fallback full database scan (video_id={bool(video_id)}, skip_full_scan={skip_full_scan})")
                self._update_database_scan(config.get('DB_PATH'))
        except Exception as e:
            print(f"[PostProcess] Warning: failed to update DB optimally: {e}")
            self._update_database_scan(config.get('DB_PATH'))

        self._sync_published_dates_after_scan(video_id or None)
        self._cleanup_folder_temp_files(output_dir)

    def _update_single_track_path_and_probe(self, config: dict, output_dir: Path, video_id: str) -> None:
        """Update a single track's relpath based on the freshly downloaded file and rescan media properties.

        Looks for a file named '* [<video_id>].<ext>' in output_dir with latest mtime.
        Updates tracks.relpath if changed and triggers media probe to refresh bitrate/resolution/size.
        """
        print(f"[PostProcess] Starting _update_single_track_path_and_probe for {video_id} in {output_dir}")
        try:
            from database import get_connection
            # Resolve ROOT_DIR for relpath computation
            root_dir = None
            if config.get('ROOT_DIR'):
                r = Path(config['ROOT_DIR'])
                root_dir = r if r.name == 'Playlists' else r / 'Playlists'
            if not root_dir:
                # attempt to infer from output_dir's parents
                candidates = [p for p in output_dir.parents]
                for p in candidates:
                    if p.name == 'Playlists':
                        root_dir = p
                        break
            if not root_dir:
                print('[PostProcess] ROOT_DIR not resolved, skipping optimized update')
                return

            from utils.ytdlp_format_retry import find_keepable_or_parked_video

            target_file = find_keepable_or_parked_video(output_dir, video_id)
            if not target_file:
                print(f"[PostProcess] No file found for video {video_id} in {output_dir}")
                return

            # Compute relpath and update if changed (also update filetype)
            relpath = str(target_file.resolve().relative_to(root_dir)).replace('\\', '/')
            conn = get_connection()
            cur = conn.cursor()
            row = cur.execute("SELECT relpath FROM tracks WHERE video_id = ? LIMIT 1", (video_id,)).fetchone()
            current_rel = row[0] if row else None
            if not current_rel:
                # Track may not be in DB yet; run full scan to add it properly
                conn.close()
                print(f"[PostProcess] Track {video_id} not found in DB; running full scan to add it")
                self._update_database_scan(config.get('DB_PATH'))
                return

            if current_rel != relpath:
                filetype = target_file.suffix.lstrip('.').lower()
                cur.execute("UPDATE tracks SET relpath = ?, filetype = ? WHERE video_id = ?", (relpath, filetype, video_id))
                conn.commit()
                print(f"[PostProcess] Updated relpath for {video_id}: {current_rel} -> {relpath}")

            # Use common utility method for media probing and database update
            from utils.media_probe import rescan_track_media_properties
            
            result = rescan_track_media_properties(
                video_id=video_id,
                file_path=target_file,
                refresh_duration=True,  # Always refresh duration for new downloads
                refresh_size=True       # Always refresh size for new downloads
            )
            
            if result["success"]:
                print(f"[PostProcess] Probed media for {video_id}: bitrate={result['bitrate']}, resolution={result['resolution']}, fps={result['video_fps']}, codec={result['video_codec']}")
                print(f"[PostProcess] Updated fields: {result['fields_updated']}")
            else:
                print(f"[PostProcess] Warning: Media probe failed for {video_id}: {result['error']}")
            
            conn.close()
        except Exception as e:
            print(f"[PostProcess] Error updating single track: {e}")

    def _cleanup_old_variants_if_safe(self, config: dict, video_id: str) -> None:
        """Remove other files with the same [video_id] when DB already points to the new file.

        Preconditions:
        - tracks.relpath exists and points to an existing file
        - Only files in the same directory with '*[video_id].*' will be considered
        """
        import re
        from database import get_connection
        root_dir = None
        if config.get('ROOT_DIR'):
            r = Path(config['ROOT_DIR'])
            root_dir = r if r.name == 'Playlists' else r / 'Playlists'
        if not root_dir or not root_dir.exists():
            return
        conn = get_connection()
        try:
            cur = conn.cursor()
            row = cur.execute("SELECT relpath FROM tracks WHERE video_id = ? LIMIT 1", (video_id,)).fetchone()
            if not row or not row[0]:
                return
            relpath = row[0]
            current_file = (root_dir / relpath).resolve()
            if not current_file.exists():
                return
            start_dir = current_file.parent
            pattern = re.compile(r"\[" + re.escape(video_id) + r"\]")
            allowed_exts = {'.mp4', '.mkv', '.webm', '.mov', '.m4a', '.mp3', '.opus', '.flac'}
            removed = 0
            for candidate in start_dir.glob('*'):
                try:
                    if not candidate.is_file():
                        continue
                    if candidate.resolve() == current_file:
                        continue
                    if not pattern.search(candidate.stem):
                        continue
                    if candidate.suffix.lower() not in allowed_exts:
                        # keep thumbnails and json sidecars
                        continue
                    # Safe remove other variant
                    candidate.unlink(missing_ok=True)
                    removed += 1
                    print(f"[Cleanup] Removed old variant: {candidate.name}")
                except Exception as e:
                    print(f"[Cleanup] Failed to remove {candidate}: {e}")
            if removed:
                print(f"[Cleanup] Old variants removed: {removed}")
        finally:
            conn.close()
    
    def _update_database_scan(self, db_path: str = None):
        """Updates database by scanning new files."""
        try:
            # Load configuration to get direct paths  
            project_root = Path(__file__).parent.parent.parent
            config = self._load_config(project_root)
            playlists_dir = config.get('PLAYLISTS_DIR', 'D:/music/Youtube/Playlists')
            config_db_path = config.get('DB_PATH', 'D:/music/Youtube/DB/tracks.db')
            
            # Use provided db_path or fall back to config or default
            if not db_path:
                db_path = config_db_path
            
            # Call scan_to_db.py to update database
            scan_script = project_root / 'scan_to_db.py'
            
            if scan_script.exists():
                cmd = [
                    sys.executable,
                    str(scan_script),
                    '--playlists-dir', playlists_dir,
                    '--db-path', db_path
                ]
                
                print(f"Running database scan with playlists: {playlists_dir}")
                print(f"Running database scan with database: {db_path}")
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minutes timeout for scanning
                )
                
                if result.returncode == 0:
                    print("Database scan completed successfully")
                    if result.stdout:
                        print(result.stdout.strip())
                else:
                    print(f"Database scan failed: {result.stderr}")
            else:
                print("Warning: scan_to_db.py not found, skipping database update")
                
        except Exception as e:
            print(f"Warning: Failed to update database: {e}")
    
    def _load_config(self, project_root: Path) -> dict:
        """Loads configuration from .env file."""
        config = {}
        env_path = project_root / '.env'
        
        if env_path.exists():
            try:
                with open(env_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip().lstrip('\ufeff')  # Remove BOM
                        if line and '=' in line and not line.startswith('#'):
                            key, value = line.split('=', 1)
                            config[key.strip()] = value.strip()
            except Exception as e:
                print(f"Warning: Failed to load .env file: {e}")
        
        return config

    def _check_yt_dlp_version(self, config: dict) -> None:
        """Log yt-dlp version and warn if older than minimum configured version."""
        try:
            if self._yt_dlp_version_checked:
                return
            self._yt_dlp_version_checked = True

            import subprocess
            result = subprocess.run(['yt-dlp', '--version'], capture_output=True, text=True, timeout=10)
            version_str = (result.stdout or '').strip()
            if not version_str:
                print("[yt-dlp] Unable to determine yt-dlp version")
                return

            print(f"[yt-dlp] Detected yt-dlp version: {version_str}")

            min_required = str(config.get('YTDLP_MIN_VERSION', '2026.3.17')).strip()

            def parse_v(s: str):
                try:
                    parts = s.split('.')
                    return tuple(int(p) for p in parts[:3])
                except Exception:
                    return None

            cur = parse_v(version_str)
            req = parse_v(min_required)
            if cur and req and cur < req:
                print(f"[yt-dlp] Warning: yt-dlp {version_str} is older than recommended minimum {min_required}. Consider upgrading: pip install -U yt-dlp")
        except Exception as e:
            print(f"[yt-dlp] Version check skipped due to error: {e}")
    
    def get_worker_info(self) -> dict:
        """Worker information for monitoring."""
        info = super().get_worker_info()
        info.update({
            'description': 'Downloads YouTube playlists and single videos using yt-dlp',
            'max_concurrent_jobs': 2,  # Can download 2 playlists in parallel
            'average_duration': '15-60 minutes',
            'supported_features': [
                'playlist_download',
                'single_video_download',
                'audio_extraction',
                'format_selection',
                'playlist_range',
                'download_archive',
                'database_update'
            ]
        })
        return info 
    
    def _cleanup_folder_temp_files(self, folder_path: Path):
        """
        Clean up temporary files in the specified folder after download.
        
        Args:
            folder_path: Path to folder to clean up
        """
        try:
            if not folder_path.exists():
                return
                
            print(f"Cleaning up temporary files in: {folder_path}")
            
            # Temporary files and YouTube metadata files patterns
            temp_patterns = [
                '*.tmp',
                '*.temp',
                '*.part',
                '*.download',
                '*.ytdl',
                '*.pyc',
                # YouTube metadata files (yt-dlp creates these)
                '*.info.json',      # Detailed video information
                '*.description',    # Video descriptions
                '*.thumbnail',      # Video thumbnails
                '*.webp',          # WebP images (thumbnails)
                '*.jpg',           # JPEG images (thumbnails) 
                '*.png',           # PNG images (thumbnails)
            ]
            
            removed_count = 0
            total_size = 0
            
            for pattern in temp_patterns:
                for file_path in folder_path.glob(pattern):
                    if file_path.is_file():
                        try:
                            file_size = file_path.stat().st_size
                            file_path.unlink()
                            print(f"  [Cleanup] Removed: {file_path.name} ({file_size:,} bytes)")
                            removed_count += 1
                            total_size += file_size
                        except Exception as e:
                            print(f"  [Cleanup] Failed to remove {file_path.name}: {e}")
                
                # Handle __pycache__ directories
                if pattern == '__pycache__':
                    for cache_dir in folder_path.glob('__pycache__'):
                        if cache_dir.is_dir():
                            try:
                                shutil.rmtree(cache_dir)
                                print(f"  [Cleanup] Removed directory: {cache_dir.name}")
                                removed_count += 1
                            except Exception as e:
                                print(f"  [Cleanup] Failed to remove directory {cache_dir.name}: {e}")
            
            if removed_count > 0:
                print(f"[Cleanup] Completed: {removed_count} files removed, {total_size / (1024*1024):.1f} MB freed")
            else:
                print("[Cleanup] No temporary files found to remove")
                
        except Exception as e:
            print(f"[Cleanup] Warning: Failed to cleanup temporary files: {e}") 
# Plan: Download 1080p by proving one GVS PO-token route

Status: `IMPLEMENTED`  
Owner: Job Queue / `playlist_download_worker`  
Repo scope: `Youtube` (this working tree, `C:\Users\eL\Dropbox\Programming\CursorProjects\Youtube`)  
Last updated: 2026-12-07T20:40:37Z  
Prompt: library card **#6 Create Plan**, id 6, revision 4, content hash `e827431e9d77ba44364e435e53a1e4852e06a3060bc34ec3c50efb7da8008c62`  
Active skin: **Skin A — Prove one provider, then bind it** (default)

This file is the living plan. Progress is [`PLAN_1080_GVS_DOWNLOAD_PROGRESS.md`](PLAN_1080_GVS_DOWNLOAD_PROGRESS.md). The visual companion is the canvas [`plan-1080-gvs-download.canvas.tsx`](file:///C:/Users/eL/.cursor/projects/c-Users-eL-Dropbox-Programming-CursorProjects-Youtube/canvases/plan-1080-gvs-download.canvas.tsx). A new Cursor dialog must be able to implement from these three files plus the code paths named below. It must not depend on the chat that wrote this plan.

Prompt **#5 Review plan** finished at 2026-12-07T16:42:58Z with `APPROVE WITH DEFERRED` (CRITICAL 0, HIGH 0). Phases 0–5 are done in this working tree. The 1080 gate passed at 2026-12-07T17:26:09Z. Live job `#69165` accepted height 1080 on the plain step at 2026-12-07T18:32:03Z. The nine August jobs `#69166`–`#69174` each logged `final_height=1080 outcome=accept`. Cookie and plugin steps are coded and covered by the policy check. They have not run on a live blocked video.

## Current route

This section is the rule as of 2026-12-07T19:37:29Z. Sentences in sections 5, 6, 7, 8, and 9 that still describe one process, no cookies, a `legacy_ladder` rollback, a fast fail when bgutil is down, or `safe_quality_upgrade` left on the six-client ladder are history. Do not put those behaviors back. Setting `YTDLP_DOWNLOAD_POLICY=legacy_ladder` does nothing.

- `download_policy_name` always returns `gvs_bounded`. A config value `legacy_ladder` is ignored. There is no rollback switch.
- One video runs at most three yt-dlp processes, in order, and stops at the first file whose probed height is at least 1080: `plain` (no cookie, no plugin dir), `cookie` (one healthy cookie), `hardened` (that cookie plus the local plugin dir).
- No `--user-agent`, no `player_client=`, no static `po_token=`.
- A closed bgutil port does not skip the download. `blocks_when_po_provider_down()` returns false.
- A fresh file under 1080 is parked and is not archived. `archive_skip` may still unpark when the id is already in `archive.txt`.
- `safe_quality_upgrade` uses this same `_download_single_video` route. `_finalize_safe_quality_upgrade` still runs only after a file is accepted. The six-client body is gone.
- `extract_audio` uses `assemble_bounded_argv` with `bestaudio` and does not enter the height park.
- `PLAYLIST_DOWNLOAD` and `PLAYLIST_SYNC` stay on `download_playlist.py`.

## 0. Local memory graph (this repo has no Jira and no tenant database)

Operator correction, 2026-12-07T16:02:48Z: this repository is not a tenant knowledge-base project and it has no Jira project. Do not create Jira tickets. Do not call `kb_add_knowledge`, `kb_add_idea`, or `kb_link_add` for this work. Do not stop a later dialog because `kb_repo_memory_catalog` has no `youtube` row. That absence is expected.

Canonical memory is local markdown plus the canvas, linked to each other:

| Node | Role | Linked from / to |
|------|------|------------------|
| `docs/features/PLAN_1080_GVS_DOWNLOAD.md` | This living plan | Progress, canvas, integrity plan, SABR roadmap, feature README |
| `docs/features/PLAN_1080_GVS_DOWNLOAD_PROGRESS.md` | Append-only progress | This plan, canvas |
| `C:\Users\eL\.cursor\projects\c-Users-eL-Dropbox-Programming-CursorProjects-Youtube\canvases\plan-1080-gvs-download.canvas.tsx` | Visual of the incident, skins, and phases | This plan, progress |
| `docs/features/DOWNLOAD_LADDER_INTEGRITY_PLAN.md` | Predecessor. Slices A–C stay in force. Slices G–J did not produce 1080p | This plan continues the provider gate |
| `docs/features/DOWNLOAD_LADDER_BOTCHECK_AND_COOKIES_PLAN.md` | Pointer only. Superseded by the integrity plan | Do not revive |
| `docs/features/INTERMITTENT_403_SABR_ROADMAP.md` | Historical client-ladder idea | Do not re-implement |
| `docs/features/README.md` | Index of feature plans | Lists this plan |

Tenant MCP was queried so the absence is evidence, not a skipped harvest. See section 3. Disk code is the source of truth for symbols.

Cursor-dialog mutation proof was not required: this workspace has no living-plan mutation-proof rule.

## 1. Goal and non-goals

### Goal

A normal single-video library download of a public 1080p (or higher) YouTube video finishes with a playable file whose probed height is **at least 1080**, one `youtube <id>` line in that folder's `archive.txt`, and no `.below_target` leftover for that id.

The route that produces that file is chosen by a one-video CLI gate, then bound into the existing worker. The worker does not discover 1080 by walking clients and itags.

### Non-goals

- Do not lower the 1080 success cap.
- Do not delete Slices A–C (archive written only on accept, parked files deleted only after a keepable non-parked file exists, `--windows-filenames`).
- Do not change `safe_quality_upgrade` staging or `_finalize_safe_quality_upgrade`.
- Do not mass-refresh cookies. Do not treat PO / SABR / 403 as a bad cookie.
- Do not add more player clients or per-itag subprocesses to compensate for a missing PO provider.
- Do not keep a static `YOUTUBE_PO_TOKEN` as the production solution.
- Do not retry the August 2026 batch (`PaWnhOl4Uag`, `p2J13lyaPbc`, `iHt8pZTR6_c`, and the six failures in the integrity plan) until Phase 3 passes on `S9NX1iS0Bm0`.
- Do not fix the Jobs UI "Worker: Not assigned" label. `job.log` already names `playlist_download_worker`. Empty `worker_id` is display-only.
- Do not split Flask access lines out of `logs/jobs/*/stdout.log` in this plan.
- Do not commit or push unless the operator asks.

## 2. Incident that this plan must make impossible

Video `S9NX1iS0Bm0`, title starting `У Путіна справи кепські`, folder `D:\music\Youtube\Playlists\News\Channel-STERNENKO`. Job `#69117`, type `single_video_download`, worker symbol `playlist_download_worker`.

| Event | UTC |
|-------|-----|
| First start | 2026-12-07T00:54:39.010426Z |
| First failure | 2026-12-07T01:54:34.496349Z (`Job execution returned False`, about 3600s, the default job timeout) |
| Manual retry `POST /api/jobs/69117/retry` | logged just before the second start |
| Second start | 2026-12-07T15:32:56.448014Z |
| Still minting PO tokens | scheduler lines through 2026-12-07T15:53:12Z in the same stdout |
| bgutil `127.0.0.1:4416` checked closed | 2026-12-07T16:02:48Z (TCP connect failed during plan harvest) |

Logs: `logs/jobs/job_069117_single_video_download/job.log`, `stdout.log`. `stderr.log` is empty because yt-dlp output is on the process stdout that the job log captures.

What the second run actually did, from `stdout.log`:

1. `attempt=1/6 client=web cookie=cookies15.txt` then, after the retry, `cookies3.txt`. Format chain asks for AVC 2160, then 1440, then 1080, then `137+140`.
2. yt-dlp reports `Downloading 1 format(s): 137+140` and then `HTTP Error 403: Forbidden`.
3. `[QualityRetry] 403 fallback` spawns **more** yt-dlp processes for `137+140`, `137+251`, `299+140`, then lower selectors.
4. `android` and `ios` sometimes exit 0 with **format 18 (360p)**. The worker prints `Got 360p but success target is 1080p` and renames the file to `.below_target*.mp4`.
5. `attempt=4/6 client=mweb` is where the clock goes. Every format attempt mints a GVS PO token. `wpc-headless` logs `Timed out waiting for WebPoClient to be available in browser` / `Could not find WebPoClient in browser`. The same log shows `pot:bgutil:http` cannot reach `http://127.0.0.1:4416/ping`.
6. The combined stdout contains **858** `Timed out waiting for WebPoClient` lines. Each wait is 10 × 1s inside `get_webpo_client_path` (`WEB_PO_BACKOFF_SECONDS = 1`, loop `count < 10`). Extractor retries and several PO contexts multiply that wait inside one process, and the itag loop multiplies processes.
7. yt-dlp on the command line is `2026.07.04` and warns that it is older than 90 days. The command still passes Chrome/121 `--user-agent` and `--extractor-args youtubepot-wpc:browser_path=__disabled_use_wpc_headless__`.

Files already on disk at 2026-12-07T16:02:48Z (do not delete them in Phase 0 or Phase 1):

| File | Bytes |
|------|------:|
| `...[S9NX1iS0Bm0].below_target.mp4` | 47,151,786 |
| `...[S9NX1iS0Bm0].below_target_1.mp4` | 47,151,786 |
| `...[S9NX1iS0Bm0].below_target_2.mp4` | 47,151,786 |
| `...[S9NX1iS0Bm0].info.json` | 521,829 |
| `...[S9NX1iS0Bm0].webp` | 106,060 |

There is no accepted `...[S9NX1iS0Bm0].mp4`. The three parked files are the same 360p download saved three times.

UI "Retries: 0/3" is the queue retry counter. `job.log` says `Retry attempt: 1/4` because the worker prints `retry_count + 1` against `max_retries`. Neither number is the six-client ladder. The ladder is `default_403_attempt_plan()` (6 steps) plus the inner itag processes. `YTDLP_MAX_ATTEMPTS` defaults to 6.

## 3. Context harvest

### 3.1 Repo memory map (disk)

| Path | Why it matters | Touch / do not touch |
|------|----------------|----------------------|
| `services/job_workers/playlist_download_worker.py` | `_download_single_video` builds the ladder, forced UA, static PO token, and `try_height_locked_formats` | Touch in Phase 2 only, after the CLI gate names a winner |
| `utils/ytdlp_format_retry.py` | `default_403_attempt_plan`, `height_locked_format_selectors`, park / archive / `should_keep_trying_for_target_height` | Touch the policy call site and the below-target archive rule. Keep park/delete/archive helpers |
| `utils/yt_dlp_js.py` | `ytdlp_cli_js_prefix` always adds `--plugin-dirs` and disables stock `youtubepot-wpc`. The same prefix is used by metadata, not only by downloads | Do not change the default. Download policy may pass an optional flag. Default callers stay as they are |
| `yt-dlp-plugins/wpc-headless/yt_dlp_plugins/extractor/getpot_wpc_headless.py` | `WPCHeadlessPTP`, preference 200, 10s WebPoClient wait, locator `window.top['havuokmhhs-0']?.bevasrs?.wpc` | Touch only if Phase 1 selects this provider |
| `scripts/start_bgutil_po_provider.ps1` | Starts Deno server for bgutil tag 1.3.1 on `127.0.0.1:4416`. Flask must not spawn it | Use as the operator start command. Do not auto-start from Flask |
| `scripts/check_ytdlp_wpc_headless.py` | Unit smoke for plugin layout and hidden-window flags. It does not mint a token | Keep green. It is not the 1080 gate |
| `scripts/check_ytdlp_format_retry.py` | Integrity tests for park / archive | Extend in Phase 2. Do not weaken Bug 2 tests |
| `scripts/check_ytdlp_runtime.py` | August provider runtime check | Reuse its health idea. Do not treat its 2026-08-19 FAIL as a permanent skip of a retest |
| `utils/quality_upgrade.py` | `find_downloaded_video`, `probe_height`, staging | Read `probe_height`. Do not change staging finalize |
| `services/job_types.py` | `effective_timeout_seconds` falls back to 3600 | Do not raise the timeout to hide a slow mint loop |
| `docs/features/DOWNLOAD_LADDER_INTEGRITY_PLAN.md` | A–C done. G hard gate FAIL on 2026-08-19. H–J not the live code | Predecessor. This plan does not replace A–C |

### 3.2 Tenant harvest (evidence of absence)

Harvest time: 2026-12-07T16:02:48Z. MCP `user-knowledge-base-kb` was up. `kb_whoami` person_id 7. `kb_repo_memory_catalog` lists 9 code projects (`coi_expiry`, `igo_scrapers`, `igotoffer`, `invoice`, `jira_meeting_automation`, `knowledge_base`, `prompt_manager`, `rlt`, `skystem_pilot`) and git-only `lazy-ai`. **No Youtube downloader repo.**

| Volume | Mode | What came back | Use |
|--------|------|----------------|-----|
| A `knowledge` semantic | 8 hits | knowledge ids 270, 474, 371, 249, 905, 836. Nearest titles are "youtube-to-kb-videos" and "video-review", which are Cursor commands for the knowledge base, not this downloader | Ignore as design input |
| B `ideas` semantic | 8 hits | ideas 341, 521, 455, 454, 504 (`knowledge_base`), 566 (`invoice` proxy). No downloader idea | Do not extend those ideas |
| C `code_directories` semantic | 8 hits | invoice `src/Service`, `src/DTO`, `src/Upload`; rpie queue. No path in this repo | Ignore |
| D `code_files` hybrid | 8 hits | invoice / knowledge-base files (`download_pat_nopv_pdfs.py`, `kb_ffmpeg.py`, Playwright upload). `fallback_applied` was set | Ignore |
| E `code_symbols` hybrid | 0 hits | `hybrid_returned_no_rows`, then OR-LIKE still empty for `default_403_attempt_plan` / `WPCHeadlessPTP` | Expected. Symbols are cited from disk in section 4 |
| F `jira` fts | 5 hits | `KBNPPTX-363`, `KBNPPTX-364`, `KBNPPTX-365`, `KBNPPTX-387` (tax / settlements) | False hits. No Jira key for this repo |
| G `dialogs` hybrid | 5 hits | dialog 2618 "Investigating and Fixing Failed YouTube Download Jobs" on `ph.elims.pp.ua:8000/jobs` (prior chat, not a spec); 777 and 781 are TaxProject KB video ingest; 6567 "Review Updated download change"; 778 YouTube conversion | 2618 is a neighbor incident only. It does not override this plan |

`kb_rules_index` returned company rules (`kb_search_order`, `kb_mcp_local_stdio_forbidden`, `jira_create_or_update_after_dev` for person 3 only). None of them attach this repo to Jira or to a tenant wiki. `project_memory` was not loaded: the catalog says it applies to `knowledge_base` architecture, not this tree.

Self-check:

- [x] knowledge searched
- [x] ideas searched
- [x] code_directories searched
- [x] code_files searched
- [x] code_symbols searched
- [x] at least three real code paths (disk; tenant code volumes do not contain this repo)
- [x] drill-down of the six code files in section 3.1 and section 4
- [x] jira and dialogs searched, and recorded as non-authoritative

### 3.3 Drill-down (pre-change snapshot, 2026-12-07T16:02:48Z)

This list is what the disk looked like before Phase 2. It is not the live worker. `build_cmd`, the six-client loop, and the fresh-chase last-resort unpark are gone. The live rule is **Current route**.

- `default_403_attempt_plan` in `utils/ytdlp_format_retry.py` still returns six steps: `web-default`, `android-no-cookie`, `ios-no-cookie`, `mweb`, `web-rotated`, `android-vr-no-cookie`.
- `height_locked_format_selectors` returns 1080 itags. At this snapshot the worker called `[:3]`, so each 403 spawned `137+140`, `137+251`, `299+140` as separate processes. `format_unavailable_fallback_selectors` could then add `22/best[ext=mp4]`, which is how format 18 was downloaded and parked. The worker no longer calls those loops.
- `should_keep_trying_for_target_height` returns true when probed height is under 1080 and attempts remain. That is why 360p was parked instead of accepted. At this snapshot the end of the loop called `unpark_best_below_target` plus `finish_success("last_resort")` and would archive that 360p. Job `#69117` had not reached that line yet on the second run. The fresh-chase unpark is gone. `archive_skip` may still unpark.
- `build_cmd`, later deleted, appended Chrome/121 `--user-agent` unless `YTDLP_ALIGN_UA_WITH_CLIENT` was true (default false). It appended `po_token=` when `YOUTUBE_PO_TOKEN` was set. It omitted `--download-archive` during the chase. That omission stayed. `assemble_bounded_argv` still does not pass `--download-archive`.
- `ytdlp_cli_js_prefix` always injects the local plugin dir and `youtubepot-wpc:browser_path=__disabled_use_wpc_headless__`. That disables the **stock** visible plugin. It does **not** disable `wpc-headless`. `wpc_headless_preference` returns 200, which the plugin comment says beats bgutil HTTP (130). A broken wpc provider therefore runs first on every client, including ones that do not need it, and each miss costs about 10 seconds.
- `get_webpo_client_path` looks up `window.top['havuokmhhs-0']?.bevasrs?.wpc` (copied from yt-dlp-getpot-wpc 1.1.2, comment in the file). On this machine that lookup hits the 10-second timeout. `is_available()` only checks that a Chrome path exists, so the provider still "is available" while every mint fails.
- August 2026 integrity plan Slice G: bgutil HTTP 1.3.1 could mint a token, but `mweb --list-formats` for `PaWnhOl4Uag` still returned `LOGIN_REQUIRED` / bot-check, and yt-dlp did not call `/get_pot` on those player requests. That FAIL is why H–J never replaced the ladder. At this snapshot the worker was still that ladder, plus wpc-headless. Port 4416 was not listening then. The ladder is no longer the worker.
- `scripts/check_ytdlp_wpc_headless.py` asserts preference 200, `headless=False`, and the disable flag. A future change to preference or to the CLI prefix must update this smoke test in the same phase. The test must stay a unit test. It must not launch Chrome.

## 4. Invariants

Marked 2026-12-07T20:40:37Z. This is not a second description of the six-client ladder. Item 4 is the `#69117` behavior before the worker change. The live cookie rule is **Current route**: plain first, then one cookie only if that step is blocked or the file is under 1080. Items 1–3, 6, and 10–12 still hold.

1. One playable library file is the success object. yt-dlp exit code 0 is not success. This was Bug 2 in the integrity plan and the code now has `accept_or_continue_after_success`, `resolve_archive_skip_action`, and `delete_parked_if_keepable_exists`. Do not regress them.
2. During the height chase, `--download-archive` stays omitted. `record_id_in_archive` runs only from the accept path.
3. `find_downloaded_video` hides `.below_target` so the next yt-dlp can write `[id].mp4`. Finalize must still be able to see parked files. Do not unlink parked files when the keepable file is missing.
4. Pre-change only. On `#69117`, public News downloads received an account cookie (`cookies15.txt`, then `cookies3.txt`) because `get_cookie_file(prefer_healthy=True)` ran for every non-android client. That is not the live route. See **Current route**.
5. Cookie health must not move to FAILING because of PO timeouts or media 403. `#69117` calls `record_cookie_outcome(..., success=False)` on retryable errors. Phase 2 stops that for PO / 403 / missing-provider outcomes.
6. `safe_quality_upgrade` writes to `QualityUpgradeStaging/<video_id>` and must not append the library `archive.txt`.
7. Job timeout stays 3600s (`Job.effective_timeout_seconds`). The fix is fewer processes and a provider that returns or fails in seconds, not a longer timeout.
8. Per-attempt subprocess cap today is `SINGLE_VIDEO_ATTEMPT_TIMEOUT_SECONDS = 1200`, then the job cap is 3600. A single attempt can still host many inner PO mints. The cap did not save `#69117`.
9. Flask does not reload Python on save. After Phase 2, the operator restarts from the header **Restart** button before Phase 3. Restart is how this process loads code. It is not the steady-state fix.
10. Channel sync and quick sync enqueue one `single_video_download` per video (`channel_sync_service.py` sets `JobType.SINGLE_VIDEO_DOWNLOAD`, `download_archive=True`, and the 1080 AVC chain). Those jobs use `_download_single_video`, so the process budget is per video. `PLAYLIST_DOWNLOAD` and `PLAYLIST_SYNC` do not. `execute_job` calls `_download_playlist`, which runs `download_playlist.py` once for the whole playlist (`YTDLP_PLAYLIST_CLIENT` defaults to `android`). That path is out of scope. Do not look for a per-item loop inside `_download_playlist`.
11. `extend_ytdlp_cli_cmd` / `ytdlp_cli_js_prefix` is a shared CLI prefix. Download is not its only caller. `build_single_video_metadata_cmd` in `utils/ytdlp_format_retry.py` and `scripts/extract_channel_metadata.py` call it too. A global removal of `--plugin-dirs` would change metadata extraction. Phase 2 must not do that. The bgutil winner omits the local plugin dir only on the library-download argv.
12. Cancel uses `job_queue_service.cancel_job` → `kill_job_processes` → `taskkill /T /F` on PIDs registered by `run_logged_command`. That kills yt-dlp and descendants that stay in the tree. A Chrome process that nodriver has detached is not in that list. The operator closes a leftover window. Do not add a process supervisor in this plan.

## 5. Options and skins

Shared core, all skins: Slices A–C, `probe_height`, Windows filenames, no static PO token, no forced Chrome/121 UA on the new route, no cookie-health write on PO failure, temp-dir proof before any worker edit.

Swap point: one policy object used by `_download_single_video` for `library_ingest`. The object names provider, player client, whether cookies are attached, the single format selector, and the fallback budget (0 or 1 extra process). Changing skin replaces that object. It does not rewrite parking or archive.

### Skin A — Prove one provider, then bind it (default)

Phase 1 runs outside the worker and outside the library folder. Candidates run in order and **stop at the first one** that lists a real video format at height >= 1080 and downloads a file `probe_height` measures at >= 1080.

1. **bgutil HTTP, current yt-dlp binary, client `mweb`, no local `wpc-headless` on `--plugin-dirs`.** Operator starts `scripts/start_bgutil_po_provider.ps1` so `http://127.0.0.1:4416/ping` answers. This is a retest of the 2026-08-19 gate, which failed. Failure here is a recorded result, not a surprise.
2. **Same shape after one explicit yt-dlp upgrade**, only if candidate 1 fails, and only after the operator agrees that PATH `yt-dlp.exe` (the one the worker uses, Python 3.11, not a random venv) will change for the next job even before a Flask restart. Pin the version the gate actually installed. Do not write "latest" into the plan after the fact without the version string.
3. **`wpc-headless` only if a single mint returns a token and the same process downloads >= 1080.** One minimized off-screen Chrome is allowed for this candidate. If the first `Could not find WebPoClient` happens, the candidate is FAIL. Do not sit in the 10-second loop for every format.

The winner is the only provider the worker enables. If the winner is bgutil, the worker must not load `wpc-headless` (preference 200 would still steal the request). If the winner is wpc, the first WebPoClient miss in a job marks the provider down for the rest of that job.

If all three candidates fail, status of the implementation becomes `BLOCKED`. Do not fall through to Skin B or Skin C inside the same phase.

Why this is the default: the integrity plan already chose an automatic GVS provider and a two-process cap. `#69117` shows the opposite is what is running. Skin A finishes that decision with a fresh gate, instead of adding a third architecture.

### Skin B — Keep the six-client ladder, only refresh yt-dlp and cookies

Rejected as default. `#69117` already used yt-dlp `2026.07.04`, Deno, and two different cookie jars. The hour was spent inside PO mint timeouts and extra itag processes. A newer binary might be necessary (candidate 2 of Skin A) but it is not a strategy. The SABR roadmap's extra clients are the ladder we are removing.

### Skin C — A non-web client that returns 1080 without any PO provider

Allowed only as a **recorded result of the same Phase 1 gate**, not as a parallel implementation. Add one candidate after the three provider candidates: `android` with the job's format chain, no cookies, one process, temp dir. On `#69117`, android's successful file was format 18 at 360p, and 137 was "not available" or 403. If the gate still cannot show height >= 1080, Skin C is not selected.

If, and only if, that single process probes >= 1080, the policy object may name `android` / no cookie / no PO provider as the winner. That is still one route plus at most one fallback, not `default_403_attempt_plan`.

### Switch and rollback

Superseded 2026-12-07T19:23:44Z by **Current route**. The bullets below are the Phase 2 design. They are not instructions.

- Switch: replace the policy object's provider and client with another candidate that already passed the gate. Re-run Phase 3 on one video. Do not edit archive rules to switch.
- Historical kill switch: `YTDLP_DOWNLOAD_POLICY=gvs_bounded` or `legacy_ladder`. Phase 5 removed that switch. `download_policy_name` ignores `legacy_ladder`.
- Historical provider rollback: stop bgutil and fail with `po_provider_unavailable`. The winning route does not do that. A closed port 4416 still runs the plain command.

## 6. Recommended architecture

One download policy for `library_ingest`, implemented as a small module `utils/ytdlp_download_policy.py` (the name already used in the integrity plan). It does not own HTTP, files, or the queue. It returns a plan: provider id, health check, argv fragments, format selector, fallback count max 1, cookie rule, and the outcome rule for below-target.

`playlist_download_worker._download_single_video` asks the policy for the plan and runs it. It keeps outcome classification in `utils/ytdlp_format_retry.py`.

### Failure classes (do not mix them)

| Class | How we know | Next action |
|-------|-------------|-------------|
| `po_provider_unavailable` | Health check fails before yt-dlp (bgutil ping fail, or wpc not selected / Chrome missing) | Superseded. A closed port does not skip yt-dlp. See Current route. Do not record a cookie failure |
| `po_token_failed` | Mint returned `Could not find WebPoClient` or `/get_pot` error | Escalate to the next automatic step. Do not start an itag loop. Do not record a cookie failure |
| `media_403` | HTTP 403 on media bytes | Escalate to the next automatic step (cookie, then plugin). Do not record a cookie failure |
| `below_target` | `probe_height` < 1080 | Park the file and escalate while a step remains. Do **not** call `record_id_in_archive`. Do **not** `finish_success`. If no step remains, the job fails. The log line includes the parked path and the probed height |
| `bot_check` | Existing "sign in to confirm you're not a bot" markers | Escalate to the next automatic step. Not a cookie failure when cookies were not used |
| `permanent` | private / unavailable / copyright, via `is_permanent_download_error` | Stop. Leave parked files in place |
| `downloaded` | New playable non-parked file, height >= 1080 | `finish_success`: archive append, then `delete_parked_if_keepable_exists` |

`below_target` is terminal for a fresh chase. A probed height under 1080 must not call `finish_success` at all, including the default `finish_success()` with outcome `"accept"`. It must not call `unpark_best_below_target`. The file stays named `.below_target`. The job fails. `record_id_in_archive` is not called. The log line is `below_target parked <path> height=<n> target=1080 archive=not_written`.

Why the default outcome matters: `should_keep_trying_for_target_height` returns false when `attempts_remaining` is 0 (`utils/ytdlp_format_retry.py`, locked by `scripts/check_ytdlp_format_retry.py`). `accept_or_continue_after_success` then prints success and calls `finish_success()` with no argument (`playlist_download_worker.py`). A one-process budget makes that the path for a 360p exit 0. The chase tail also calls `unpark_best_below_target` and then `finish_success("last_resort")`. Both exits are forbidden for a fresh under-1080 file. Do not change `should_keep_trying_for_target_height` globally. `safe_quality_upgrade` still uses it. Forbidding only the string `"last_resort"` is not enough.

`archive_skip` is a different class and stays on the Slice A–C path. If `archive.txt` already contains the id and the only file is parked, `resolve_archive_skip_action` may still unpark and `finish_success("last_resort")` so the file is not deleted. That path is for a historical archive line. It is not how a new under-1080 download becomes success. Do not remove it while "fixing" the chase.

### Process budget

Superseded in part 2026-12-07T19:23:44Z by **Current route**. The budget is three automatic steps, not one process and not a zero fallback. What stays:

One `-f` chain. No `try_height_locked_formats` loop. No `format_unavailable_fallback_selectors` loop. The chain is the channel-sync selector already passed by `channel_sync_service.py`: `bestvideo[ext=mp4][vcodec*=avc1][height>=2160]+bestaudio[ext=m4a]/bestvideo[ext=mp4][vcodec*=avc1][height>=1440]+bestaudio[ext=m4a]/bestvideo[ext=mp4][vcodec*=avc1][height>=1080]+bestaudio[ext=m4a]/137+140/bestvideo[height>=1080]+bestaudio`. It has no bare `best` and no `22`. If `format_selector` is missing, empty, or exactly `best` (the worker default in `execute_job`, and the Jobs form default), replace it with that chain. Do not call `max_quality_format_selector` on this path. That helper ends in `/best`, and `controllers/api/metadata_api.py` plus safe quality upgrade already use it. Do not edit the helper. Do not append the `height<=1080` tail from `height_locked_format_selectors`.

`extract_audio` uses the same argv helper and does not enter the height chase.

`safe_quality_upgrade` uses the same route. The sentence that left it on the six-client ladder is superseded. Staging finalize still runs only after accept.

### Request identity

On `gvs_bounded`: do not pass `--user-agent`. Do not pass a custom Referer. Do not pass `po_token=` from `YOUTUBE_PO_TOKEN`. Do not force `player_client=`. The first step still has no cookie. Superseded 2026-12-07T17:52:31Z, restated in **Current route**: if that step is blocked or the file is under 1080, the next step passes one healthy cookie, and the third step adds the plugin dir. Do not invent a login flag. Do not record a cookie failure for 403, SABR, or a PO-token miss.

### Where things live

| Concern | Home |
|---------|------|
| Policy plan | `utils/ytdlp_download_policy.py` (new) |
| Outcome, park, archive | `utils/ytdlp_format_retry.py` (existing) |
| Worker loop | `services/job_workers/playlist_download_worker.py` |
| CLI prefix / which plugin dir loads | Download argv inside `_download_single_video` only. `ytdlp_cli_js_prefix()` default stays for metadata and `scripts/extract_channel_metadata.py` |
| wpc mint behavior | local plugin, only if it wins the gate |
| bgutil process | operator shell via `scripts/start_bgutil_po_provider.ps1`, loopback only |
| Gate evidence | `scripts/check_ytdlp_1080_gate.py` (new in Phase 1) writing a short result the operator pastes into the progress file |
| Queue, DB schema | unchanged. No migration |

This is the integrity plan's Slice H, narrowed by the `#69117` evidence. It is not a new downloader.

## 7. Phased implementation

Human gate after every phase. The agent stops, writes a short plain-language summary (what changed, what was verified, what the plan/progress now say, risks), and asks: "Можно продолжать, или есть уточнения / пожелания / вопросы?" The next phase does not start without an explicit yes. Update this plan and the progress file at every gate. Code, commits, and these files stay English. Chat with the operator stays Russian.

Suggested commit boundary: one commit after Phase 2 tests pass, and only if the operator asks. Phase 1 may be a separate commit of the gate script plus the progress-file evidence, again only if the operator asks. Do not commit a failed gate as if it were a worker fix.

### Phase 0 — Stop the live amplification

Goal: `#69117` is not minting, and the only playable copy of `S9NX1iS0Bm0` is not deleted.

Touched paths: none in git. No cancel call was made.

Outcome at 2026-12-07T17:07:16Z:

1. Operator yes for this phase arrived as prompt #2 at about 17:05Z. By then the job was already finished.
2. `job.log` line: `Job 69117 COMPLETED at 2026-12-07T16:13:05.019553Z`. Status is not `RUNNING`. Cancel was not sent.
3. The ladder exhausted and took the old last-resort path. `stdout.log` near the end: `1080p not reached; installing last parked file ...[S9NX1iS0Bm0].mp4 as last resort` and `final_height=360 outcome=last_resort`. Clients listed: `web,android,ios,mweb,web,android_vr`.
4. The three `.below_target*.mp4` files are gone. The bytes were unparked into the normal library name. One file remains: `D:\music\Youtube\Playlists\News\Channel-STERNENKO\...\ [S9NX1iS0Bm0].mp4`, 47,151,786 bytes. That is the 360p copy, not a new 1080p download. Its write time is 2026-12-07 03:05 local, from the earlier park, because the rename kept the original timestamp.
5. `archive.txt` in that folder now contains `youtube S9NX1iS0Bm0` (line 527). The database scan logged success, so the library row points at this 360p file.
6. The video was not enqueued again. The 360p file was not deleted. The archive line was not removed. Doing either now would either lose the only copy or start another download before a provider exists.

Phase 3 consequence, recorded now so it is not a surprise: before a worker retry, move this 360p aside (do not delete it) and remove that one archive line. Otherwise yt-dlp archive-skips and `find_downloaded_video` treats the 360p name as the keepable file. Phase 1 still downloads only into `D:\music\Youtube\Playlists\_gate_1080\S9NX1iS0Bm0\` and does not touch this library file.

Verification: job is `COMPLETED`, not `RUNNING`. No new `.below_target` file. Library file size matches the old parked size.

Human gate: yes before Phase 1. The job is no longer running, so it will not fight the gate for the same process. The gate must still use the temp folder.

Rollback: none. There is nothing to cancel. Do not undo the 360p install in this phase.

Kind: observation. No commit. No code.

### Phase 1 — CLI gate, no worker edit

Goal: name a winner, or set the implementation `BLOCKED`.

Touched paths:

- New `scripts/check_ytdlp_1080_gate.py`
- Progress file, with the pasted gate log
- Do not edit `playlist_download_worker.py` in this phase

Steps:

1. Download directory is a new temp folder, not `News/Channel-STERNENKO`. Example: `D:\music\Youtube\Playlists\_gate_1080\S9NX1iS0Bm0\`. Delete that temp folder after the height is recorded. Never write `archive.txt` there into the library folder.
2. The gate script builds argv itself. It must not call `ytdlp_cli_js_prefix()` for the bgutil candidates, or wpc-headless will load at preference 200 and invalidate the test.
3. Candidate 1: start bgutil with `scripts/start_bgutil_po_provider.ps1`. Require `GET http://127.0.0.1:4416/ping`. Run `yt-dlp -v` and record the `PO Token Providers` line. Then one `--list-formats` and, only if a video format with height >= 1080 is listed, one download of `https://www.youtube.com/watch?v=S9NX1iS0Bm0` with `-f` the 1080 AVC chain, `--extractor-args youtube:player_client=mweb`, no `--cookies`, no `--user-agent`, no `--plugin-dirs` pointing at `yt-dlp-plugins`.
4. Probe with the existing `probe_height`. Pass only if height >= 1080.
5. If candidate 1 fails, stop and ask the operator before any `pip install -U yt-dlp`. Candidate 2 is that upgrade plus the same command. Record `yt-dlp --version` before and after.
6. Candidate 3 only if 1 and 2 fail: one wpc-headless process, plugin dir set, stock wpc still disabled, one download. First WebPoClient miss is a fail. Do not loop formats.
7. Optional Skin C probe, one android process, only after the provider candidates fail, and only to record whether 1080 is possible without PO. It does not become the winner unless height >= 1080.
8. Write the winner, version strings, provider line, selected format, and probed height into the progress file.

Verification:

- Positive: one temp mp4 with probed height >= 1080, or an explicit BLOCKED entry.
- Negative: library folder file count for `S9NX1iS0Bm0` is unchanged.
- Negative: the gate log for a bgutil candidate does not contain `youtubepot-wpc` or `wpc-headless`.

Human gate: the operator accepts the winner (or accepts BLOCKED) before Phase 2.

Rollback: stop bgutil. Delete only the temp gate folder. PATH yt-dlp, if candidate 2 changed it, is called out in the gate note so the operator can reinstall the previous version (`2026.07.04` was the binary observed on `#69117`).

Kind: new script plus a local provider process. No Flask deploy. No queue mutation.

Candidate 1 result, 2026-12-07T17:14:34Z. Not a winner. Not BLOCKED yet, because candidates 2 and 3 have not run.

- bgutil HTTP 1.3.1 was started with `scripts/start_bgutil_po_provider.ps1` and answered `GET http://127.0.0.1:4416/ping` (`version` 1.3.1). Leave that process up until the operator says to stop it.
- PATH `yt-dlp` is `2026.07.04` (`stable@2026.07.04`, commit `997fa1408`). Deno `2.8.3`. `yt-dlp-ejs` `0.8.0`. No upgrade was installed.
- `scripts/check_ytdlp_1080_gate.py` built its own argv. The command lines do not contain `--plugin-dirs`, `youtubepot-wpc`, `wpc-headless`, `--cookies`, or `--user-agent`.
- Library snapshot before and after was the same one file, 47,151,786 bytes. No new `.below_target`.
- Forced `player_client=mweb` plus the 1080 chain listed only storyboards (`sb0`–`sb3`). yt-dlp said only images are available. Deno failed the `n` challenge: `a.addOnDisposeCallback is not a function` on player `4478f82b`. mweb then skipped HTTPS formats as SABR-only. This is not the 2026-08-19 `LOGIN_REQUIRED` result. The player JS has moved, and this yt-dlp/ejs pair cannot solve it.
- The same binary, without forcing `mweb`, printed `Downloading 1 format(s): 399+251` during `--skip-download`. That was not a download and not a probed height. It only says the default client saw a real format pair while mweb did not.
- Pip still loads stock `wpc-1.1.2` from `site-packages\yt_dlp_plugins`. That is not the local `wpc-headless` plugin. This run minted with `bgutil:http`, not with wpc.

Candidate 2 result, 2026-12-07T17:26:09Z. The operator agreed to install the current yt-dlp before another old-binary download.

- Installed `yt-dlp[default]==2026.12.6`. That also installed `yt-dlp-ejs==0.9.0` and raised `certifi` to `2026.11.20`. `oci-cli` still wants `certifi<2026`; that conflict was reported by pip and was not reverted, because 2026.12.6 requires `certifi>=2026.10.19`.
- `requirements.txt` lower bound is now `yt-dlp[default]>=2026.12.6`. Rollback of the downloader is `python -m pip install -U "yt-dlp[default]==2026.7.4"`. That also rolls back the n-challenge fix.
- Forced `mweb` on 2026.12.6 still listed only storyboards plus format 18 (360p). SABR skipped the mweb HTTPS formats. mweb is not the winner.
- The same binary, with no player-client force, listed real 1080p formats: `137` avc1 1920x1080 https, plus `399` and `248`. Deno solved the JS challenge with solver scripts `v0.9.0`.
- One temp download, no cookies, no `--user-agent`, no `--plugin-dirs`, format chain `bestvideo[ext=mp4][vcodec*=avc1][height>=1080]+bestaudio[ext=m4a]/137+140`, wrote `D:\music\Youtube\Playlists\_gate_1080\S9NX1iS0Bm0\...[S9NX1iS0Bm0].mp4`. Selected `137+140-4`. Size 183,355,177 bytes. `probe_height` = 1080.
- That command log does not show a bgutil mint. The n-challenge solver was what unblocked format 137. bgutil stayed running and is still not proven necessary for this file.
- Separately, job `#69099` was restarted at 2026-12-07T17:20:26Z by something other than this phase (this phase did not call the jobs API). It used the new yt-dlp inside the old ladder and finished at 2026-12-07T17:24:39Z with `final_height=1080 outcome=accept`. The library file is now `...[S9NX1iS0Bm0].mp4`, 184,915,990 bytes, height 1080. The `.below_target` names are gone.

Gate winner for this video: yt-dlp 2026.12.6, ejs 0.9.0, Deno, no forced `mweb`, one format chain that can resolve to `137+140`. Phase 2 is not started. It still has to stop the six-client loop and stop treating a 360p file as success. The file in the library is already 1080p, so Phase 3 for this id is not a fresh download unless a later check shows the library file was replaced again.

### Phase 2 — Bind the winner

Goal: `library_ingest` uses the gate winner, max two yt-dlp processes, and does not archive a below-target file.

Touched paths:

- `utils/ytdlp_download_policy.py` (new)
- `services/job_workers/playlist_download_worker.py` (`_download_single_video` only)
- `utils/yt_dlp_js.py` only if an optional argument is added whose default is today's prefix. Do not change the default return value
- `utils/ytdlp_format_retry.py` only if the below-target accept path needs a shared helper
- `scripts/check_ytdlp_format_retry.py`
- `scripts/check_ytdlp_wpc_headless.py` if the prefix assertion changes
- New `scripts/check_ytdlp_download_policy.py`

Steps. Historical draft from 2026-12-07T17:44:58Z. **Current route** supersedes steps 1, 2, 7, and 9, the "at most two commands" test, the "zero commands when the provider is down" test, the "legacy_ladder still returns six steps" test, and the rollback line below. Do not follow those as the live rule.

1. Policy default `YTDLP_DOWNLOAD_POLICY=gvs_bounded` describes the Phase 1 winner. `legacy_ladder` keeps today's function for rollback until Phase 5.
2. Health check short-circuits to `po_provider_unavailable` with zero yt-dlp calls.
3. Remove, for `gvs_bounded` only, the calls to `try_height_locked_formats` and the `format_unavailable_fallback_selectors` loop.
4. On a fresh file whose probed height is under 1080, park it and return failure. Do not call `finish_success` with any outcome, including the default `"accept"`. Do not call `unpark_best_below_target` on that chase. Do not call `record_id_in_archive`. The parked name must still be on disk. Leave the existing `archive_skip` action `"unpark"` → `finish_success("last_resort")` branch in place only when the id is already in `archive.txt`. Do not change `should_keep_trying_for_target_height` globally.
5. Do not call `record_cookie_outcome(..., success=False)` for `po_provider_unavailable`, `po_token_failed`, or `media_403`.
6. Do not pass `--user-agent` or `YOUTUBE_PO_TOKEN` on this policy.
7. Do not pass `--cookies`. No login-required job field exists, so this is unconditional on `gvs_bounded`.
8. If the winner is wpc, cache a first mint failure on the provider instance so later contexts in the same download process do not each wait 10 seconds. If the winner is bgutil, the download argv must not include `--plugin-dirs` for `yt-dlp-plugins` (strip it after `extend_ytdlp_cli_cmd`, or pass an optional argument that defaults to the current prefix). `build_single_video_metadata_cmd` and `scripts/extract_channel_metadata.py` keep calling the default prefix. `scripts/check_ytdlp_wpc_headless.py` keeps asserting that default.
9. Leave `extract_audio` and `safe_quality_upgrade` on their current paths.

Verification / tests (run, do not only name):

- Existing Bug 2 tests in `scripts/check_ytdlp_format_retry.py` stay green: archive skip plus parked file unparks and is not deleted; `finish_success` with only a parked file does not unlink it; a real `[id].mp4` may delete parked leftovers; chase commands omit `--download-archive`.
- New: policy for a public 1080 job builds at most two command lists, neither contains `--user-agent`, `po_token=`, or `--cookies`.
- New: health-check failure builds zero commands.
- New: probed height 360, both when attempts remain and when attempts are exhausted, does not call `finish_success` and does not call `record_id_in_archive` under `gvs_bounded`. The `.below_target` name is still on disk.
- New: `po_token_failed` is classified from combined stdout and stderr. `Could not find WebPoClient` on stdout alone is enough. It is not a cookie failure. Job `#69117` left `stderr.log` empty.
- New: `legacy_ladder` still returns six client steps, so rollback is real.
- `python scripts/check_ytdlp_wpc_headless.py` and `python scripts/check_ytdlp_format_retry.py` and `python scripts/check_ytdlp_download_policy.py`.

Human gate: tests passed, worker file diff reviewed, Flask not yet required to prove tests.

Rollback: set `YTDLP_DOWNLOAD_POLICY=legacy_ladder` and restart Flask from the header button. A–C helpers stay. Do not delete parked files as part of rollback.

Kind: code. Deploy = Flask Restart, and that restart belongs at the start of Phase 3, not in the middle of editing.

Phase 2 result, 2026-12-07T17:44:58Z. Snapshot only. The one-process, no-cookie, and six-client rollback sentences in this list were superseded by the 17:52:31Z escalation and by **Current route**.

- `utils/ytdlp_download_policy.py` is the one-process route. Default `YTDLP_DOWNLOAD_POLICY` is `gvs_bounded`. `legacy_ladder` still returns the six client steps. `YTDLP_RETRY_LADDER` does not reopen the itag loop on `gvs_bounded`.
- The pre-gate sentence "fail with zero yt-dlp calls when bgutil is down" is superseded. The winning command did not mint a PO token. A closed port 4416 still builds the one command. `blocks_when_po_provider_down()` returns false on purpose.
- For ordinary video downloads the worker now runs that one command: no forced client, no `--cookies`, no `--user-agent`, no `--plugin-dirs`, no per-itag loop. A probed height under 1080 is parked and the job fails. It does not call `finish_success` and it does not unpark at the end. `archive_skip` unpark stays on the legacy path only, because the bounded path returns before that tail.
- `extract_audio` and `safe_quality_upgrade` still use the previous ladder.
- `po_token_failed` is read from stdout and stderr together and does not mark the cookie unhealthy.
- Checks run and passed: `scripts/check_ytdlp_download_policy.py`, `scripts/check_ytdlp_format_retry.py`, `scripts/check_ytdlp_wpc_headless.py`.
- The bgutil terminal started for the gate was stopped at the operator's request. Port 4416 was closed afterward.
- Flask has not been restarted. The running server still has the old worker until the header Restart button. Phase 3 has not started.

Automatic escalation, 2026-12-07T17:52:31Z. The operator rejected a design that only works with no cookies until a person flips a mode. `gvs_bounded` now has three steps in one job, and it stops at the first file whose height is at least 1080:

1. `plain` — no cookie, no plugin dir. This is the command that saved format 137.
2. `cookie` — same command plus one healthy cookie, only if step 1 hit a bot-check, 403, SABR, a PO-token failure, or a file under 1080.
3. `hardened` — same cookie plus the local plugin dir, so a PO provider can mint. Still no forced `mweb`, no user-agent, no static token, and no per-itag loop.

A private or removed video does not escalate. There is no mode switch for the operator when YouTube gets stricter. Superseded 2026-12-07T19:23:44Z: `legacy_ladder` is not a rollback. `download_policy_name` ignores it. If no cookie file exists, step 2 is skipped and the hardened step runs without a cookie.

### Phase 3 — One live video through the worker

Goal: `#69117`'s video becomes a real 1080p library file via the queue, or the job fails cleanly without a 60-minute mint loop.

Touched paths: no new design. Runtime plus the progress file. Worker code only if Phase 3 exposes a bug, and that bug fix returns to Phase 2's test list before another live try.

Steps:

1. Operator restarts Flask with the header **Restart** button.
2. Confirm the winning provider is healthy (ping, or the wpc condition the gate used).
3. Enqueue one `single_video_download` for `https://www.youtube.com/watch?v=S9NX1iS0Bm0`, `target_folder` `News/Channel-STERNENKO`, `video_id` `S9NX1iS0Bm0`, `skip_full_scan` true, `download_archive` true, and `format_selector` set to the channel-sync 1080 chain in section 6. Do not rely on the worker default `best` (`execute_job` uses `job.job_data.get('format_selector', 'best')`, and the Jobs form default is `best`). `finish_success` writes `archive.txt` only when `download_archive` is true. Without that flag the Phase 3 archive check fails even if the file is 1080p. Do not set `ignore_archive` unless `archive.txt` already contains the id (it should not, if Phase 2 never archived the 360p and the first run failed before `finish_success`). If the id is already in `archive.txt`, remove that one line first and record the edit in the progress file.
4. Watch the job log. Pass requires all of:
   - probed height >= 1080
   - file name contains `[S9NX1iS0Bm0].mp4` and is not `.below_target`
   - `archive.txt` has one `youtube S9NX1iS0Bm0` line
   - the three old parked files are gone only because a keepable file exists
   - yt-dlp process count for this video is 1 or 2
   - the job does not run for most of an hour
   - no cookie jar is marked failed solely because of this run
5. Open the News playlist in the browser and confirm the Ukrainian title is listed and the file plays. Use the app's existing host (`ph.elims.pp.ua:8000` if that is the server the operator is watching). Hard-refresh after the Flask restart.

Negative: if the provider is stopped on purpose before enqueue, the job fails in well under a minute with `po_provider_unavailable` and the parked files, if restored for the test, are still there. Do not leave the provider stopped after that negative check.

Human gate: operator watches the file and the playlist page.

Rollback: superseded 2026-12-07T19:37:29Z by **Current route**. `legacy_ladder` plus Restart is not a rollback. `download_policy_name` ignores that name. If a bad 1080 file was archived, remove that one archive line and move the bad file aside. Do not mass-edit `archive.txt`.

Kind: production-like local run. No schema change.

### Phase 4 — Historical recovery, one video at a time

Goal: only after Phase 3 passes, recover the integrity-plan orphans in the order that plan already fixed: `PaWnhOl4Uag`, then `p2J13lyaPbc`, then `iHt8pZTR6_c`, then the six failures. One video per human gate.

Do not start Phase 4 in the same breath as Phase 3. The first implementation dialog stops after Phase 3 unless the operator says to continue.

Kind: queue operations. No new code unless a video shows a new failure class.

### Phase 5 — Remove the legacy ladder flag

Done 2026-12-07T19:07:04Z. `download_policy_name` ignores a legacy name. `_download_single_video` builds commands only through `assemble_bounded_argv`. The unreachable six-client body, `build_cmd`, and the fresh-chase last-resort unpark are deleted. `default_403_attempt_plan` stays in `utils/ytdlp_format_retry.py` for `scripts/check_ytdlp_format_retry.py`.

Goal that this phase closed: delete the `legacy_ladder` branch and stop calling `default_403_attempt_plan` from `_download_single_video`.

Kind: code deletion.

## 8. Data, migrations, compatibility

- No database migration. No new table. No feature flag in SQLite.
- Superseded 2026-12-07T19:23:44Z: `YTDLP_DOWNLOAD_POLICY` is not a switch. `download_policy_name` ignores it and always returns `gvs_bounded`. `YTDLP_RETRY_LADDER` and `YTDLP_MAX_ATTEMPTS` must not turn the itag loop back on. The module docstring says so.
- Parked files from `#69117` are user data. Phase 0 and Phase 1 do not delete them. Phase 3 may delete them only through the existing `delete_parked_if_keepable_exists` after a real 1080 file is in place.
- Archive compatibility: a missing line means the next sync may download again. A duplicate line is harmless. A line written for a 360p file is harmful. Phase 2's job is to stop writing that line.
- Cookie files on disk are not rewritten.
- Dual-read: not applicable. One process reads the policy at the start of `_download_single_video`.

## 9. Verification strategy and definition of done

Local, before any live job:

- The three Python check scripts in Phase 2 exit 0.
- Superseded: a dry build with the PO provider down used to return no argv. Current route: a closed port still builds the plain command.
- A dry build with a fake 360p probe does not include an archive write.

One live proof (Phase 3), definition of done for this plan's implementation:

- `S9NX1iS0Bm0` library file probes at height >= 1080.
- One archive line, readable Ukrainian filename, playlist page shows it, file plays.
- A plain success is one yt-dlp process. The cap is three automatic steps, not a page of `403 fallback #`.
- Superseded: the provider-down negative check does not fail fast. The plain command still runs.
- Superseded: `safe_quality_upgrade` now uses the same bounded route. The check that it stayed on the six-client ladder is no longer the rule.
- Progress file has a DateTime line for each phase gate.

Not done:

- A live YouTube refusal that actually runs the cookie step and then the plugin step. The policy check covers that classification. No live blocked video has been seen.
- Jobs UI "Worker: Not assigned" label. That remains a non-goal.

## 10. Risks, open questions, decision log

### Risks

1. Candidate 1 can fail the same way it failed on 2026-08-19 (`LOGIN_REQUIRED` before any GVS token). The plan treats that as a gate result. It does not authorize the old ladder when that happens.
2. Candidate 2 changes the yt-dlp binary the whole app uses. A bad upgrade breaks every job, not just this video. That is why it needs its own yes.
3. wpc-headless launches a real Chrome (`headless=False`, minimized, off-screen). A stuck nodriver process can outlive the job. Phase 3's cancel path must still be the Jobs cancel, which today kills the subprocess tree the worker started. If Chrome is orphaned, the operator closes it. Do not add a process supervisor in this plan.
4. Refusing to archive 360p means the UI shows a failed job even though 45 MB sits in `.below_target`. The log line in section 6 is the mitigation. Do not "fix" that by calling `finish_success`.
5. Account-cookie use on public videos can rotate jars and poison `_health.json`. The new route avoids cookies for this public video. Do not re-export jars because this job failed.
6. `--windows-filenames` and a long Ukrainian title can approach MAX_PATH. The existing template stays. This plan does not change it.

### Open questions

None that block review. Defaults are already in Skin A and Phase 1.

Deferred, not open:

- Jobs UI worker label and mixed Flask lines in `stdout.log`. Owner: not this plan.
- Live observation of the cookie step and the plugin step. Owner: the next real 403. No code change.

### Decision log

- 2026-12-07T16:02:48Z — **Local memory, not tenant KB or Jira.** This repo is absent from `kb_repo_memory_catalog`. Harvest A–G was run and the hits are other products. Canonical links are the markdown files and the canvas in section 0. Supersedes any habit of writing a KB card or a Jira key for this downloader.
- 2026-12-07T16:02:48Z — **Skin A is the default.** Finish the integrity plan's provider-and-budget decision. Do not grow `default_403_attempt_plan`. Skin B is rejected. Skin C exists only as a gate measurement.
- 2026-12-07T16:02:48Z — **1080 is the accept rule for a fresh chase.** A new 360p file is parked and the job fails. That chase does not call `finish_success("last_resort")` and does not write `archive.txt`. Reason: archiving it blocks the next 1080 attempt, and the operator asked for 1080. An id that is already in `archive.txt` still follows the Slice A archive-skip unpark (round 2, 2026-12-07T16:07:12Z).
- 2026-12-07T16:02:48Z — **Gate argv is not the worker prefix.** `ytdlp_cli_js_prefix()` would load wpc-headless at preference 200 and hide whether bgutil works.
- 2026-12-07T16:02:48Z — **No yt-dlp upgrade inside candidate 1.** Upgrade is candidate 2 and needs an explicit yes because it changes PATH `yt-dlp.exe` for every job.
- 2026-12-07T16:02:48Z — **Self-review round 1.** See section 13. Drafting findings were fixed in the first written revision.
- 2026-12-07T16:07:12Z — **Self-review round 2.** Read-back found one HIGH: a blanket ban on `finish_success("last_resort")` would remove the Slice A archive-skip unpark. The plan now keeps that branch and only refuses last-resort success for a fresh under-1080 chase.
- 2026-12-07T16:12:20Z — **Lead review, prompt #5, before the independent critic.** Status moves from `DRAFT READY FOR REVIEW` to `REVIEW IN PROGRESS`. Confirmed on disk: `finish_success` calls `record_id_in_archive` when `download_archive` is true, including `outcome="last_resort"`, because `find_keepable_or_parked_video` unparks first. Confirmed hidden callers of `extend_ytdlp_cli_cmd`: `build_single_video_metadata_cmd` and `scripts/extract_channel_metadata.py`. The bgutil winner therefore strips `--plugin-dirs` only on the library-download argv. Phase 3 enqueue must set `download_archive` true. Cancel path is `cancel_job` → `kill_job_processes` → `taskkill /T /F` on registered PIDs. Operator override restated: no Jira project and no tenant KB rows for this repo; local plan, progress, and canvas stay the record. `kb_wiki_overview(project_key='knowledge_base')` is the wrong project and was not used as design input.
- 2026-12-07T16:40:17Z — **Critic round 1 fixes.** Independent critic `grok-4.7-xhigh` returned `CHANGES REQUIRED` (0 CRITICAL, 2 HIGH, 2 MEDIUM, 2 LOW). All six findings accepted. Fresh under-1080 no longer stops at forbidding only `finish_success("last_resort")`. The selector for `gvs_bounded` is the channel-sync 1080 chain, not `best` and not `max_quality_format_selector`. Playlist downloads stay out of scope. `below_target` does not start a second process. Cookie and PO-log rules tightened. Supersedes any sentence that treated a playlist job as `_download_single_video`, or that used `max_quality_format_selector(1080)` as the empty-selector fallback.

## 11. Progress log

- 2026-12-07T16:02:48Z — Plan created from job `#69117` / `S9NX1iS0Bm0`, the integrity plan's failed Slice G, and a tenant harvest that confirmed this repo has no KB project and no Jira key. No code, no commit, no job cancel (cancel is Phase 0, operator).
- 2026-12-07T16:07:12Z — Self-review round 2 corrected the last-resort versus archive-skip split.
- 2026-12-07T16:12:20Z — Plan review (lead, prompt #5). Status `REVIEW IN PROGRESS`. Shared CLI prefix is not a download-only switch.
- 2026-12-07T16:40:17Z — Critic round 1, `grok-4.7-xhigh`, agent `5345196f-646a-4b75-b7d5-569330996aa6`, verdict `CHANGES REQUIRED`, CRITICAL 0, HIGH 2, MEDIUM 2, LOW 2. Both HIGH and both MEDIUM and both LOW were confirmed on disk and written into sections 4, 6, and 7.
- 2026-12-07T16:42:58Z — Confirmation review, same critic, verdict `APPROVE WITH DEFERRED`, CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0. Status is `REVIEWED / READY FOR LOCAL WORK`. Phase 0 still waits for an explicit operator yes. Deferred work is Phase 4, Phase 5, and the Jobs UI label already named in the plan.
- 2026-12-07T17:07:16Z — Phase 0 done. Job already COMPLETED at 16:13:05Z as 360p last resort and archived. Library file kept. No commit.
- 2026-12-07T17:14:34Z — Phase 1 candidate 1 (bgutil + mweb) failed: storyboards only, n-challenge error. No winner. No yt-dlp upgrade. No commit.
- 2026-12-07T17:26:09Z — Phase 1 gate passed after installing yt-dlp 2026.12.6. Temp file and library file both probe at 1080. Commit `e6efea9` is on `origin/main`. Phase 2 still needs an explicit yes.
- 2026-12-07T17:44:58Z — Phase 2 code is in the worker. `gvs_bounded` is one process, no mweb force, no cookie, no user-agent. A short file is parked and not accepted. bgutil is not required. The process on port 4416 was stopped. Flask was not restarted. Phase 3 waits for an explicit yes.
- 2026-12-07T17:52:31Z — **Automatic escalation.** Supersedes the "never pass cookies" sentence for `gvs_bounded`. The first step is still plain. Cookie and then the PO plugin run in the same job only when YouTube blocks or the file is under 1080. Maximum three processes. No mode switch.
- 2026-12-07T18:34:44Z — **Live check.** Job `#69165` (`n5GFBIsaGOQ`, `Lawyers/Channel-OlegAdvokat`) started at 2026-12-07T18:31:43Z, after the operator started the server. Log: `policy=gvs_bounded`, `step=plain`, `cookie=none`, one attempt of three, selected `137+140-4`, `final_height=1080 outcome=accept`. Finished at 2026-12-07T18:32:03Z. Cookie and plugin steps did not run. No terminal commands in this check.
- 2026-12-07T18:41:59Z — **Phase 4, 5, and the temp file.** No filenames under Playlists contained the nine August ids, while each `archive.txt` still listed them. Queued `#69166`–`#69174` on the running server (already on the three-step path). Deleted the temp proof `D:\music\Youtube\Playlists\_gate_1080\S9NX1iS0Bm0\...[S9NX1iS0Bm0].mp4` (183,355,177 bytes). `legacy_ladder` is no longer a runtime choice: `download_policy_name` ignores it and `_download_single_video` no longer calls `default_403_attempt_plan`. The running process does not have that deletion until the operator restarts it. No terminal commands.
- 2026-12-07T19:07:04Z — **Review-implementation fixes.** Status is `IMPLEMENTED`. Gate evidence names the 17:26:09Z pass and live job `#69165`. The unreachable six-client body is deleted from `_download_single_video`. `default_403_attempt_plan` stays for its unit check. Cookie and plugin steps stay unobserved on a live refusal. Restart was not run from here.
- 2026-12-07T19:23:44Z — **Current route.** Sections 5, 6, 8, and 9 no longer instruct a reader to restore one process, a cookie ban, `legacy_ladder`, a fast fail when bgutil is down, or the six-client path for `safe_quality_upgrade`. Phase 4 is done: `#69166`–`#69174` each logged `final_height=1080 outcome=accept`.
- 2026-12-07T19:37:29Z — Phase 3 rollback line marked as history. `legacy_ladder` plus Restart is not a rollback. **Current route** now covers section 7 as well.
- 2026-12-07T20:40:37Z — Sections 3.3 and 4 are the pre-change snapshot. They no longer say the six-client ladder or `build_cmd` is the live worker. Item 4 of section 4 is the old `#69117` cookie behavior. **Current route** remains the rule.

## Review history

- 2026-12-07T16:12:20Z — Lead, prompt #5 revision 5 hash `8249ff39da20f8568bdf62189748d54aa0f071cf195e175dc09f9d0dc8d004a8`. Status set to `REVIEW IN PROGRESS`. No critic yet.
- 2026-12-07T16:40:17Z — Critic round 1. Model slug `grok-4.7-xhigh` (newest Grok in the live list, strongest reasoning). Verdict `CHANGES REQUIRED`. Counts: CRITICAL 0, HIGH 2, MEDIUM 2, LOW 2. Local implementation not allowed. Fixes applied in the same timestamp, before confirmation:
  - HIGH: fresh under-1080 file must not call `finish_success` at all and must not unpark. `attempts_remaining == 0` currently calls `finish_success()` with the default accept outcome.
  - HIGH: Phase 3 and the empty-selector fallback must use the channel-sync 1080 chain, not worker default `best` and not `max_quality_format_selector` (it ends in `/best` and other callers use it).
  - MEDIUM: playlist jobs stay on `download_playlist.py`. Only `single_video_download` uses the new budget.
  - MEDIUM: `below_target` is not a second-process trigger. Fallback count stays 0 until Phase 1 records a second route for `media_403` or `bot_check`.
  - LOW: classify PO failure from stdout and stderr together.
  - LOW: no cookie, because no login flag exists. Do not invent the flag.
- 2026-12-07T16:42:58Z — Confirmation, same model `grok-4.7-xhigh`, same agent `5345196f-646a-4b75-b7d5-569330996aa6`. Verdict `APPROVE WITH DEFERRED`. Counts: CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0. Local implementation is allowed only after an explicit operator yes. No contract text was changed after this verdict except status, logs, and a superseded marker on the 16:02:48Z checklist F sentence.
- 2026-12-07T17:07:16Z — **Phase 0 closed.** Prompt #2 was the operator yes. The job had already completed at 2026-12-07T16:13:05Z as `last_resort` at 360p, archived `youtube S9NX1iS0Bm0`, and removed the parked names. The 360p library file stays. The archive line stays until Phase 3. No enqueue, no delete, no commit. This is the live example of the accept bug Phase 2 must close.
- 2026-12-07T17:14:34Z — **Phase 1 candidate 1 failed.** bgutil 1.3.1 is up. mweb listed only storyboards because Deno could not solve the `n` challenge on player `4478f82b` (`a.addOnDisposeCallback is not a function`). yt-dlp stayed `2026.07.04`. Library file untouched. Do not upgrade yt-dlp until the operator agrees. Recommended next probe, still on this binary: one temp download without forcing `mweb`, because `--skip-download` had already selected `399+251`. Superseded by the 17:26:09Z upgrade decision below.
- 2026-12-07T17:26:09Z — **Phase 1 gate passed on yt-dlp 2026.12.6.** Operator agreed to upgrade. mweb still has no 1080. A temp download with no forced client saved format `137+140-4` at height 1080. Job `#69099`, restarted outside this phase, also accepted height 1080 into the library. Phase 2 not started.

## 12. Handoff notes for a new Cursor dialog

Status is `IMPLEMENTED` as of 2026-12-07T20:40:37Z. Read **Current route** first. Sections 3.3 and 4 are the pre-change snapshot, not the live worker. Phases 0–5 are closed. Do not start Phase 0 again. Do not put the six-client ladder, the cookie ban, or the bgutil fail-fast back.

Active skin: **Skin A**. The worker route is plain, then cookie, then the PO plugin, at most three processes. A fresh file under 1080 is parked and is not archived.

Phase 4 is done. `#69166`–`#69174` each logged `final_height=1080 outcome=accept`. Still open: cookie and plugin steps have not been seen on a live blocked video. The Jobs UI "Worker: Not assigned" label stays a non-goal.

Do not touch: the default return of `ytdlp_cli_js_prefix()` (metadata and `scripts/extract_channel_metadata.py` keep it), cookie files, archive files other than one documented line, Slices A–C tests. `default_403_attempt_plan` stays for `scripts/check_ytdlp_format_retry.py`.

Job `#69117` is finished. `S9NX1iS0Bm0` is already 1080 in the library. Do not re-download it. bgutil on port 4416 is not required for the plain step.

Memory rule for this repo: read this plan, the progress file, and the canvas. Linked predecessor: `docs/features/DOWNLOAD_LADDER_INTEGRITY_PLAN.md`. Do not query tenant code volumes for `default_403_attempt_plan` and then stop when they return empty. Do not create Jira. If tenant MCP itself is down, say so and do not invent KB ids; disk and these files are enough to continue **this** repo. If a later prompt says "stop without KB" and the MCP is up but the catalog still has no Youtube repo, that is the recorded decision in section 0, not a stop.

Human gate text after each phase, in Russian, and wait. Update both markdown files. DateTime with time, UTC. Code and these files stay English.

Copy-paste prompts for review and implementation are in section 14 so a new dialog can find them without the original chat.

## 13. Self-review

### Round 1 — 2026-12-07T16:02:48Z

Hat: adversarial reviewer of the draft, before handoff.

| Severity | Finding | Fix in this revision |
|----------|---------|----------------------|
| HIGH | A gate that calls `ytdlp_cli_js_prefix()` still loads `wpc-headless` at preference 200, so a "bgutil" test is not a bgutil test | Phase 1 step 2 and section 6: gate builds its own argv; bgutil candidates omit the local plugin dir |
| HIGH | Today's `finish_success("last_resort")` archives 360p and the next 1080 run archive-skips | Section 6 `below_target` class and Phase 2 step 4: park, fail, do not archive |
| HIGH | Phase 1 writing into `News/Channel-STERNENKO` while `#69117` is running can add more parked files and race the same id | Phase 0 blocks Phase 1; Phase 1 uses `D:\music\Youtube\Playlists\_gate_1080\S9NX1iS0Bm0\` |
| HIGH | Treating "upgrade yt-dlp" as step 1 changes the binary every live job uses before anyone has agreed | Candidate 1 uses the installed binary. Candidate 2 is a separate yes |
| MEDIUM | One wpc process can still burn 10s × contexts × extractor retries | Phase 2 step 8: first WebPoClient miss disables further mints in that job. Only if wpc wins |
| MEDIUM | `YTDLP_MAX_ATTEMPTS` / `YTDLP_RETRY_LADDER` could silently restore the itag loop | Section 8: `YTDLP_DOWNLOAD_POLICY` wins |
| MEDIUM | A failed 1080 job looks like "nothing downloaded" | Required log line with parked path and height |
| LOW | Jobs UI worker label | Non-goal, section 1 |

Checklist:

- A. Self-sufficiency: scope, non-goals, incident table, DoD, rollback, human gates, UTC DateTimes, handoff. Pass.
- B. Architecture: extends the integrity plan's policy. Does not add a second downloader. Failure classes are split. Pass.
- C. Skins: A default, B rejected, C only as a measurement. Flag rollback with a removal phase. Pass.
- D. Phases: 0 operator, 1 script, 2 code, 3 one video, 4 later, 5 delete flag. Tests and negative tests named. Pass.
- E. Evidence: tenant absence recorded with ids. Disk paths are the code evidence. August FAIL is not confused with today's port-closed fact. Pass.
- F. Hidden consumers. The 16:02:48Z sentence that playlist items share `_download_single_video` is superseded by invariant 10 (2026-12-07T16:40:17Z): only `single_video_download` uses that function. `extract_audio` and `safe_quality_upgrade` stay called out. First phase needs no new code and runs on the current tree.

Remaining CRITICAL: 0. Remaining HIGH: 0. Status may be `DRAFT READY FOR REVIEW`. It must not be marked `REVIEWED` from this prompt.

### Round 2 — 2026-12-07T16:07:12Z, read-back after the file was on disk

Hat: same reviewer, reading the written plan rather than the draft in memory.

| Severity | Finding | Fix |
|----------|---------|-----|
| HIGH | Phase 2 step 4 said "do not call `finish_success("last_resort")`" without a limit. That sentence also deletes the Slice A `archive_skip` unpark, which is the Bug 2 fix and is still required when an id is already archived | Section 6 now splits fresh `below_target` from `archive_skip`. Phase 2 step 4 keeps the archive-skip branch |

Remaining CRITICAL: 0. Remaining HIGH: 0. Status stays `DRAFT READY FOR REVIEW`.

No third round. The two rounds are the maximum, and this one closed the only HIGH found on read-back.

## 14. Handoff prompts

### Review plan (prompt #5)

```text
Примени prompt #5 Review plan.

- Основной план: docs/features/PLAN_1080_GVS_DOWNLOAD.md
- Progress companion: docs/features/PLAN_1080_GVS_DOWNLOAD_PROGRESS.md
- Canvas: C:\Users\eL\.cursor\projects\c-Users-eL-Dropbox-Programming-CursorProjects-Youtube\canvases\plan-1080-gvs-download.canvas.tsx
- Scope репозитория: Youtube (этот рабочий каталог). Не knowledge_base/.
- Тема: Make single-video library downloads actually save 1080p by proving one GVS PO-token route and binding it. Job #69117 / video S9NX1iS0Bm0.

Поправка оператора: у этого репозитория нет Jira и нет tenant KB. Не требуй Jira key и не ставь NO-GO за пустой kb_repo_memory_catalog. Канонические связи: этот план, PROGRESS, canvas, docs/features/DOWNLOAD_LADDER_INTEGRITY_PLAN.md. Код на диске — source of truth.
```

### Implementation (new dialog, after review and an explicit yes)

```text
Implement docs/features/PLAN_1080_GVS_DOWNLOAD.md starting at Phase 0.
Progress: docs/features/PLAN_1080_GVS_DOWNLOAD_PROGRESS.md.
Canvas (read, do not treat as a second spec): C:\Users\eL\.cursor\projects\c-Users-eL-Dropbox-Programming-CursorProjects-Youtube\canvases\plan-1080-gvs-download.canvas.tsx.

Read the plan and the progress file completely before editing code.
Active skin: Skin A. Do not implement the six-client ladder.
Repo scope: Youtube working tree. Code and plan edits in English. Talk to the operator in Russian.

This repo has no Jira project and no tenant knowledge-base rows. Do not create tickets or KB cards.
If tenant MCP is down, say so; do not invent ids. Disk and the linked markdown are enough.
Do not stop just because code_symbols search returns no default_403_attempt_plan.

Do not start Phase 1 until the operator confirms job #69117 is not RUNNING.
Human gate after every phase. Ask in Russian whether to continue. Do not start the next phase without an explicit yes.
Update the plan and the progress file at each gate with a UTC DateTime.
Do not commit or push unless the operator asks.
Do not cancel jobs, upgrade yt-dlp, or restart Flask yourself unless the phase text says the operator does that action.
First coding phase is Phase 1's gate script only, and only after Phase 0's yes. Do not edit playlist_download_worker.py before the gate names a winner.
```

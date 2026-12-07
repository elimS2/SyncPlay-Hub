# Progress: Download 1080p by proving one GVS PO-token route

Companion of [`PLAN_1080_GVS_DOWNLOAD.md`](PLAN_1080_GVS_DOWNLOAD.md).  
Canvas: [`plan-1080-gvs-download.canvas.tsx`](file:///C:/Users/eL/.cursor/projects/c-Users-eL-Dropbox-Programming-CursorProjects-Youtube/canvases/plan-1080-gvs-download.canvas.tsx).  
Predecessor: [`DOWNLOAD_LADDER_INTEGRITY_PLAN.md`](DOWNLOAD_LADDER_INTEGRITY_PLAN.md).

Status: `REVIEWED / READY FOR LOCAL WORK`  
Active skin: Skin A — Prove one provider, then bind it  
Last updated: 2026-12-07T17:52:31Z  
Implementation: Phase 2 now escalates by itself: plain, then one cookie, then the PO plugin. Still at most three yt-dlp processes, and a short file is not success. Flask has not been restarted. Phase 3 has not started.

This repo has no Jira project and no tenant KB database. Do not expect a ticket key or a `kb_repo_memory_catalog` row. Keep this file, the plan, and the canvas in sync. Append to the log. Do not rewrite old lines.

## Phase status

| Phase | Status | Note |
|-------|--------|------|
| 0 Stop job `#69117` | DONE 2026-12-07T17:07:16Z | Already COMPLETED at 16:13:05Z as 360p last resort. No cancel. 360p file and archive line kept |
| 1 CLI 1080 gate | PASS 2026-12-07T17:26:09Z | yt-dlp 2026.12.6. Temp `137+140-4` height 1080. mweb still 360p only |
| 2 Bind winner into worker | CODE DONE 2026-12-07T17:52:31Z | Auto steps: plain, cookie, PO plugin. Max 3. Short file is not accepted |
| 3 One live video `S9NX1iS0Bm0` | NOT STARTED | After Flask Restart |
| 4 Historical recovery | NOT STARTED | Separate yes after Phase 3 |
| 5 Remove `legacy_ladder` | NOT STARTED | After a later News cycle |

## Gate evidence

No gate has been run.

Observed while writing the plan, not a Phase 1 result:

- 2026-12-07T16:02:48Z — TCP `127.0.0.1:4416` closed.
- Job `#69117` second start 2026-12-07T15:32:56.448014Z was still in `wpc-headless` mint timeouts at 2026-12-07T15:53:12Z.
- Three parked files, 47,151,786 bytes each, under `D:\music\Youtube\Playlists\News\Channel-STERNENKO\`.

## Log

- 2026-12-07T16:02:48Z — Created this file with the plan. No Python changes. No commit.
- 2026-12-07T16:07:12Z — Self-review round 2 is in the plan, section 13. Fresh under-1080 chase does not call `finish_success("last_resort")`. Archive-skip unpark stays.
- 2026-12-07T16:12:20Z — Plan review lead pass. Status `REVIEW IN PROGRESS`. Download argv must not change the default CLI prefix used by metadata. Phase 3 must enqueue `download_archive=true`.
- 2026-12-07T16:40:17Z — Critic round 1, `grok-4.7-xhigh`, `CHANGES REQUIRED`, CRITICAL 0, HIGH 2, MEDIUM 2, LOW 2. Plan updated.
- 2026-12-07T16:42:58Z — Confirmation, same critic, `APPROVE WITH DEFERRED`, CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0. Status `REVIEWED / READY FOR LOCAL WORK`. Next: operator yes, then Phase 0. No code.
- 2026-12-07T17:07:16Z — Phase 0. Prompt #2 was the yes. Job `#69117` had already completed at 2026-12-07T16:13:05.019553Z. Summary line: `final_height=360 outcome=last_resort`. Parked names are gone. Remaining file is the 47,151,786-byte `[S9NX1iS0Bm0].mp4`. `archive.txt` line 527 is `youtube S9NX1iS0Bm0`. Nothing deleted, nothing enqueued, no commit. Phase 1 must use the temp gate folder. Phase 3 must move this 360p aside and drop that one archive line before a worker retry.
- 2026-12-07T17:14:34Z — Phase 1 candidate 1. Started bgutil 1.3.1 on `127.0.0.1:4416` (ping ok). `scripts/check_ytdlp_1080_gate.py` without `--plugin-dirs`. yt-dlp `2026.07.04` from `Python311\Scripts\yt-dlp.EXE`. Deno `2.8.3` failed the n challenge: `a.addOnDisposeCallback is not a function`, player `4478f82b`. mweb `--list-formats` showed only `sb0`–`sb3`. Exit code 2. Library snapshot unchanged (47,151,786 bytes). Default client, in the verbose skip-download only, selected `399+251`. No download, no upgrade, no commit. bgutil left running.
- 2026-12-07T17:26:09Z — Operator agreed to upgrade. Installed `yt-dlp[default]==2026.12.6` and `yt-dlp-ejs==0.9.0`. `requirements.txt` floor is `>=2026.12.6`. certifi moved to `2026.11.20` because the new yt-dlp requires it. mweb on the new binary still only offered storyboards and format 18. Default client listed `137` at 1920x1080. Temp download selected `137+140-4`, 183,355,177 bytes, `probe_height` 1080, path `D:\music\Youtube\Playlists\_gate_1080\S9NX1iS0Bm0\`. Job `#69099` restarted at 17:20:26Z outside this phase and completed at 17:24:39Z with `final_height=1080 outcome=accept`. Library file is 184,915,990 bytes, height 1080. No worker code change.
- 2026-12-07T17:26:09Z — Commit `e6efea9` pushed to `origin/main`. It records the yt-dlp floor, the gate script, and this plan. Worker code is not in that commit.
- 2026-12-07T17:44:58Z — Phase 2. Operator yes via prompt #2. Added `utils/ytdlp_download_policy.py` and `scripts/check_ytdlp_download_policy.py`. `playlist_download_worker._download_single_video` uses `gvs_bounded` for normal video downloads. `extract_audio` and `safe_quality_upgrade` stay on the ladder. bgutil PID tree stopped; port 4416 closed. Checks passed: download policy, format retry, wpc-headless. Flask not restarted. Phase 3 not started.
- 2026-12-07T17:52:31Z — Operator: do not make cookies a manual mode. `gvs_bounded` steps are now plain, then cookie, then plugin dir, only when the previous step is blocked or under 1080. Private videos do not escalate. Checks passed again. Flask still not restarted.

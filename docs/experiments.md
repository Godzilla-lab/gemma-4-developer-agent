# Submission log

One Kaggle submission per day. Every zip is compiled with the official
compiler (`scripts/compile_with_harness.py`) before it is handed over.
Kaggle requires the upload to be named `submission.zip`; `make anchor` / `make package`
write `dist/anchor/submission.zip` and `dist/full/submission.zip`.
Public LB uses ~60 tasks (~0.017 per task), so differences under ~0.03 are noise.

Leaderboard watch: 2026-09-24 top 0.12 (analyzer+coder notebook). 2026-09-29 top 0.17 (Statistical Science by Lasme, 6 entries), then 0.15, 0.15. Target for a medal-range score: >= 0.17 on ~60 public tasks = 10+ solved.

| # | Date | Zip | sha256 (12) | Commit | What changed | Public LB |
|---|---|---|---|---|---|---|
| 1 | 2026-09-24 | anchor.zip (v2) | 1d584c9f1705 | 96542a5 | Single agent, LB#1 sampling (T 0.2, top_k 40, 8192 out, thinking off), research-based prompt, no eval_config | pending |
| 2 | 2026-09-24 | submission.zip (v3 anchor) | 5c78da5bc5c5 | 52a1468 | + eval_config (35 tool calls, 45 turns), harness/paper-backed prompt rules | **Error: Notebook Exceeded Allowed Compute** |
| 3 | 2026-09-30 | submission.zip (v4.1 anchor-t1) | c046adec745d | 867be01 | v4.1 prompt ('Last result / Next' line, sed views, heredoc scratch, python edit fallback, timeout 120), thinking off, T1.0/top_k 64, 4 min/35 calls/45 turns | **0.06** (rank ~704; scoring took ~7 h) |
| 4 | 2026-10-01 | submission.zip (top15-plus) | 415316e3bdf7 | eb1e51f | public 0.15 bundle (analyzer AgentTool, T0.2, no eval_config, ~500-word prompt) + 5 one-line fixes (heredoc repro, python str.replace edit fallback, no repeated commands, make the change even if repro passes, analyzer k=3). Submitted via REST API, ref 56727600 | **error: "Notebook Threw Exception"** (scorer-side: every submission after the Sep 30 wheelhouse update failed the same way, incl. #1 Lasme at the same minute; forum 744807, staff 14:45 UTC: "We had a GPU outage overnight. Resolved now"). Slot not restored (resubmit refused 16:20 UTC); resubmitting the same zip at 00:03 UTC Oct 2. |
| 5 | 2026-10-02 | submission.zip (top15-plus, resubmit) | 415316e3bdf7 | eb1e51f | same zip as row 4, resubmitted after the scorer fix. Submitted via REST API 00:04 UTC, ref 56761383 | **0.05** (3 tasks; first score on the post-Sep-30 scorer, ~11 h). Below our 0.06 and far below the bundle's 0.12-0.15 pre-update. New #1 at 0.24 (2 subs, after the update). Investigating what the update changed (research/09_post_update.md). |
| 6 | 2026-10-03 | submission.zip (top15, unmodified public bundle) | 89b4e91ee4ac | 3e658c6 | control: the public 0.12/0.15 bundle byte-for-byte, to test whether our 5 prompt edits caused top15-plus's 0.05. Submitted via REST API 00:04 UTC, ref 56784686 | **0.10** (6 tasks, ~12.5 h) vs 0.05 for top15-plus: our 5 prompt edits cost ~3 tasks. The clean bundle is the base from here; change one thing at a time. |
| 7 | 2026-10-04 | submission.zip (top15-esc) | df2f51d368cd | d300d7e | clean bundle + ONE sentence in the Fix step on reading JSON-escaped tool output (\" \n \\) and writing real characters in old_string/new_string. Submitted via REST API 00:04 UTC, ref 56809283 | **0.06** (~13 h) vs 0.10 for the clean bundle: the escape sentence did not help; within the +-2-task noise of identical zips but the third prompt addition in a row to score below clean. Drop it; next = top15-cs-clean (clean base). |
| 8 | 2026-10-05 | submission.zip (top15-cs-clean) | 8244b02593be | a52a995 | clean public bundle + code_search skill on the read-only analyzer only (one line in analyzer.md; coder prompt untouched). Submitted via REST API 00:06 UTC, ref 56836782 | **no score: 'notebook exceeded the allowed runtime'** (>12 h). The clean bundle already took ~12.5 h uncapped; the extra analyzer search calls pushed it over. Every submission now needs a per-task time cap. |
| 9 | 2026-10-06 | submission.zip (top15-cs-t6) | 63271b243e02 | a17b073 | top15-cs-clean + eval_config max_time_minutes 6 (runtime fix). Submitted via REST API 00:04 UTC, ref 56864602 | **0.00** (completed, every task failed). Two changes vs the 0.10 bundle: code_search skill on the analyzer AgentTool and eval_config max_time_minutes 6. Black Cat's 4-5 min caps scored 0.08, not 0, so the skill path is the prime suspect (SkillToolset inside an AgentTool on the real scorer). Next: top15-t6 (clean + cap only) isolates it. |
| 10 | 2026-10-07 | submission.zip (top15-t6) | 44851251c98c | a17b073+ | clean 0.10 public bundle + only eval_config max_time_minutes 6 (control: cap alone). Submitted via REST API 00:04 UTC, ref 56894182 | First run hit a Kaggle 'system error'; **staff rerun scored 0.08** (vs 0.10 uncapped: within +-0.03 noise). The 6-minute cap is safe and keeps runtime under 12 h. New base. |
| 11 | 2026-10-08 | submission.zip (top15-t6 resubmit) | 44851251c98c | 0952a7a | identical resubmit after the Kaggle system error. Submitted via REST API 00:04 UTC, ref 56925152 | **Kaggle 'A system error'** again after ~15 h. Forum (743683, 746480): since Oct 6 many config-only bundles with 4-8 min caps end the same way after 15-21 h; no staff reply yet. Infra, not our bundle. **Staff rerun scored 0.10.** top15-t6 is now 0.08 / 0.10 over two runs (mean 0.09); bar for any change: >= 0.12. |
| 12 | 2026-10-09 | submission.zip (top15-t6-think) | d009491f781a | 7263297 | top15-t6 (0.08 base) + coder thinking ON (thinking_budget 1024, include_thoughts true); analyzer unchanged; same 6-min cap. Submitted via REST API, ref 57005157 | **0.12** (scored after ~47 h pending, no staff action seen). +0.03 over the top15-t6 mean of 0.09 (0.08 / 0.10): at the edge of noise but our best since the Sep 30 scorer update, and the first change that did not lower the score. Keep thinking on; next test thinking_budget 2048. |
| 13 | 2026-10-11 | submission.zip (top15-t6-think2k) | 87eb09636df4 | cddbcaa | top15-t6-think (0.12) with coder thinking_budget 1024 -> 2048; nothing else changed; same 6-min cap. Submitted via REST API ~10:00 UTC, ref 57072719 | **0.10** (~36 h). Below budget 1024's 0.12; within noise but no gain, so budget 2048 is dropped and 1024 stays best. |
| 14 | 2026-10-13 | submission.zip (top15-t6-think, confirm) | d009491f781a | - | byte-identical resubmit of the 0.12 bundle (coder thinking 1024) to confirm it; auto-submitted by the 3-hourly routine after think2k scored. Note: Kaggle allows only 1 pending submission, so the Oct 12 slot was lost waiting on think2k. Ref 57123405 | **0.12** (~30 h). Confirms 1024: two runs 0.12, 0.12 (mean 0.12 vs 0.09 no-thinking). Best bundle. |
| 15 | 2026-10-14 | submission.zip (top15-t6-think512) | 8370b0e6ae99 | - | best bundle with coder thinking_budget 1024 -> 512 (2048 scored 0.10, testing the other direction); nothing else changed. Auto-submitted 06:05 UTC, ref 57169507 | **0.13** (~24 h). Best single score so far (1024: 0.12, 0.12). One run, inside ±0.03 noise, so being confirmed in row 16. |
| 16 | 2026-10-15 | submission.zip (top15-t6-think512, confirm) | 8370b0e6ae99 | - | byte-identical resubmit of the 0.13 bundle to confirm it, auto-submitted 06:05 UTC, ref 57218813. Next candidate: top15-t6-think-noan (no analyzer sub-agent), dev A/B 14 vs 13 of 61, waiting on user approval | **0.13** (~45 h). Confirms 512: 0.13, 0.13 (mean 0.13 vs 1024 at 0.12). Best bundle. |
| 17 | 2026-10-16 | submission.zip (top15-t6-think512-noan) | 21f97e9738e4 | 3d76d92 | best bundle (512) without the code_analyzer sub-agent; one variable. User approved Oct 15. Dev A/B: 14 vs 13 of 61, no-edit timeouts 20 to 3. Auto-submitted 03:05 UTC, ref 57252668 | **0.13** (~18 h). Ties 512 with analyzer (0.13, 0.13), with a simpler agent and fewer no-edit timeouts on dev. Confirm resubmit next slot. |
| 18 | 2026-10-17 | submission.zip (top15-t6-think512-noan, confirm) | 21f97e9738e4 | - | byte-identical resubmit of the 0.13 no-analyzer bundle to confirm it. Auto-submitted 00:05 UTC, ref 57287732 | **0.13** (~18 h). Confirms noan: 0.13, 0.13, the same mean as 512 with analyzer. Best bundle going forward (simpler). |
| 19 | 2026-10-18 | submission.zip (top15-t6-think512-noan-rules) | c5583e56cb48 | e3fbb1e | noan plus prompt rules targeting the post-noan failure buckets: scratch files only in /tmp, change parallel implementations, exact names and messages, git status cleanup before submit. User asked to submit it on Oct 17. Dev A/B is running (gemma-fa-rich-rules). Auto-submitted 00:05 UTC, ref 57330453 | **0.17** (~18 h). New best, +0.04 over noan (0.13, 0.13), above the ±0.03 noise. Dev A/B agrees (16 vs 14 of 61). Confirm resubmit next slot. |
| 20 | 2026-10-19 | submission.zip (rules-edit12) | c9e2340f295b | f7c592c | rules + hard call plan (edit a non-test source file by call 12; no new exploration from call 20). Bit-by-bit step 1, untested on dev (GPU quota out). Submitted via REST 00:05 UTC, ref 57373661 | **0.13** (below rules 0.17, about -2 tasks; within noise but no gain). Dropped; rules stays the base. |
| 21 | 2026-10-20 | submission.zip (rules-budget) | d77c3ade4136 | 61d780e | rules + public 0.22/0.24 budget only (eval_config 8 min / 28 calls / 80 turns / 240 s; prompt identical). Bit-by-bit step 2. Submitted via REST 00:05 UTC, ref 57413877 | **0.12** (below rules 0.17). Dropped; rules stays the base. |
| 22 | 2026-10-21 | submission.zip (rules-12b) | 411a7f1d6503 | 0d48883 | rules with only the model changed to gemma-4-12b-it-qat-w4a16-ct (faster decode; time is the bottleneck, see docs/why_scores_dropped_2026-10-20.md). Submitted via REST 00:05 UTC, ref 57457474 | **no score: "exceeded the allowed runtime"** (>12 h). The faster model did not shorten the run: most tasks still run until the 6-min cap (the agent keeps working; submit_patch does not end a task), and 120 x 6 min is already the whole 12 h. Dropped. |
| 23 | 2026-10-22 | submission.zip (top15-t6-think512-noan-rules, confirm) | c5583e56cb48 | 90e210d | rules rerun unchanged, to measure its true level (first run 0.17). Submitted via REST 00:05 UTC, ref 57501786 | **0.17** again. Mean of the two rules runs = 0.17: the first score was not luck. Rules stays the base. |
| 24 | 2026-10-23 | submission.zip (rules-editloop) | e429d053dcf4 | 3aedf4d | rules + one edit-failure fallback line in the Fix step (no caps). Bit-by-bit step 3. Submitted via REST 00:05 UTC, ref 57542130 | **0.13** (below rules 0.17). Dropped; rules stays the base. |
| 25 | 2026-10-24 | submission.zip (rules-tmo) | ef60b9958531 | 295c3b3 | rules + repro runs wrapped in `timeout 20 ... </dev/null`, pytest in `timeout 120` (hanging repro scripts cost 3 dev tasks 5 min each). Submitted via REST 00:05 UTC, ref 57575767 | **0.13** on Kaggle, although dev was 17/61 vs rules 15.5. Not the base. |
| 26 | 2026-10-25 | submission.zip (tmo-3runs) | 106b3bb51dfe | 80147bf | rules + timeouts on repro/test runs + at most 3 experiment scripts before the first source edit (dev: tmo 17/61, 3runs 18/61 vs rules 16 and 15). Submitted via REST 00:05 UTC, ref 57610562 | **0.12** on Kaggle. Not the base. |
| 27 | 2026-10-26 | submission.zip (rules-3runs) | 0321cad7e32a | e1fd855 | rules + at most 3 experiment scripts before the first source edit (best single dev run, 18/61 vs rules 16 and 15). Submitted via REST 00:06 UTC, ref 57646485 | **0.10** (scored 2026-10-27). Best dev run, worst Kaggle score: dev 61-task counts do not predict the Kaggle draw. |
| 28 | 2026-10-28 | submission.zip (flexonafft-022) | ab20bbe74ad8 | (this commit) | Public flexonafft budget-aware bundle copied unchanged (Apache 2.0; publicly scored 0.22): 31B, temp 0.2, thinking 4096, 8 min / 28 calls / timeout 240. User said submit. Ref 57731319 | **error** "notebook hit an unhandled error while rerunning" (scored 2026-10-29). Same message as rules-12b; most likely the 8-min cap pushed the full run past the 12 h limit (the public author projected 11.6-13 h at 8 min). |
| 29 | 2026-10-29 | submission.zip (flexonafft-7min) | a5beed48a1bd | (this commit) | flexonafft-022 with the time cap 8 -> 7 min (eval_config + the one prompt line) so the full run fits 12 h. User said submit. Ref 57764627 | **0.17** (scored 2026-10-30). Ties our best; first public-base bundle that finished inside 12 h. |
| 30 | 2026-10-31 | submission.zip (flexonafft-7min-tmo) | 1a0d85689355 | (this commit) | flexonafft-7min + `timeout 20 ... </dev/null` on the python -c repro/check and `timeout 150` on unittest (targets hung commands). No dev run (user: test versions directly on Kaggle). Ref 57828767 | **0.15** (scored 2026-11-01). Below the 0.17 base; within noise. |
| 31 | 2026-11-01 | submission.zip (flexonafft-7min-calls36) | 50274a2bde43 | (this commit) | flexonafft-7min with max_tool_calls 28 -> 36 (eval_config + prompt line). Ref 57871004 | **0.17** (scored 2026-11-02). Ties base; no gain from extra calls. |
| 32 | 2026-11-02 | submission.zip (flexonafft-7min-think2k) | 3b27bb130a57 | (this commit) | flexonafft-7min with thinking_budget 4096 -> 2048. Ref 57921467 | **0.15** (scored 2026-11-04). Below base. |
| 33 | 2026-11-04 | submission.zip (flexonafft-7min-temp03) | 113381029423 | (this commit) | flexonafft-7min with temperature 0.2 -> 0.3. Ref 57973570 | **0.15** (scored 2026-11-05). Below base. |
| 34 | 2026-11-05 | submission.zip (flexonafft-7min-par) | f21c9887e070 | (this commit) | flexonafft-7min + parallel-implementations rule from the public 0.24 prompt. Ref 58007441 | **0.13** (scored 2026-11-05). Below base. |
| 35 | 2026-11-06 | submission.zip (flexonafft-7min-tmp) | c720f1795c16 | (this commit) | flexonafft-7min + scratch-files-in-/tmp rule. Ref 58038976 | **0.13** (scored 2026-11-06). Below base. |
| 36 | 2026-11-07 | submission.zip (flexonafft-7min-status) | c429eb67a7d9 | (this commit) | flexonafft-7min + git status --short check and delete stray untracked files before submit. Ref 58072814 | **0.13** (scored 2026-11-07). Below base. |
| 37 | 2026-11-08 | submission.zip (public024) | 205a677fdcbd | 70b3498 | Exact public 0.24 bundle (honghanhhh v8): flexonafft 8 min + pytest.ini/conftest, /tmp, parallel impls, git status rules. Ref 58108394 | **0.15** (same zip scored 0.24 for its author: draw noise) |
| 38 | 2026-11-09 | submission.zip (public024-tail) | 4337e63512c4 | (this commit) | public024 + test runs piped through `2>&1 \| tail -n 40` (harness keeps only the FIRST 5,000 chars, so the pytest summary/traceback end is cut off). Targets wrong-fix-in-right-file (24/61 dev failures). Submitted 2026-11-09 00:05 UTC, ref 58144612 | **0.20** (scored 2026-11-09). New best: +0.05 over the same bundle without tail (0.15). |
| 39 | 2026-11-10 | submission.zip (public024-vis) | da7a733e9f0f | cc17f5b | tail + safe fixes (graph tools removed, reset-file warning, last submit_patch counts) + every command kept under the 5k cut (head -n 30 searches, tail on repro, git diff --stat + head). Submitted 00:05 UTC, ref 58178841 | **0.20** (scored 2026-11-10). Ties tail: the tail family now 0.20 / 0.20, both above every earlier bundle. |
| 40 | 2026-11-11 | submission.zip (public024-vis9) | 86825ade1fb5 | cc17f5b | vis + 9-min cap (eval_config + prompt line). Risk: 12 h limit. Submitted 00:05 UTC, ref 58218304 | **error: exceeded the allowed runtime** (12 h). 9 min per task does not fit; 8 min is the ceiling. |
| 41 | 2026-11-12 | submission.zip (public024-p2p) | 3b731b5e9203 | e313f5b | vis + verify by running the WHOLE existing test file (no -k/-x): grader runs every test in it. Targets right-file-wrong-fix (24/61). See docs/playbook.md. Submitted 00:05 UTC, ref 58254095 | **0.13** (scored 2026-11-12). HURT vs vis 0.20: whole-file runs are slow (up to 150 s each of 480) and show pre-existing failures the agent then chases. |
| 42 | 2026-11-13 | submission.zip (public024-editcheck) | 4b493244a796 | e313f5b | vis + after any edit_file whose strategy is not exact: py_compile + git diff FILE \| head -n 60. Targets silently mangled edits. Submitted 00:05 UTC, ref 58288528 | **0.17** (scored 2026-11-13). No gain vs vis 0.20 (within noise, slightly below). |
| 43 | 2026-11-14 | submission.zip (public024-cap4k) | 73bb56e7b492 | n/a | NOT submitted by this session (hold was on); sha differs from the queued cap4k bundle 993bbd31e536, so the exact contents are unverified here. Presumably max_output_tokens 4096 / thinking 2048. Submitted 08:41 UTC, ref 58337602 | **0.15** (scored by 2026-11-15 06:04 UTC). Below tail/vis 0.20; within noise of the base level, no gain. |
| 44 | 2026-11-16 | submission.zip (public024-vis-pin) | 8d1781a31fdc | n/a | NOT submitted by this session (user's other session); contents unverified here. Submitted 13:02 UTC, ref 58430797 | **0.17** (scored by 2026-11-17 12:04 UTC). 10 tasks, below best 0.20; no gain. |
| 45 | 2026-11-17 | submission.zip (public024-notes) | 8a182de8fe1f | this commit | public024 base (graph tools declared) + MEMORY section: start each call's reasoning with 1-2 lines of what is known (file/lines, edit made, last test result), since only reasoning survives compaction. Submitted 12:05 UTC, ref 58467898 | **0.15** (scored by 2026-11-18 12:04 UTC). 9 tasks; no gain. |
| 46 | 2026-11-18 | submission.zip (public024-tail-calls36) | 1c9508a1c482 | 78054af | tail + max_tool_calls 28 -> 36 (eval_config + prompt line), 8 min. Near-repeat of row 31 (36 calls on flexonafft-7min, 0.17 = base); user asked for it. Submitted 12:05 UTC, ref 58508481 | **error: exceeded the allowed runtime** (12 h), seen 2026-11-19 12:04 UTC. 36 calls at 8 min does not fit; with 8 min the cap must stay at 28 calls (36 calls fit only at 7 min, row 31). |
| 47 | 2026-11-19 | submission.zip (public024-testread) | cf16af560e7f | this commit | public024 base (graph tools declared) + before editing, git grep the function name in the tests and read ~30 lines around one hit. 8 min / 28 calls. Submitted 12:05 UTC, ref 58558920 | **0.13** (scored by 2026-11-20 12:04 UTC). 8 tasks; below base, reading tests first did not help. |
| 48 | 2026-11-20 | submission.zip (public024-vis-r2) | 9b36098c6e2a | this commit | vis (best 0.20) rebuilt with graph tools declared + 'never use' line restored; a fresh draw of the best bundle. 8 min / 28 calls. Submitted 12:05 UTC, ref 58612252 | **0.18** (scored by 2026-11-21 15:04 UTC). 11 tasks; vis draws now 12, 11. |
| 49 | 2026-11-21 | submission.zip (public024-earlyedit) | 5ae8efd37db5 | this commit | public024 base (graph tools declared) + call plan: locate/read calls 1-3, must edit a source file by call 6, test/correct calls 7-20, up to 3 verify rounds. 8 min / 28 calls. Last bundle in the queue. Submitted 15:05 UTC, ref 58674696 | **0.18** (scored by 2026-11-23 00:04 UTC). 11 tasks; same as the vis draw, no gain. Queue now empty. |
| 50 | 2026-11-23 | submission.zip (public024-tail-r2) | 57218599c42e | this commit | Fresh draw of tail (best 0.20): identical bundle except the keys in configs/sampling.yaml are reordered, so the zip differs (an identical zip returns the identical score). User said 'send it'. Submitted 15:3x UTC, ref 58786277 | **0.17** (scored by 2026-11-25 03:04 UTC). 10 tasks; tail draws now 12, 10. |
| 51 | 2026-11-25 | submission.zip (public024-vis-r3) | ff8ef9aa80b6 | this commit | Fresh draw of vis (vis-r2 bundle + a '# draw' comment line in configs/sampling.yaml so the zip differs). Submitted 03:05 UTC, ref 58863332 | **0.18** (scored by 2026-11-26 12:04 UTC). 11 tasks; vis draws now 12, 11, 11. |
| 52 | 2026-11-26 | submission.zip (public024-tbshort) | d06008663fd6 | this commit | vis + pytest `--tb=short --disable-warnings` so the last 40 lines hold test line, call chain and assertion instead of a warnings block (playbook section 12). Submitted 12:05 UTC, ref 58945526 | **0.15** (scored by 2026-11-27 21:04 UTC). 9 tasks; below vis draws (12, 11, 11). Shorter tracebacks did not help in this draw. |
| 53 | 2026-11-27 | submission.zip (public024-clock) | 7cb0606ac567 | this commit | vis + get_status after the first edit and after each test run (shows time_seconds_remaining); wrap up under 120 s (playbook section 12). Submitted 21:05 UTC, ref 59019398 | **0.13** (scored by 2026-11-29 09:04 UTC). 8 tasks; below vis (12, 11, 11). The time checks cost turns and did not help. |
| 54 | 2026-11-29 | submission.zip (public024-vis-r4) | 9442ded7e347 | this commit | Fresh draw of vis (vis-r2 bundle + '# draw' comment line). Both visibility follow-ups (tbshort 0.15, clock 0.13) scored below vis, so the remaining slots go to draws of the best bundle. Submitted 09:05 UTC, ref 59095002 | **0.15** (scored by 2026-11-30 15:04 UTC). 9 tasks; vis draws now 12, 11, 11, 9 (mean ~10.75). |
| 55 | 2026-11-30 | submission.zip (public024-tail-r3) | 4b16174b5777 | this commit | Fresh draw of tail ('# draw' comment line in configs/sampling.yaml). Last queued bundle before the 2026-12-02 deadline. Submitted 15:05 UTC, ref 59163453 | **0.13** (scored by 2026-12-01 21:04 UTC). 8 tasks; tail draws now 12, 10, 8. Last submission; finals stay tail + vis. |

## 2026-09-30 strategy change (research/08_competitor_intel.md)
Every public score of 0.12-0.15 is one byte-identical bundle (romanrozen / kozykappa): coder with 6 tools + read-only
analyzer AgentTool (skip_summarization: true, full issue), T0.2 / top_k 40, thinking off, 8192 out, ~450-word generic
prompt, NO eval_config (scorer defaults), no skills. Black Cat's ablation shows each of our choices costing points:
hard 4-5 min caps (0.08), T1.0 (0.06), long rule-heavy prompts (0.05). A byte-identical zip varies +-2 tasks.
- `submission_top15/`: that bundle rebuilt from the notebook source; compiles with the official compiler.
- `submission_top15_plus/`: the same plus four one-line fixes backed by our traces and the forum:
  heredoc for /tmp/repro.py (write_file rejects /tmp), python str.replace fallback after repeated edit_file
  failures (double-JSON escaping, D744272), no rerunning the same command (our loop traces), analyzer
  search_similar_code with k=3 and no broad class names (context overflow, D744577), and "a repro that does
  not show the problem is wrong, make the change anyway" (23% of our task runs ended in a deliberate empty patch,
  research/06_failure_analysis.md).

## 2026-10-03 post-update picture (research/10_public_notebooks_oct3.md)
The romanrozen bundle scores 0.08-0.10 for every team since the Sep 30 update (0.12-0.15 before); our 0.10 is the best
post-update sample. Likeliest cause: tool results now JSON-encoded once, measured edit_file failures 22% -> 62% (744272).
No public notebook scores above 0.12; the 0.17/0.24 teams use unpublished methods.
- `submission_top15_esc/`: clean bundle + ONE sentence in the Fix step telling the model how to read the JSON escapes
  (\" \n \\) and to write real characters in old_string/new_string. Compiles; sha df2f51d368cd.
- Final ranking uses the other ~50% of hidden tasks (private split, same 12 h run); pick 2 final submissions that
  are robust, not public-LB-lucky, and preferably different from each other.

## Local runs on Kaggle (organizers' harness, 4xL4, `scripts/make_kaggle_eval_cells.py`)
Same 10 dev tasks every time: fastapi_15661 15588 15589 15030, rich_4070 4077 4079, requests_7505 7502, httpx_3672.

| Run | Agent | Resolved | What the traces showed |
|---|---|---|---|
| 2026-09-29 | v3.1 anchor (813adeccab43) | 0/7 seen (run cut short) | Loops: the same grep repeated 10-18x (15661, 15030, 4079). `write_file` to /tmp rejected ("escapes workspace"), so repro.py landed in the patch (15588: files_changed 2). `read_file` with start_line malformed 4x (15588). Same file read 6-8x in full (15589, 4070). `edit_file` failed 7x in a row on a 3-line fix the agent had right (4077). `submit_patch` called 10x (4070). Garbled tool call hit the token limit, 3 nudges, no patch (15589). 15588's fix was close to gold but the message wording differed. |

| 2026-09-29 | v4 anchor (ff96a5620938) vs anchor-think (43382c9514eb), user's notebook, same 10 tasks | 0/10 and 0/10 | anchor: prompt fixes took (heredoc repro, sed views, python edit fallback, tests run) but the SAME command still repeats 12-25x (15030, 15589, 4070, 7502); 32 calls avg, 136 s. anchor-think: no loops but ~20 s per step, every task hit the 4-min cap, 8/10 no patch (exit -1). Neither is submittable. Next: thinking off + temperature 1.0 (anchor-t1) and a forced one-line 'Last result / Next' reflection before every call (v4.1 prompt). |

| 2026-09-29 | Kaggle run 1 (gemma-agent-eval-v4): v4 anchor vs anchor-think, 21 tasks (rich 12, fastapi 6, requests 2, httpx 1) | 0/21 vs **1/21** (rich_3718, 10 calls, 105 s) | Resources flat over 42 task-runs: RSS ~1.1 GB, 171 GB RAM free, disk unchanged, 0 leftover sandboxes, so the scorer's compute error is not a leak in our agent. anchor: 29 calls avg, 130 s, 13 empty patches. anchor-think: 19 calls avg, 230 s (15/21 hit the 4-min cap), 15 empty patches, but 6 substantive patches incl. rich_4070 1464 chars, fastapi_15280 5619 chars. Thinking on is slower but far more purposeful; solves need ~10 decisive steps. |

| 2026-09-29 | Kaggle run 2 (gemma-agent-eval-run2): v4.1 prompt ('Last result / Next' line), anchor T0.2 vs anchor-t1 T1.0/top_k 64, thinking off, same 21 tasks | 0/21 vs **1/21** (rich_4077, 17 calls, 70 s) | T1.0 writes far more real patches (12 vs 7 non-empty) at the same speed (160 s avg); T0.2 still loops (30 calls avg, 14 empty). Resources flat again. rich_4006 verification hung (exit 124, 519 s). Three variants now solve 1/21 each, on different tasks (think: 3718; t1: 4077). |

| 2026-09-29 | Kaggle run 3 (gemma-agent-eval-run3): anchor-t1-think (thinking on + T1.0, 4 min/35) vs anchor-t1-short (thinking off + T1.0 + short prompt, 3 min/20), same 21 tasks | **1/21** (rich_4077 again, 34 calls, 205 s) vs 0/21 | t1-think: 19 empty patches, 18/21 hit the cap; T1.0 makes thinking slower, not better. t1-short: fast (112 s, 16 calls), 12 real patches, 0 solves; 2 tasks ended with 0 tool calls. Across runs 1-3 every variant tops out at 1/21; the ceiling for prompt/sampling changes is reached. Decision: upload anchor-t1 v4.1 (c046adec745d); next lever is structural (analyzer-first sub-agent), then training. |

| 2026-09-30 | Kaggle run 4 (gemma-agent-eval-run4): analyzer-t1 (042cb1ab6a4b: anchor-t1 + mandatory first call to the read-only code_analyzer AgentTool, analyzer T1.0 / thinking off / 8-call cap, 4 min/40 calls/50 turns) vs anchor-t1 control (c046adec745d), same 21 tasks | **1/21** vs **1/21** (analyzer-t1: rich_3718; anchor-t1: fastapi_15589) | analyzer-t1 225 s avg, 25 calls, 12 empty; anchor-t1 189 s, 28 calls, 11 empty. The 8-call capped analyzer adds time and no solves; superseded by the top15 bundles. Previously:  First structural change. A SequentialAgent root was rejected: ADK injects a sub-agent's whole tool trace into the next agent's context as 'For context: [code_analyzer] called tool ...' messages (adk contents.py), while an AgentTool runs in its own session and returns only its report. The harness stores `problem_description` in session state, so the analyzer prompt template reads the task directly. |

| 2026-09-30 | Kaggle run 5 (gemma-agent-eval-run5): top15-plus (415316e3bdf7) vs public top15 bundle (89b4e91ee4ac), no eval_config, rich 8 / fastapi 4 / requests 2 | **2/14** (rich_3718, fastapi_15589) vs 1/14 (rich_3718) | Empty patches 4 vs 6. Mean 409 s vs 336 s, driven by one outlier (plus rich_3934: 1801 s, 219 calls); medians equal (~260 s). Both show 150-385-call loops on some tasks (fastapi_15661, rich_4079, rich_4070) with no call limit locally; the scorer's no-eval_config defaults evidently bound these, since the unmodified bundle scores 0.12-0.15 inside 12 h. Decision: upload top15-plus. |

v4 prompt answers each of these: sed -n views, one view per region, "empty search = answer", heredoc scratch files, edit_file retry protocol with a python fallback, submit once then stop, reuse the task's wording. anchor-think is the same prompt with thinking on.

## Notes on errors
- v3 error, likely causes: (1) no per-task time cap. The host said hidden tasks run one after another and a 12 h overrun errors the run. (2) The Kaggle sandbox is `subprocess`, with no memory, disk or process limits (`swegemma/sandbox/subprocess.py`), so a runaway agent command can take the notebook down. v3.1 guards against both. If v3.1 also errors, submit the unmodified official sample next to check the pipeline.

## Candidate experiments (one variable at a time)
- Thinking on (`include_thoughts: true`) vs off.
- Temperature 1.0 / top_k 64 (Gemma default) vs 0.2 / 40.
- Full submission.zip (analyzer sub-agent + skill) vs anchor.
- Keyword-to-entity search skill script (LocAgent / AutoCodeRover style).

## 2026-10-04 next candidate from the papers: code_search in the analyzer
LocAgent's ablation (-19 file accuracy without keyword-to-entity search) and Agentless (skeletons beat full files) are
the strongest untested paper results; our offline benchmark (research/07) has code_search vote-ranked Hit@1 43% vs grep
33% on all 129 dev tasks. Added as a STRUCTURAL change, not a coder rule (rule additions cost points, row 5 vs 6):
- skill `skills/code-search` (SKILL.md + scripts/code_search.py, no references/ so each call re-sends only ~19 KB),
  attached to the read-only `code_analyzer` only; one line added to prompts/analyzer.md. Coder prompt untouched.
- `submission_top15_cs/` = top15-esc + this (dist/top15-cs, sha f3c0e07a17ec).
- `submission_top15_cs_clean/` = clean top15 + this (dist/top15-cs-clean, sha 8244b02593be).
- Both compile with the official compiler. End-to-end through ADK's own skill wrapper (SkillToolset ->
  _SkillScriptCodeExecutor -> python3 /workspace/.adk_exec_*.py, mirroring adk_eval_core AdkSandboxCodeExecutor):
  find/outline/refs/miss all return status success, the temp exec file is removed, nothing is written to the
  workspace (index cache lives in /tmp), so patches are unaffected.
- Submit whichever matches the better base after row 7 scores (esc >= 0.10 -> top15-cs, else top15-cs-clean).

## 2026-10-05 runtime wall
top15-cs-clean exceeded Kaggle's 12 h runtime and got no score. agent_runner keeps the working-tree diff when a task hits
`max_time_minutes` (TimeoutError -> fallback `git diff` patch), so a per-task cap is safe.
- `submission_top15_cs_t6/` = top15-cs-clean + `eval_config.yaml` with only `max_time_minutes: 6` (12 h / ~120 tasks).
  dist/top15-cs-t6, sha 63271b243e02, compiles with the official compiler.
- LoRA: adapters load and route but have no effect on v28 vLLM (research/11); training paused.
- Diagnostic (Kaggle 4xL4, kernel gemma-diag-cs-t6, 3 dev tasks): rich_4077 resolved (37 calls, 93 s), but rich_4070 and
  requests_7505 ran the full 6 minutes with **0 coder tool calls and an empty patch** ("Agent exceeded session timeout").
  The coder's first action is the analyzer AgentTool; with the code-search skill the analyzer never returns, so the task
  burns its whole budget inside the sub-agent. On the scorer this happened on every task -> 0.00. The skill-in-AgentTool
  path is unusable as built; code_search stays out. Control top15-t6 (clean + cap only) goes in on 2026-10-07.

## Dev A/B 2026-10
| launched (UTC) | slug | bundle | tasks | result |
|---|---|---|---|---|
| 2026-10-24 00:05 | gemma-ab-tmo-s1 | rules-tmo ef60b9958531 | rich 48 + requests 13 | **17/61** vs rules run 1 16/61. Fixed 4 (rich_4070, rich_3944, rich_3882, rich_3480), broke 3 (rich_4075, rich_3470, rich_3278); sign p=1.0. Two of the fixes are hang tasks (3480, 3882): the timeout mechanism works. Mean 301 s vs 319 s, 34 vs 40 tasks at the 6-min cap (less runtime risk). The 3 broken ones already flipped between earlier rules/noan runs. |
| 2026-10-24 00:05 | gemma-ab-3runs-s1 | rules-3runs 0321cad7e32a | rich 48 + requests 13 | **18/61** vs rules run 1 16/61. Fixed 4 (rich_4079, rich_3882, rich_3676, rich_3480), broke 2 (rich_4075, rich_3470); sign p=0.69. rich_3676 and rich_4079 never solved by any earlier run. Mean 321 s, 39 at cap. |
| 2026-10-24 06:05 | gemma-ab-rules-s2 | rules c5583e56cb48 (rerun) | rich 48 + requests 13 | **15/61** (run 1: 16/61; the two runs disagree on 3 tasks). Mean 300 s, 35 at cap. Baseline mean 15.5. tmo vs run 2: fixed 3 broke 1 (p=0.62). 3runs vs run 2: fixed 3 broke 0 (p=0.25). |
| not run | gemma-ab-tmo3runs-s1 | tmo-3runs 106b3bb51dfe (both changes) | rich 48 + requests 13 | weekly GPU quota used up on 2026-10-24 12:05; retry after the next reset |
Baseline: kaggle_out/rich-rules (rules, 16/61). Next: gemma-ab-rules-s2 (rules rerun) once a session frees up.

## Queue from 2026-11-09 (submitted one after another, next one as soon as the previous scores)
Each bundle builds on the one before it (gsample builds on safe, so it keeps the 8-min cap).

| Order | Bundle dir | sha256 (12) | Change | Targets |
|---|---|---|---|---|
| 1 (**0.20**) | submission_public024_tail | 4337e63512c4 | public024 + test output piped through `2>&1 \| tail -n 40` | wrong fix in the right file (test summary cut by the 5k limit) |
| 2 | submission_public024_safe | 1bcac3691b29 | tail + graph tools removed, warning about files reset before grading, "only the last submit_patch is graded" | wasted calls, lost edits |
| 3 | submission_public024_9min | 6bb0e3f7fe04 | safe + 9-min cap (risk: 12 h limit) | the 40/61 time-capped tasks |
| ~~4~~ | submission_public024_gsample | eaa46e986ad8 | safe (8 min) + temperature 1.0, top_k 64 | dropped 2026-11-09: settings tweaks never moved the score |
| 4 | submission_public024_vis | da7a733e9f0f | safe (8 min) + every command kept under the 5k cut: searches `\| head -n 30`, python -c repro `timeout 20 ... \| tail -n 30`, final check `git diff --stat && git diff \| head -n 150` | same mechanism as tail (0.20), widened |
| 5 | submission_public024_edit1 | 4831dc5f7889 | vis + heredoc Python replace right after the FIRST failed edit_file (was after two) | edit_file retry loops (forum 756607: ~28% old_string failures) |

### Queue revised 2026-11-09 (checked against all 38 past tries)
- edit1 DROPPED: the edit-failure fallback was already tried twice (row 4: 0.05, row 24: 0.13) and the forum team (756607) also scored lower with their edit fix.
- safe alone and 9min-on-safe DROPPED as separate slots: vis already contains tail + safe, so testing them apart wastes slots.
- New order: 1 vis (da7a733e9f0f), 2 vis9 = vis + 9-min cap (see sha in routine), 3 second run of whichever of tail/vis/vis9 is best.

## 2026-11-25 review of all 51 rows (what works, what fails)
Scores as tasks of 58. Family means: public024 base without tail (public024, cap4k, vis-pin, notes, testread,
earlyedit) 0.15, 0.15, 0.17, 0.15, 0.13, 0.18 = mean 0.155 (~9 tasks). Tail family (tail, tail-r2, vis, vis-r2)
0.20, 0.17, 0.20, 0.18 = mean 0.19 (~11 tasks). Difference ~2 tasks over 4 vs 6 runs: the one prompt change
that clearly lifted the level.
- Worked: fitting 12 h (6-8 min, 28 calls); coder thinking on (+2-3 tasks, rows 12-16); dropping the analyzer
  (same score, simpler); the public 0.24 base; keeping test output visible (tail -n 40 / head under the 5k cut).
- Failed: every added behaviour rule (rows 7, 19-27, 30, 34-36, 41, 45, 47; 0-3 tasks lower, never higher);
  sampling tweaks (T 0.3, T 1.0, think 2k); more calls or minutes (no gain, 5 runtime losses: rows 8, 22, 28, 40, 46);
  12B model; dev-set counts as a predictor (row 27 best on dev, worst on Kaggle).
- Leaderboard: 18 of the top 20 sit at 0.24 = the same public bundle on a lucky draw (it scored 0.15 for us).
  A lucky public draw does not raise the private score; the final picks should be the bundles with the best
  mean (tail, vis), whatever the remaining draws show.

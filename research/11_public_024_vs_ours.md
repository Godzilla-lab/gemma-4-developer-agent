# Public LB 0.24 notebook vs our best (0.12), 2026-10-14

Source: honghanhhh/gemma-4-baseline-lb-0-24 (built on flexonafft budget-aware v2, 0.22) and
verracodeguacas/gemma-4-agent-budget-fit-single-agent. Both were last run on 2026-10-11.

| Setting | Public 0.24 | Ours, top15-t6-think (0.12) |
|---|---|---|
| Agents | one agent | main agent plus a `code_analyzer` sub-agent (agent_tool) |
| Time per task | 8 min | 6 min |
| Tool calls / turns | 28 / 80 | no cap |
| `timeout_seconds` | 240 (also the scoring pytest timeout) | unset (harness default of 300) |
| Thinking | 4096, include_thoughts true | 1024, include_thoughts true (analyzer: 4096, off) |
| top_k | unset | 40 |
| Graph tools | listed, but the prompt forbids them | used only by the analyzer |
| Prompt | about 6 KB procedure with a call plan: read in calls 1-8, **edit by call 12**, verify in calls 13-20, then `git status --short && git diff` and submit | 2.5 KB |
| Prompt rules we lack | parallel implementations (sync/async, Client/AsyncClient, `__all__`); edit `docs_src/` for FastAPI; never conclude "no change"; heredoc fallback after 2 failed edits; scratch files go in /tmp | none |

verracodeguacas reports (from 129 local runs) that runs with no source edit by call 12 fail 87% of the
time, and that only about half of the eventual fixes are in place after 4 minutes.

Biggest structural difference: the sub-agent. Every analyzer call spends time on a second
context, and we have a 6 min cap with no "edit by call N" pressure. The failure-analysis buckets
(NO_EDIT / TIMEOUT_NOEDIT vs WRONG_FIX) will show whether that is where our tasks are lost.

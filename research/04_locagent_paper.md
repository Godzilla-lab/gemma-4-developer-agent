# LocAgent: Graph-Guided LLM Agents for Code Localization (full paper read)

Chen, Tang, Deng et al. (Yale, USC, Stanford, All Hands AI). arXiv 2503.09089v2, ACL 2025. Code: github.com/gersteinlab/LocAgent.
Source: the full PDF, 18 pages, read end to end. Every number below comes from the paper's tables.

## What it is
LocAgent is a localization-only agent. It turns a repo into a directed heterogeneous graph:
- **Nodes:** directory, file, class and function.
- **Edges:** contain, import, invoke and inherit.

It gives an LLM three tools over that graph:

| Tool | Input | Output |
| --- | --- | --- |
| **SearchEntity** | keywords | matching entities with code. Uses a hierarchical index: exact entity ID, then entity name, then BM25 over entity IDs, then BM25 over code chunks |
| **TraverseGraph** | start entities, direction, hops, entity types, relation types | a subgraph, printed as an indented tree |
| **RetrieveEntity** | entity IDs | full code with file path and line numbers |

Entities are named `path/file.py:Class.method`.

## Key results
**SWE-bench Lite localization (Table 4):**

| Method | File Acc@5 | Function Acc@10 |
| --- | --- | --- |
| BM25 | 61.7% | 36.9% |
| CodeRankEmbed, best embedding model | 84.7% | 58.8% |
| Agentless (Claude-3.5) | 79.6% | 58.8% |
| SWE-agent (Claude-3.5) | 90.2% | 64.6% |
| OpenHands (Claude-3.5) | 90.2% | 70.1% |
| LocAgent + Qwen2.5-Coder-32B fine-tuned | 92.7% | 77.0% |
| LocAgent + Claude-3.5 | 94.2% | 77.4% |

- **Downstream repair (Table 8):** better localization raised Pass@1 only slightly, from 26.3% to 27.9%. Pass@10 rose from 33.6% to 37.6%. **Localization is necessary but not sufficient**, and the edit step still limits results.
- **Efficiency (Table 5):** the fine-tuned 32B model used 9 rounds at $0.09 per task, Claude-3.5 used 7 rounds. OpenHands used 13–15 rounds.

## Ablation (Table 6, fine-tuned Qwen-7B)

| Setting | File Acc@5 | Module Acc@10 | Function Acc@10 |
| --- | --- | --- | --- |
| Full | 88.3 | 82.9 | 71.5 |
| **w/o SearchEntity** | **69.0** | **61.3** | **53.3** |
| w/o BM25 index | 75.2 | 69.0 | 60.2 |
| w/o TraverseGraph | 86.1 | 78.5 | 66.1 |
| contain relation only | 86.5 | 79.6 | 66.4 |
| hops fixed to 1 | 86.9 | 80.3 | 66.8 |
| w/o RetrieveEntity | 87.6 | 81.4 | 69.3 |

**Takeaway:** keyword-to-entity search is by far the most valuable piece, costing −19 points of file accuracy when removed. Graph traversal adds only +2 points at file level, though +5 at function level, and multi-hop helps function-level accuracy most. That matches our plan: **grep and entity search first, graph second**, and graph for finding the exact function and its siblings.

## Tool output design (Appendix A)
- **SearchEntity output adapts to the match count:**
  - ≤ 3 matches: full code.
  - More than 3: just the entity IDs ("fold"), plus a hint to refine the query.
  - Files over 300 lines: a skeleton ("preview": class and def lines with `...` bodies).
- **TraverseGraph output format matters (Table 9, 37 hard samples):**
  - An indented tree with full entity IDs and explicit relation names (`├── invokes ── path:func`) was best: file Acc@3 79.4 vs 67.6 for row adjacency lists.
  - Adding every node's attributes made results *worse* (noise).

## Training (Section 3.3, Appendix C.1.3)
- **Data:** 433 successful Claude-3.5 trajectories on the SWE-bench *training* split, plus 335 successful trajectories from the model's own first fine-tune (self-improvement). About 768 samples in total.
- **Method:** LoRA SFT, 5 epochs, learning rate 2e-4, max 128k tokens.
- **Results:** the 32B model roughly matches Claude-3.5. The original 7B model was poor because of weak tool use; after fine-tuning it matches GPT-4o.
- **Inference:** temperature 1.0, 2 runs, reranked by mean reciprocal rank.

## The localization prompt (Appendix D, Figure 8), in short
1. **Categorize the problem statement:** description, error trace, repro code, extra context. Extract keywords and modules.
2. **Link keywords to real entities.** Tell apart modules with similar names.
3. **Reconstruct the execution flow:** entry points, then the call chain, then where the behaviour breaks. For feature requests, *where new behaviour, fields or modules must be added*.
4. **List locations to modify,** including upstream and downstream dependencies and edge cases. Output `path:Qualified.name` items ranked by importance, about 5 files.

## What we take from it
1. **Analyzer prompt.** Adopt the 4-step method and the `path:Qualified.name` ranked output (done in `sub_agents/prompts/code_analyzer.md`).
2. **Build a SearchEntity-style skill script** (`find_entities.py`). It would do an AST index of `/workspace` (covering async functions, which the provided graph lacks), name lookup, then BM25 fallback, with fold/preview/full output by match count. This is the single most valuable localization tool in the ablation, and our harness only has `grep` plus a symbol-name-only `search_similar_code`. **Blocked on** confirming the `run_skill_script` call signature (need `sample_submission/`).
3. **Keep graph tools for expansion,** not first search. Expect function-level gains (finding the second hunk, siblings), not file-level ones.
4. **Training later.** About 800 filtered trajectories with LoRA were enough for a 32B model to match a frontier model at localization. Self-generated successful trajectories count as valid data (no teacher needed for round 2).
5. **Temperature 1.0** was used for inference. Consistent with the Gemma model card default (1.0 / 0.95 / 64). Worth an A/B against our 0.3.

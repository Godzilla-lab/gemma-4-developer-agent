#!/usr/bin/env python3
"""Compile a submission with the OFFICIAL competition compiler.

Runs the exact call swegemma's agent_runner makes before every task
(`adk_submission.compile_submission`), with the competition's limits and
generation constraints (copied from swegemma.config.build_submission_limits)
and stub versions of the 9 harness tools. If this passes, the harness can
build our agent; it says nothing about how well the agent solves tasks.

Setup (once): install the organizers' wheelhouse into a Python 3.11+ venv.
    kaggle datasets download metric/gemma-4-developer-agent-wheelhouse \
        -f adk_submission-0.2.11-py3-none-any.whl -f google_adk-1.36.1-py3-none-any.whl \
        -f google_genai-2.11.0-py3-none-any.whl -p .wheelhouse
    python3 -m venv .harnessenv
    .harnessenv/bin/pip install .wheelhouse/google_genai-*.whl .wheelhouse/google_adk-*.whl litellm
    .harnessenv/bin/pip install --no-deps .wheelhouse/adk_submission-*.whl

Usage:
    .harnessenv/bin/python scripts/compile_with_harness.py dist/anchor.zip [--show-skill-tools]
"""
from __future__ import annotations

import argparse
import asyncio
import shutil
import sys
import tempfile
from pathlib import Path


def _stub_tools() -> dict:
    # Signatures match swegemma/tools/*.py; bodies are never called.
    def run_command(command: str) -> str: return ""
    def submit_patch() -> str: return ""
    def get_status() -> str: return ""
    def read_file(filepath: str, start_line: int | None = None, end_line: int | None = None) -> str: return ""
    def edit_file(filepath: str, old_string: str, new_string: str, allow_multiple: bool = False) -> str: return ""
    def write_file(filepath: str, content: str) -> str: return ""
    def get_code_neighbors(node: str, edge_type: str | None = None, max_neighbors: int = 50) -> str: return ""
    def search_similar_code(query: str, k: int = 10) -> str: return ""
    def get_code_subgraph(nodes: list[str]) -> str: return ""
    fns = [run_command, submit_patch, get_status, read_file, edit_file, write_file,
           get_code_neighbors, search_similar_code, get_code_subgraph]
    return {f.__name__: f for f in fns}


def _limits():
    from adk_submission import GenerationConstraints, NumericRange, SubmissionLimits
    limits = SubmissionLimits(
        max_total_size_bytes=3 * 1024**3, max_yaml_size_bytes=50 * 1024**2,
        max_skill_size_bytes=50 * 1024**2, max_file_count=10_000, max_yaml_files=1_000,
        max_instruction_chars=1_000_000, max_total_instruction_chars=10_000_000,
        max_agents=500, max_sub_agent_depth=50, max_skills=1_000, max_loop_iterations=500,
        allowed_file_extensions=frozenset({'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}),
        adapter_extensions=frozenset({'.safetensors'}))
    gen = GenerationConstraints(
        allowed_fields=None, max_output_tokens=NumericRange(1, 32768),
        thinking_budget=NumericRange(0, 32768),
        defaults={'max_output_tokens': 16384, 'thinking_config': {'thinking_budget': 4096}})
    return limits, gen


def _describe(agent, depth: int = 0) -> None:
    pad = '  ' * depth
    print(f"{pad}- {type(agent).__name__} '{agent.name}'")
    tools = getattr(agent, 'tools', []) or []
    if tools:
        names = [getattr(t, 'name', None) or getattr(t, '__name__', type(t).__name__) for t in tools]
        print(f"{pad}  tools: {names}")
    gcc = getattr(agent, 'generate_content_config', None)
    if gcc is not None:
        print(f"{pad}  generate_content_config: {gcc.model_dump(exclude_none=True)}")
    instr = getattr(agent, 'instruction', None)
    if isinstance(instr, str):
        print(f"{pad}  instruction: {len(instr):,} chars")
    for t in tools:
        inner = getattr(t, 'agent', None)
        if inner is not None:
            print(f"{pad}  agent_tool '{t.name}' skip_summarization={getattr(t, 'skip_summarization', None)}")
            _describe(inner, depth + 2)
    for sub in getattr(agent, 'sub_agents', None) or []:
        _describe(sub, depth + 1)


async def _skill_tools(agent) -> None:
    from google.adk.tools.base_toolset import BaseToolset
    for t in agent.tools:
        if isinstance(t, BaseToolset):
            for tool in await t.get_tools():
                print(f"  skill tool: {tool.name}: {(tool.description or '').splitlines()[0][:120]}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission", help="submission directory or .zip")
    parser.add_argument("--show-skill-tools", action="store_true")
    args = parser.parse_args(argv)

    from adk_submission import ModelRegistry, compile_submission
    from google.adk.models.lite_llm import LiteLlm

    src = Path(args.submission)
    tmp = None
    if src.suffix == ".zip":
        tmp = Path(tempfile.mkdtemp())
        shutil.unpack_archive(src, tmp)
        src = tmp
    models = ModelRegistry()
    models.register('gemma-4-31b-it-qat-w4a16-ct',
                    LiteLlm(model='openai/gemma-4-31b-it-qat-w4a16-ct', api_base='http://127.0.0.1:8000/v1'))
    limits, gen = _limits()
    try:
        agent = compile_submission(submission_dir=src, tool_registry=_stub_tools(), model_registry=models,
                                   limits=limits, generation_constraints=gen)
    except Exception as exc:  # noqa: BLE001 - show any compile failure
        print(f"COMPILE FAILED: {type(exc).__name__}: {exc}")
        return 1
    finally:
        if tmp is not None and not args.show_skill_tools:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"COMPILED OK with the official adk_submission compiler: {args.submission}")
    _describe(agent)
    if args.show_skill_tools:
        asyncio.run(_skill_tools(agent))
    return 0


if __name__ == "__main__":
    sys.exit(main())

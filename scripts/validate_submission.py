#!/usr/bin/env python3
"""Offline validator for a competition submission directory.

Re-implements the checks documented in HARNESS_README.md (sections 2-3) so a
broken submission fails here instead of after an upload. It is stricter than
the harness in a few places (flagged as warnings) where a mistake would not
crash compilation but would quietly hurt the score.

Usage:
    python3 scripts/validate_submission.py [submission_dir]
Exit code 0 when there are no errors.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# --- Limits from HARNESS_README.md -------------------------------------------
ROOT_CONFIG_NAMES = ("agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml")
EVAL_CONFIG_NAME = "eval_config.yaml"
SKILL_SUBDIRS = {"references", "assets", "scripts"}
EVAL_CONFIG_KEYS = {"timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns"}
ALLOWED_MODEL = "gemma-4-31b-it-qat-w4a16-ct"  # the default variant
# 12B QAT also runs on the scorer: Gluzdov's public bundle declared it and scored 0.18 (research/12).
ALLOWED_MODELS = {ALLOWED_MODEL, "gemma-4-12b-it-qat-w4a16-ct"}
MODEL_PREFIXES = ("openai/", "google/", "hosted_vllm/", "custom/")
ALLOWED_EXTENSIONS = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
MAX_TOTAL_BYTES = 3 * 1024**3  # strictly less than this
MAX_FILE_COUNT = 10_000
MAX_YAML_FILES = 1_000
MAX_YAML_BYTES = 50 * 1024**2
MAX_SKILL_BYTES = 50 * 1024**2
MAX_INSTRUCTION_CHARS = 1_000_000
MAX_TOTAL_INSTRUCTION_CHARS = 10_000_000
MAX_AGENTS = 500
MAX_DEPTH = 50
MAX_INCLUDE_DEPTH = 10
MAX_LOOP_ITERATIONS = 500
MAX_TOKENS = 32_768
MAX_LORAS = 8
MAX_LORA_RANK = 128

AGENT_CLASSES = {"LlmAgent", "SequentialAgent", "ParallelAgent", "LoopAgent"}
HARNESS_TOOLS = {
    "run_command", "submit_patch", "get_status",
    "read_file", "edit_file", "write_file",
    "get_code_neighbors", "search_similar_code", "get_code_subgraph",
}
# Tools ADK adds for skills; listed in the competition overview.
SKILL_TOOLS = {"run_skill_script", "load_skill_resource", "load_skill"}
GEN_ALLOWED_FIELDS = {
    "temperature", "top_p", "top_k", "max_output_tokens", "presence_penalty",
    "frequency_penalty", "stop_sequences", "response_mime_type", "seed", "thinking_config",
}
GEN_BANNED_FIELDS = {"tools", "system_instruction", "http_options", "safety_settings", "response_schema"}
THINKING_FIELDS = {"thinking_budget", "thinking_level", "include_thoughts"}
THINKING_LEVELS = {"MINIMAL", "LOW", "MEDIUM", "HIGH", "NONE"}
# Session state the harness always sets. `hints` is only set when non-empty.
ALWAYS_STATE = {"problem_description"}
JUNK_NAMES = {".DS_Store", "Thumbs.db"}
JUNK_DIRS = {"__pycache__", ".ipynb_checkpoints"}

# ADK instruction templating: {name} or {name?}; non-identifiers are left alone.
TEMPLATE_RE = re.compile(r"{+([^{}]*)}+")
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
STATE_PREFIXES = ("app:", "user:", "temp:")


class PathTraversalError(Exception):
    pass


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


# --- File collection ---------------------------------------------------------
def iter_submission_files(root: Path):
    """Every file that would be packaged, skipping editor/OS junk."""
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part in JUNK_DIRS for part in rel.parts) or path.name in JUNK_NAMES:
            continue
        if path.is_symlink() or path.is_file():
            yield path


# --- Sandboxed YAML with !include --------------------------------------------
def safe_resolve(base_dir: Path, rel: str, root: Path) -> Path:
    if not isinstance(rel, str) or not rel:
        raise PathTraversalError(f"empty or non-string path: {rel!r}")
    if "\x00" in rel:
        raise PathTraversalError(f"null byte in path: {rel!r}")
    p = Path(rel)
    if p.is_absolute() or rel.startswith(("/", "\\")):
        raise PathTraversalError(f"absolute path not allowed: {rel}")
    # `..` is fine while the path stays inside the root: the official
    # sample_submission includes `../prompts/analyzer.md` from sub_agents/.
    target = Path(os.path.normpath(base_dir / p))
    if target != root and root not in target.parents:
        raise PathTraversalError(f"path escapes submission root: {rel}")
    # Reject symlinks anywhere between the root and the target.
    cur = target
    while cur != root and root in cur.parents:
        if cur.is_symlink():
            raise PathTraversalError(f"symlink not allowed: {cur.relative_to(root)}")
        cur = cur.parent
    resolved = target.resolve()
    if resolved != root.resolve() and root.resolve() not in resolved.parents:
        raise PathTraversalError(f"path escapes submission root: {rel}")
    return target


def load_yaml(path: Path, root: Path, _stack: tuple[Path, ...] = (), seen: set[Path] | None = None):
    """Load YAML, expanding `!include` relative to the including file.

    Every file read (this one and its includes) is added to `seen` if given.
    """
    if seen is not None:
        seen.add(path.resolve())
    if len(_stack) > MAX_INCLUDE_DEPTH:
        raise ValueError(f"!include depth exceeds {MAX_INCLUDE_DEPTH}: {path.relative_to(root)}")
    if path.resolve() in {p.resolve() for p in _stack}:
        raise ValueError(f"!include cycle at {path.relative_to(root)}")
    stack = _stack + (path,)

    class Loader(yaml.SafeLoader):
        pass

    def include(loader: yaml.SafeLoader, node: yaml.Node):
        rel = loader.construct_scalar(node)
        target = safe_resolve(path.parent, rel, root)
        if not target.is_file():
            raise FileNotFoundError(f"!include target not found: {rel} (from {path.relative_to(root)})")
        if target.suffix in (".md", ".txt"):
            if seen is not None:
                seen.add(target.resolve())
            return target.read_text(encoding="utf-8")
        if target.suffix in (".yaml", ".yml"):
            return load_yaml(target, root, stack, seen)
        raise ValueError(f"!include only supports .md/.txt/.yaml/.yml: {rel}")

    Loader.add_constructor("!include", include)
    if path.stat().st_size > MAX_YAML_BYTES:
        raise ValueError(f"YAML file too large: {path.relative_to(root)}")
    with path.open(encoding="utf-8") as f:
        return yaml.load(f, Loader=Loader)  # noqa: S506 - SafeLoader subclass


# --- Checks ------------------------------------------------------------------
def normalize_model(name: str) -> str:
    for prefix in MODEL_PREFIXES:
        if name.startswith(prefix):
            return name[len(prefix):]
    return name


def check_files(root: Path, rep: Report) -> None:
    total = count = yaml_count = 0
    for path in iter_submission_files(root):
        rel = path.relative_to(root)
        if path.is_symlink():
            rep.error(f"symlink not allowed: {rel}")
            continue
        count += 1
        total += path.stat().st_size
        if path.suffix not in ALLOWED_EXTENSIONS:
            rep.error(f"file type not allowed ({path.suffix or 'no extension'}): {rel}")
        if path.suffix in (".yaml", ".yml"):
            yaml_count += 1
    for path in root.rglob("*"):
        if path.is_symlink() and path.is_dir():
            rep.error(f"symlinked directory not allowed: {path.relative_to(root)}")
    if total >= MAX_TOTAL_BYTES:
        rep.error(f"total size {total:,} bytes must be < {MAX_TOTAL_BYTES:,} (3 GiB)")
    if count > MAX_FILE_COUNT:
        rep.error(f"{count} files exceeds limit of {MAX_FILE_COUNT}")
    if yaml_count > MAX_YAML_FILES:
        rep.error(f"{yaml_count} YAML files exceeds limit of {MAX_YAML_FILES}")


def find_root_config(root: Path, rep: Report) -> Path | None:
    found = [root / n for n in ROOT_CONFIG_NAMES if (root / n).is_file()]
    if not found:
        rep.error(f"missing root config: one of {', '.join(ROOT_CONFIG_NAMES)}")
        return None
    if len(found) > 1:
        rep.error(f"multiple root configs: {', '.join(p.name for p in found)}")
        return None
    return found[0]


def check_generation_config(cfg, where: str, rep: Report) -> None:
    if cfg is None:
        return
    if not isinstance(cfg, dict):
        rep.error(f"{where}: generate_content_config must be a mapping")
        return
    for key in cfg:
        if key in GEN_BANNED_FIELDS:
            rep.error(f"{where}: generate_content_config.{key} is not allowed")
        elif key not in GEN_ALLOWED_FIELDS:
            rep.error(f"{where}: unknown generate_content_config field '{key}'")
    mot = cfg.get("max_output_tokens")
    if mot is not None and not (isinstance(mot, int) and 1 <= mot <= MAX_TOKENS):
        rep.error(f"{where}: max_output_tokens must be an int in 1..{MAX_TOKENS}")
    temp = cfg.get("temperature")
    if temp is not None and not (isinstance(temp, (int, float)) and temp >= 0):
        rep.error(f"{where}: temperature must be >= 0")
    top_p = cfg.get("top_p")
    if top_p is not None and not (isinstance(top_p, (int, float)) and 0 <= top_p <= 1):
        rep.error(f"{where}: top_p must be in 0..1")
    top_k = cfg.get("top_k")
    if top_k is not None and not (isinstance(top_k, int) and top_k >= 1):
        rep.error(f"{where}: top_k must be an int >= 1")
    tc = cfg.get("thinking_config")
    if tc is None:
        return
    if not isinstance(tc, dict):
        rep.error(f"{where}: thinking_config must be a mapping")
        return
    for key in tc:
        if key not in THINKING_FIELDS:
            rep.error(f"{where}: unknown thinking_config field '{key}'")
    budget = tc.get("thinking_budget")
    if budget is not None and not (isinstance(budget, int) and 1 <= budget <= MAX_TOKENS):
        rep.error(f"{where}: thinking_budget must be an int in 1..{MAX_TOKENS}")
    level = tc.get("thinking_level")
    if level is not None and str(level).upper() not in THINKING_LEVELS:
        rep.error(f"{where}: thinking_level must be one of {sorted(THINKING_LEVELS)}")
    if "include_thoughts" in tc and not isinstance(tc["include_thoughts"], bool):
        rep.error(f"{where}: include_thoughts must be true or false")
    if isinstance(mot, int) and isinstance(budget, int) and budget >= mot:
        rep.warn(f"{where}: thinking_budget ({budget}) >= max_output_tokens ({mot}); "
                 "tool calls may be truncated")


def check_instruction_templates(text: str, where: str, output_keys: set[str], rep: Report) -> None:
    """ADK replaces {name} from session state and raises if the key is missing."""
    for match in TEMPLATE_RE.finditer(text):
        inner = match.group(1).strip()
        optional = inner.endswith("?")
        name = inner.rstrip("?")
        for prefix in STATE_PREFIXES:
            if name.startswith(prefix):
                name = name[len(prefix):]
        if name.startswith("artifact.") or not IDENT_RE.match(name):
            continue  # not a state variable; ADK leaves it as-is
        if optional or name in ALWAYS_STATE:
            continue
        if name == "hints":
            rep.error(f"{where}: '{{hints}}' is only set when a task has hints; use '{{hints?}}'")
        elif name in output_keys:
            rep.warn(f"{where}: '{{{name}}}' comes from an output_key and is missing until "
                     f"that agent runs; consider '{{{name}?}}'")
        else:
            rep.error(f"{where}: '{{{name}}}' is not in session state and will raise at runtime; "
                      f"use '{{{name}?}}' or avoid braces")


@dataclass
class Agent:
    where: str
    cfg: dict
    base_dir: Path
    depth: int


def resolve_config_path(ref, base_dir: Path, root: Path, where: str, rep: Report) -> Path | None:
    if not isinstance(ref, dict) or "config_path" not in ref:
        rep.error(f"{where}: expected a mapping with 'config_path'")
        return None
    rel = ref["config_path"]
    if isinstance(rel, str) and ".." in Path(rel).parts:
        rep.error(f"{where}: config_path may not contain '..' (adk_submission rejects it): {rel}")
        return None
    try:
        target = safe_resolve(base_dir, rel, root)
    except PathTraversalError as exc:
        rep.error(f"{where}: {exc}")
        return None
    if not target.is_file() and base_dir != root:
        # Fall back to the submission root, the documented examples' convention.
        try:
            alt = safe_resolve(root, rel, root)
        except PathTraversalError:
            alt = None
        if alt is not None and alt.is_file():
            rep.warn(f"{where}: config_path '{rel}' only resolves from the submission root")
            target = alt
    if not target.is_file():
        rep.error(f"{where}: config_path not found: {rel}")
        return None
    return target


def collect_agents(root_cfg: Path, root: Path, rep: Report, seen: set[Path] | None = None) -> list[Agent]:
    agents: list[Agent] = []

    def visit(cfg, where: str, base_dir: Path, depth: int, stack: tuple[Path, ...]) -> None:
        if depth > MAX_DEPTH:
            rep.error(f"{where}: nesting deeper than {MAX_DEPTH}")
            return
        if not isinstance(cfg, dict):
            rep.error(f"{where}: agent config must be a mapping")
            return
        agents.append(Agent(where, cfg, base_dir, depth))

        def load_ref(ref, label: str) -> None:
            target = resolve_config_path(ref, base_dir, root, f"{where} {label}", rep)
            if target is None:
                return
            if target.resolve() in {p.resolve() for p in stack}:
                rep.error(f"{where} {label}: agent reference cycle via {target.relative_to(root)}")
                return
            try:
                child = load_yaml(target, root, seen=seen)
            except Exception as exc:  # noqa: BLE001 - report every load failure
                rep.error(f"{target.relative_to(root)}: {exc}")
                return
            visit(child, str(target.relative_to(root)), target.parent, depth + 1, stack + (target,))

        for i, tool in enumerate(cfg.get("tools") or []):
            if isinstance(tool, dict) and "agent_tool" in tool:
                load_ref(tool["agent_tool"], f"tools[{i}].agent_tool")
            elif isinstance(tool, dict):
                visit(tool, f"{where} tools[{i}] (inline agent)", base_dir, depth + 1, stack)
        for i, sub in enumerate(cfg.get("sub_agents") or []):
            if isinstance(sub, dict) and "config_path" in sub:
                load_ref(sub, f"sub_agents[{i}]")
            else:
                visit(sub, f"{where} sub_agents[{i}] (inline agent)", base_dir, depth + 1, stack)

    try:
        cfg = load_yaml(root_cfg, root, seen=seen)
    except Exception as exc:  # noqa: BLE001
        rep.error(f"{root_cfg.name}: {exc}")
        return agents
    visit(cfg, root_cfg.name, root, 0, (root_cfg,))
    return agents


def check_skill(skill_rel, where: str, base_dir: Path, root: Path, rep: Report) -> None:
    if isinstance(skill_rel, str) and ".." in Path(skill_rel).parts:
        rep.error(f"{where}: skill path may not contain '..' (adk_submission rejects it): {skill_rel}")
        return
    try:
        skill_dir = safe_resolve(base_dir, skill_rel, root)
    except PathTraversalError as exc:
        rep.error(f"{where}: skill {exc}")
        return
    if not skill_dir.is_dir():
        rep.error(f"{where}: skill directory not found: {skill_rel}")
        return
    manifest = skill_dir / "SKILL.md"
    if not manifest.is_file():
        rep.error(f"{where}: {skill_rel} has no SKILL.md")
        return
    text = manifest.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    meta = None
    if m:
        try:
            meta = yaml.safe_load(m.group(1))
        except yaml.YAMLError as exc:
            rep.error(f"{skill_rel}/SKILL.md: bad frontmatter: {exc}")
            return
    if not isinstance(meta, dict) or not meta.get("name"):
        rep.error(f"{skill_rel}/SKILL.md: frontmatter must define 'name'")
        return
    if meta["name"] != skill_dir.name:
        rep.warn(f"{skill_rel}/SKILL.md: name '{meta['name']}' differs from directory '{skill_dir.name}'")
    if not meta.get("description"):
        rep.warn(f"{skill_rel}/SKILL.md: add a 'description' so the agent knows when to use it")
    # ADK 1.36.1 (google/adk/skills/_utils.py) only loads these subdirectories;
    # anything else (e.g. `resources/`) is silently invisible to the model.
    for sub in sorted(p for p in skill_dir.iterdir() if p.is_dir() and p.name not in JUNK_DIRS):
        if sub.name not in SKILL_SUBDIRS:
            rep.error(f"{skill_rel}/{sub.name}/: ADK only loads {sorted(SKILL_SUBDIRS)}; "
                      "files here are never visible to the agent")
    size = sum(p.stat().st_size for p in skill_dir.rglob("*") if p.is_file())
    if size > MAX_SKILL_BYTES:
        rep.error(f"{skill_rel}: skill directory is {size:,} bytes (limit {MAX_SKILL_BYTES:,})")


def check_adapter(name, where: str, root: Path, rep: Report) -> None:
    if not isinstance(name, str) or not IDENT_RE.match(name.replace("-", "_")):
        rep.error(f"{where}: invalid adapter name {name!r}")
        return
    adir = root / "adapters" / name
    if not adir.is_dir():
        rep.error(f"{where}: adapter '{name}' not found under adapters/")
        return
    cfg_path = adir / "adapter_config.json"
    if not cfg_path.is_file():
        rep.error(f"adapters/{name}: missing adapter_config.json")
    if not (adir / "adapter_model.safetensors").is_file():
        rep.error(f"adapters/{name}: missing adapter_model.safetensors")
    if cfg_path.is_file():
        try:
            rank = json.loads(cfg_path.read_text(encoding="utf-8")).get("r")
        except json.JSONDecodeError as exc:
            rep.error(f"adapters/{name}/adapter_config.json: invalid JSON: {exc}")
            return
        if isinstance(rank, int) and rank > MAX_LORA_RANK:
            rep.error(f"adapters/{name}: LoRA rank {rank} exceeds max_lora_rank {MAX_LORA_RANK}")


def check_agents(agents: list[Agent], root: Path, rep: Report) -> None:
    if len(agents) > MAX_AGENTS:
        rep.error(f"{len(agents)} agents exceeds limit of {MAX_AGENTS}")
    output_keys = {a.cfg["output_key"] for a in agents if isinstance(a.cfg.get("output_key"), str)}
    models: set[str] = set()
    adapters: set[str] = set()
    names: dict[str, str] = {}
    total_instr = 0

    for a in agents:
        cfg, where = a.cfg, a.where
        cls = cfg.get("agent_class", "LlmAgent")
        if cls not in AGENT_CLASSES:
            rep.error(f"{where}: unknown agent_class '{cls}'")
            continue
        name = cfg.get("name")
        if not isinstance(name, str) or not IDENT_RE.match(name):
            rep.error(f"{where}: 'name' must be an identifier (letters, digits, underscore)")
        elif name in names and names[name] != where:
            rep.warn(f"{where}: agent name '{name}' is also used by {names[name]}")
        else:
            names[name] = where

        if cls != "LlmAgent":
            if cls == "LoopAgent":
                it = cfg.get("max_iterations", 500)
                if not (isinstance(it, int) and 1 <= it <= MAX_LOOP_ITERATIONS):
                    rep.error(f"{where}: max_iterations must be in 1..{MAX_LOOP_ITERATIONS}")
            if not cfg.get("sub_agents"):
                rep.error(f"{where}: {cls} needs sub_agents")
            continue

        model = cfg.get("model")
        if not isinstance(model, str) or not model:
            rep.error(f"{where}: LlmAgent needs 'model'")
        else:
            models.add(normalize_model(model))

        instr = cfg.get("instruction", "")
        if instr is not None and not isinstance(instr, str):
            rep.error(f"{where}: instruction must be a string")
            instr = ""
        instr = instr or ""
        if len(instr) > MAX_INSTRUCTION_CHARS:
            rep.error(f"{where}: instruction is {len(instr):,} chars (limit {MAX_INSTRUCTION_CHARS:,})")
        total_instr += len(instr)
        check_instruction_templates(instr, where, output_keys, rep)
        if not instr.strip():
            rep.warn(f"{where}: empty instruction")

        check_generation_config(cfg.get("generate_content_config"), where, rep)

        for i, tool in enumerate(cfg.get("tools") or []):
            if isinstance(tool, str):
                if tool not in HARNESS_TOOLS | SKILL_TOOLS:
                    rep.error(f"{where}: tools[{i}] '{tool}' is not a harness tool")
            elif not isinstance(tool, dict):
                rep.error(f"{where}: tools[{i}] must be a tool name or mapping")
            elif "agent_tool" in tool:
                at = tool["agent_tool"]
                if isinstance(at, dict) and at.get("skip_summarization") is True:
                    rep.warn(f"{where}: tools[{i}] agent_tool with skip_summarization: true ends the "
                             "parent's turn after every call (costs a harness nudge each time)")

        for skill in cfg.get("skills") or []:
            check_skill(skill, where, root, root, rep)

        if cfg.get("adapter") is not None:
            adapters.add(cfg["adapter"])
            check_adapter(cfg["adapter"], where, root, rep)

        names_in_tools = {t for t in (cfg.get("tools") or []) if isinstance(t, str)}
        if a.depth == 0 and "submit_patch" not in names_in_tools:
            rep.warn(f"{where}: root agent lacks submit_patch; the harness will fall back to git diff")

    if total_instr > MAX_TOTAL_INSTRUCTION_CHARS:
        rep.error(f"total instructions {total_instr:,} chars exceed {MAX_TOTAL_INSTRUCTION_CHARS:,}")
    if len(models) > 1:
        rep.error(f"all agents must use ONE base model; found {sorted(models)}")
    for m in models:
        if m not in ALLOWED_MODELS:
            rep.error(f"model '{m}' is not supported; use one of {sorted(ALLOWED_MODELS)}")
    if len(adapters) > MAX_LORAS:
        rep.error(f"{len(adapters)} adapters exceed max_loras {MAX_LORAS}")

    adir = root / "adapters"
    if adir.is_dir():
        for d in sorted(p for p in adir.iterdir() if p.is_dir()):
            if d.name not in adapters:
                rep.warn(f"adapters/{d.name} is not referenced by any agent (wasted upload size)")


def referenced_files(root: Path) -> set[Path]:
    """Files the compiled agent tree actually uses: configs, includes and skill dirs."""
    root = root.resolve()
    rep = Report()
    seen: set[Path] = set()
    root_cfg = find_root_config(root, rep)
    if root_cfg is None:
        return seen
    for agent in collect_agents(root_cfg, root, rep, seen):
        for skill in agent.cfg.get("skills") or []:
            try:
                skill_dir = safe_resolve(root, skill, root)
            except PathTraversalError:
                continue
            if skill_dir.is_dir():
                seen.update(p.resolve() for p in iter_submission_files(skill_dir) if p.is_file())
        if isinstance(agent.cfg.get("adapter"), str):
            adir = root / "adapters" / agent.cfg["adapter"]
            if adir.is_dir():
                seen.update(p.resolve() for p in iter_submission_files(adir) if p.is_file())
    if (root / EVAL_CONFIG_NAME).is_file():
        seen.add((root / EVAL_CONFIG_NAME).resolve())
    return seen


def check_eval_config(root: Path, rep: Report) -> None:
    """Optional per-task budgets (schema from the official sample_submission)."""
    path = root / EVAL_CONFIG_NAME
    if not path.is_file():
        return  # harness defaults apply (proven by scored public notebooks)
    try:
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        rep.error(f"{EVAL_CONFIG_NAME}: invalid YAML: {exc}")
        return
    ev = cfg.get("evaluation") if isinstance(cfg, dict) else None
    if not isinstance(ev, dict):
        rep.error(f"{EVAL_CONFIG_NAME}: expected a top-level 'evaluation' mapping")
        return
    for key, value in ev.items():
        if key not in EVAL_CONFIG_KEYS:
            rep.error(f"{EVAL_CONFIG_NAME}: unknown key 'evaluation.{key}'")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            rep.error(f"{EVAL_CONFIG_NAME}: evaluation.{key} must be a positive number")


def validate(root: Path) -> Report:
    rep = Report()
    root = root.resolve()
    if not root.is_dir():
        rep.error(f"not a directory: {root}")
        return rep
    check_files(root, rep)
    check_eval_config(root, rep)
    root_cfg = find_root_config(root, rep)
    if root_cfg is not None:
        agents = collect_agents(root_cfg, root, rep)
        if agents:
            check_agents(agents, root, rep)
    return rep


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission_dir", nargs="?", default="submission")
    args = parser.parse_args(argv)
    rep = validate(Path(args.submission_dir))
    for w in rep.warnings:
        print(f"WARNING: {w}")
    for e in rep.errors:
        print(f"ERROR: {e}")
    if rep.ok:
        print(f"OK: {args.submission_dir} passes all checks ({len(rep.warnings)} warning(s))")
        return 0
    print(f"FAILED: {len(rep.errors)} error(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main())

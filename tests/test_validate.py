import os
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from validate_submission import validate  # noqa: E402

SUBMISSION = REPO / "submission"
MODEL = "gemma-4-31b-it-qat-w4a16-ct"


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def sub(tmp_path: Path) -> Path:
    """A minimal valid submission to break in each test."""
    write(tmp_path, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: !include prompts/system.md\n"
          "tools:\n  - run_command\n  - submit_patch\n")
    write(tmp_path, "prompts/system.md", "Fix the bug.\n")
    return tmp_path


def errors(root: Path) -> list[str]:
    return validate(root).errors


def test_real_submission_passes():
    rep = validate(SUBMISSION)
    assert rep.errors == []
    assert rep.warnings == []


def test_minimal_fixture_passes(sub):
    assert errors(sub) == []


def test_missing_root_config(sub):
    (sub / "agent.yaml").unlink()
    assert any("missing root config" in e for e in errors(sub))


def test_multiple_root_configs(sub):
    shutil.copy(sub / "agent.yaml", sub / "root_agent.yaml")
    assert any("multiple root configs" in e for e in errors(sub))


def test_include_parent_inside_root_allowed(sub):
    # The official sample_submission does exactly this from sub_agents/.
    write(sub, "sub_agents/a.yaml", f"name: a\nmodel: {MODEL}\ninstruction: !include ../prompts/system.md\n")
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\n"
          "tools:\n  - submit_patch\n  - agent_tool:\n      config_path: sub_agents/a.yaml\n      skip_summarization: false\n")
    assert errors(sub) == []


def test_include_escaping_root_rejected(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: !include ../outside.md\n")
    assert any("escapes submission root" in e for e in errors(sub))


def test_official_sample_validates():
    # docs/official_sample lacks the .safetensors weights (not downloaded), so
    # only the adapter-weight errors are expected.
    errs = errors(REPO / "docs" / "official_sample")
    assert errs and all("adapter_model.safetensors" in e for e in errs)


def test_eval_config_schema(sub):
    write(sub, "eval_config.yaml", "evaluation:\n  max_time_minutes: 5\n  max_tool_calls: 30\n")
    assert errors(sub) == []
    write(sub, "eval_config.yaml", "evaluation:\n  max_minutes: 5\n")
    assert any("unknown key" in e for e in errors(sub))
    write(sub, "eval_config.yaml", "evaluation:\n  max_tool_calls: 0\n")
    assert any("positive number" in e for e in errors(sub))


def test_missing_eval_config_is_fine(sub):
    rep = validate(sub)
    assert rep.errors == [] and rep.warnings == []


def test_absolute_include_rejected(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: !include /etc/passwd\n")
    assert any("absolute path" in e for e in errors(sub))


def test_symlink_rejected(sub, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "secret.md"
    outside.write_text("x")
    os.symlink(outside, sub / "prompts" / "link.md")
    assert any("symlink" in e for e in errors(sub))


def test_two_models_rejected(sub):
    write(sub, "sub_agents/a.yaml", "name: a\nmodel: gemma-4-9b-it\ninstruction: hi\n")
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\n"
          "sub_agents:\n  - config_path: sub_agents/a.yaml\n")
    errs = errors(sub)
    assert any("ONE base model" in e for e in errs)
    assert any("not supported" in e for e in errs)


def test_provider_prefix_is_normalized(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: openai/{MODEL}\ninstruction: hi\n"
          "tools:\n  - submit_patch\n")
    assert errors(sub) == []


def test_bad_extension_rejected(sub):
    (sub / "weights.bin").write_bytes(b"\0")
    assert any("file type not allowed (.bin)" in e for e in errors(sub))


def test_junk_files_ignored(sub):
    (sub / ".DS_Store").write_bytes(b"\0")
    (sub / "__pycache__").mkdir()
    (sub / "__pycache__" / "x.cpython-311.pyc").write_bytes(b"\0")
    assert errors(sub) == []


def test_unknown_tool_rejected(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\ntools:\n  - google_search\n")
    assert any("not a harness tool" in e for e in errors(sub))


def test_banned_generation_field(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\n"
          "generate_content_config:\n  safety_settings: []\n")
    assert any("safety_settings is not allowed" in e for e in errors(sub))


@pytest.mark.parametrize("cfg, needle", [
    ("max_output_tokens: 40000", "max_output_tokens"),
    ("thinking_config:\n    thinking_budget: 50000", "thinking_budget"),
    ("thinking_config:\n    thinking_level: EXTREME", "thinking_level"),
    ("top_p: 1.5", "top_p"),
])
def test_generation_bounds(sub, cfg, needle):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\n"
          f"generate_content_config:\n  {cfg}\n")
    assert any(needle in e for e in errors(sub))


def test_hints_template_must_be_optional(sub):
    write(sub, "prompts/system.md", "Problem: {problem_description}\nHints: {hints}\n")
    assert any("{hints?}" in e for e in errors(sub))
    write(sub, "prompts/system.md", "Problem: {problem_description}\nHints: {hints?}\n")
    assert errors(sub) == []


def test_unknown_state_template_rejected(sub):
    write(sub, "prompts/system.md", "Use {repo_name} carefully.\n")
    assert any("not in session state" in e for e in errors(sub))


def test_non_identifier_braces_ignored(sub):
    write(sub, "prompts/system.md", 'Example: {"a": 1} and { } are fine.\n')
    assert errors(sub) == []


def test_skill_requires_named_manifest(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\nskills:\n  - skills/nav\n")
    write(sub, "skills/nav/SKILL.md", "# no frontmatter\n")
    assert any("frontmatter must define 'name'" in e for e in errors(sub))
    write(sub, "skills/nav/SKILL.md", "---\nname: nav\ndescription: d\n---\nbody\n")
    assert errors(sub) == []


def test_skill_resources_dir_rejected(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\nskills:\n  - skills/nav\n")
    write(sub, "skills/nav/SKILL.md", "---\nname: nav\ndescription: d\n---\nbody\n")
    write(sub, "skills/nav/resources/notes.md", "x")
    assert any("never visible" in e for e in errors(sub))


def test_missing_adapter(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\nadapter: main_lora\ninstruction: hi\n")
    assert any("adapter 'main_lora' not found" in e for e in errors(sub))


def test_adapter_rank_limit(sub):
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\nadapter: main_lora\ninstruction: hi\n")
    write(sub, "adapters/main_lora/adapter_config.json", '{"r": 256}')
    (sub / "adapters/main_lora/adapter_model.safetensors").write_bytes(b"\0")
    assert any("max_lora_rank" in e for e in errors(sub))


def test_include_cycle(sub):
    write(sub, "configs/a.yaml", "x: !include b.yaml\n")
    write(sub, "configs/b.yaml", "y: !include a.yaml\n")
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\n"
          "generate_content_config: !include configs/a.yaml\n")
    assert any("cycle" in e for e in errors(sub))


def test_loop_agent_bounds(sub):
    write(sub, "agent.yaml", "name: loop\nagent_class: LoopAgent\nmax_iterations: 900\n"
          "sub_agents:\n  - config_path: sub_agents/c.yaml\n")
    write(sub, "sub_agents/c.yaml", f"name: c\nmodel: {MODEL}\ninstruction: hi\n")
    assert any("max_iterations" in e for e in errors(sub))


def test_config_path_parent_rejected(sub):
    write(sub, "sub_agents/a.yaml", f"name: a\nmodel: {MODEL}\ninstruction: hi\n")
    write(sub, "agent.yaml", f"name: coder\nmodel: {MODEL}\ninstruction: hi\n"
          "sub_agents:\n  - config_path: sub_agents/../sub_agents/a.yaml\n")
    assert any("config_path may not contain" in e for e in errors(sub))

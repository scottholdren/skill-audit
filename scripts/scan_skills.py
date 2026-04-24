#!/usr/bin/env python3
"""Scan Claude Code skill locations and print a plain-text inventory.

Part of skill-audit: https://github.com/scottholdren/skill-audit

Reads every SKILL.md under the known skill locations (personal, project,
alternate, and plugin cache), extracts YAML frontmatter, classifies each
skill as auto-run or explicit-call based on trigger phrasing, and prints
a structured inventory to stdout. No network calls, stdlib only.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

_BLOCK_INDICATORS = {"|", ">", "|-", ">-", "|+", ">+"}

# Phrases in a skill's description that signal it may run without the
# user explicitly asking for it — either via proactive self-selection
# or via a configured hook/trigger.
_AUTO_MARKERS: tuple[str, ...] = (
    "proactively invoke",
    "proactively suggest",
    "proactively use",
    "automatically",
    "trigger when:",
    "triggers when",
    "triggers on",
    "triggers after",
    "fires when",
    "fires on",
    "auto-suggest",
    "auto-invoke",
)

# Known built-in skills bundled into the Claude Code CLI binary. These
# do NOT exist as SKILL.md files on disk, so the scanner cannot see
# them, but they still compete for trigger matching. Listed here so the
# audit report can mention them explicitly.
_KNOWN_BUILTINS: tuple[str, ...] = (
    "update-config",
    "keybindings-help",
    "simplify",
    "fewer-permission-prompts",
    "loop",
    "schedule",
    "claude-api",
    "init",
    "review",
    "security-review",
)


def parse_frontmatter(text: str) -> dict[str, str]:
    """Minimal YAML frontmatter parser (stdlib only).

    Handles `key: value`, multi-line continuations, and YAML block
    scalars (`|` and `>`). Flattens values to a single line separated
    by spaces — sufficient for inventorying name and description.
    Returns {} if no frontmatter is present.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}

    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}

    fields: dict[str, str] = {}
    current_key: str | None = None
    for line in lines[1:end]:
        stripped = line.strip()
        if line and not line.startswith((" ", "\t")) and ":" in line:
            key, _, value = line.partition(":")
            current_key = key.strip()
            value = value.strip()
            fields[current_key] = "" if value in _BLOCK_INDICATORS else value
        elif current_key is not None and stripped:
            existing = fields[current_key]
            fields[current_key] = f"{existing} {stripped}".strip() if existing else stripped
    return fields


def classify_invocation(description: str) -> str:
    """Return 'auto' if the description advertises proactive/hook-based
    firing, otherwise 'explicit' (user must ask)."""
    lower = description.lower()
    for marker in _AUTO_MARKERS:
        if marker in lower:
            return "auto"
    return "explicit"


@dataclass
class Skill:
    name: str
    description: str
    path: str
    invocation: str
    plugin: str | None = None


@dataclass
class Group:
    label: str
    skills: list[Skill] = field(default_factory=list)


def _load_skill(skill_md: Path, fallback_name: str) -> Skill | None:
    try:
        text = skill_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    meta = parse_frontmatter(text)
    description = meta.get("description", "(no description)")
    return Skill(
        name=meta.get("name", fallback_name),
        description=description,
        path=str(skill_md),
        invocation=classify_invocation(description),
    )


def find_personal_skills(location: Path) -> list[Skill]:
    """Find SKILL.md one level deep under a personal/project location."""
    if not location.is_dir():
        return []
    skills: list[Skill] = []
    for entry in sorted(location.iterdir()):
        if not entry.is_dir():
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            continue
        skill = _load_skill(skill_md, entry.name)
        if skill is not None:
            skills.append(skill)
    return skills


def find_plugin_skills(cache_root: Path) -> list[Skill]:
    """Recursively find SKILL.md under the plugin cache and tag each
    with its owning plugin id and version."""
    if not cache_root.is_dir():
        return []
    skills: list[Skill] = []
    for skill_md in sorted(cache_root.rglob("SKILL.md")):
        relative = skill_md.relative_to(cache_root)
        parts = relative.parts
        if len(parts) >= 3:
            plugin_id = parts[1]
            version = parts[2]
            plugin_label = f"{plugin_id}@{version}"
        else:
            plugin_id = "unknown"
            plugin_label = "unknown"

        fallback = skill_md.parent.name
        skill = _load_skill(skill_md, fallback)
        if skill is None:
            continue
        # Present as "<plugin>:<skill>" to match how the harness surfaces
        # plugin skills in the Skill tool.
        skill.name = f"{plugin_id}:{skill.name}"
        skill.plugin = plugin_label
        skills.append(skill)
    return skills


def display_path(p: Path) -> str:
    """Render a path with ~ substituted for the user's home."""
    home = str(Path.home())
    s = str(p)
    return s.replace(home, "~", 1) if s.startswith(home) else s


def _emit_skill(s: Skill) -> None:
    print(f"- name: {s.name}")
    print(f"  invocation: {s.invocation}")
    if s.plugin:
        print(f"  plugin: {s.plugin}")
    print(f"  description: {s.description}")
    print(f"  path: {s.path}")


def main() -> int:
    personal_targets = [
        (
            f"personal ({display_path(Path.home() / '.claude' / 'skills')})",
            Path.home() / ".claude" / "skills",
        ),
        (
            "project (.claude/skills)",
            Path.cwd() / ".claude" / "skills",
        ),
        (
            f"alt ({display_path(Path.home() / '.config' / 'claude' / 'skills')})",
            Path.home() / ".config" / "claude" / "skills",
        ),
    ]
    plugin_cache = Path.home() / ".claude" / "plugins" / "cache"

    groups: list[Group] = []

    for label, loc in personal_targets:
        skills = find_personal_skills(loc)
        if skills:
            groups.append(Group(label=label, skills=skills))

    # Plugin cache — split one group per plugin@version so each plugin
    # is a distinct section in the report.
    plugin_skills = find_plugin_skills(plugin_cache)
    per_plugin: dict[str, list[Skill]] = {}
    for s in plugin_skills:
        per_plugin.setdefault(s.plugin or "unknown", []).append(s)
    for plugin_label in sorted(per_plugin):
        groups.append(Group(
            label=f"plugin: {plugin_label}",
            skills=per_plugin[plugin_label],
        ))

    total = sum(len(g.skills) for g in groups)
    auto_count = sum(
        1 for g in groups for s in g.skills if s.invocation == "auto"
    )
    explicit_count = total - auto_count

    print("SKILL INVENTORY")
    print("=" * 15)
    print(
        f"Found {total} skill{'s' if total != 1 else ''} "
        f"across {len(groups)} location{'s' if len(groups) != 1 else ''} "
        f"({auto_count} auto-run, {explicit_count} explicit-call)"
    )
    print()

    if total == 0:
        print("No skills found in any scanned locations:")
        for label, loc in personal_targets:
            print(f"  {display_path(loc)}")
        print(f"  {display_path(plugin_cache)}")
        return 0

    for g in groups:
        group_auto = sum(1 for s in g.skills if s.invocation == "auto")
        print(
            f"[{g.label}]  ({len(g.skills)} skill{'s' if len(g.skills) != 1 else ''}, "
            f"{group_auto} auto-run)"
        )
        for s in g.skills:
            _emit_skill(s)
        print()

    print("NOTE: Built-in Claude Code skills are bundled into the CLI and")
    print("are not visible to this scanner. They still compete for trigger")
    print("matching. Commonly present built-ins include:")
    for name in _KNOWN_BUILTINS:
        print(f"  - {name}")
    print("Exact set varies by Claude Code version — check /help for the")
    print("current list.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

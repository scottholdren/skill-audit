# skill-audit

**Find conflicts, overlaps, and redundancies in your Claude Code skills.**

You probably have 20+ Claude Code skills installed — from GitHub, blog posts, colleagues, your own experiments. You have no idea which ones conflict.

Claude Code has **no algorithmic skill router**. It picks skills by reading their trigger descriptions and deciding which one matches your prompt. Two skills with similar descriptions genuinely compete — and which one fires is unpredictable.

`skill-audit` scans every `SKILL.md` in your skill directories — including plugin caches — and has Claude produce a structured report on the whole collection.

- **Inventory** — every skill installed, grouped by location, split into **auto-run** (fires without you asking) and **explicit-call** (you invoke it)
- **Auto-run Collision Risk** — highest-priority conflicts, since these fire unasked
- **Trigger Overlaps** — which skills would fire on the same prompt, with example prompts
- **Behavioral Conflicts** — skills with contradictory instructions
- **Redundancies** — duplicates and subsets
- **Recommendations** — specific merges, clarifications, removals

No API calls. No telemetry. No network. Claude does the analysis inline in your session using its own context window.

---

## Install

```bash
git clone https://github.com/scottholdren/skill-audit ~/.claude/skills/skill-audit
```

Then in any Claude Code session:

```
/skill-audit
```

That's it.

> An `npx skill-audit install` one-liner is coming soon.

---

## What it looks like

```
Found 81 skills across 2 locations (27 auto-run, 54 explicit-call)

INVENTORY SUMMARY

Auto-run (27) — can fire without you asking
  - gstack-investigate   (personal)         proactive debugging on any error
  - gstack-ship          (personal)         proactive on "ready to deploy"
  - gstack-office-hours  (personal)         proactive on "I have an idea"
  ...

Explicit-call (54) — you must invoke
  - skill-audit          (personal)         audits your installed skills
  - vercel-plugin:deploy (plugin: vercel)   deploy current project
  ...

AUTO-RUN COLLISION RISK
- `gstack-investigate` + `gstack-codex` both fire on "debug this".
  `investigate` is auto-run ("Proactively invoke… when the user
  reports errors"), `codex` is explicit. Investigate will shadow
  codex on ambiguous prompts.

TRIGGER OVERLAPS
- `qa` and `qa-only` both fire on "QA this site". Distinction lives
  in the tail of the description.
  → Rename `qa-only` → `qa-report` so the trigger diverges.

RECOMMENDATIONS
1. Rename `qa-only` → `qa-report`.
2. Tone down `gstack-investigate`'s proactive trigger — too broad.
3. Remove redundant project-level `test` skill.
```

(Output varies based on your actual installed skills — the real thing
analyzes your specific collection.)

---

## How it works

Two files:

1. **`scripts/scan_skills.py`** — Python, stdlib only. Walks each known skill location, parses YAML frontmatter from every `SKILL.md`, prints a plain-text inventory to stdout.
2. **`SKILL.md`** — instructs Claude to run the scanner, read its output, and produce the five-section report inline.

When you run `/skill-audit`, Claude executes the scanner via bash, receives the inventory, and analyzes it directly in its own context. There is no external API call, no network I/O, no telemetry.

The `SKILL.md` also includes an **isolation rule** that tells Claude not to invoke any other skill during the audit — so reading a dozen trigger descriptions doesn't cause a cascade of unrelated skill firings.

---

## What it scans

| Location | Purpose |
|---|---|
| `~/.claude/skills/` | Personal, global |
| `.claude/skills/` | Project-level (relative to cwd) |
| `~/.config/claude/skills/` | Alternate personal location |
| `~/.claude/plugins/cache/` | Plugin-provided SKILL.md files (recursive) |

### What it *doesn't* scan

- **Built-in CLI skills** (`loop`, `schedule`, `simplify`, `update-config`, `init`, `review`, `security-review`, etc.) — these are bundled inside the Claude Code binary and have no `SKILL.md` on disk. The audit report lists them by name so you can still reason about collisions.
- **Plugin command files** (`<plugin>/commands/*.md`) — different frontmatter shape; on the roadmap.
- **Enterprise-managed skill locations** — PRs welcome.

---

## Why this exists

Skill selection in Claude Code is **pure LLM reasoning**. There is no algorithmic routing layer — overlapping trigger descriptions genuinely compete in-context, and the winner is whichever one the model judges a better match in the moment. That works fine with 5 skills. It breaks down at 30.

I built this because I couldn't answer a simple question about my own setup: *which of these 40 skills actually fire, and when do they collide?* A `ls ~/.claude/skills/` doesn't tell you. Reading each `SKILL.md` individually doesn't tell you either — collisions are a property of the *set*, not any one skill.

So the fix is to load the set into Claude's context and ask Claude.

---

## Requirements

- Python 3.10 or newer
- [Claude Code](https://claude.com/claude-code)

---

## Roadmap

- [ ] `npx skill-audit install` one-liner
- [ ] Plugin *command* file support (`<plugin>/commands/*.md`)
- [ ] Snapshot diff mode (compare audits over time)
- [ ] JSON output option
- [ ] GitHub Action wrapper for team skill sets

---

## License

MIT — see [LICENSE](LICENSE).

---

## Author

Built by [Scott Holdren](https://github.com/scottholdren).

If this saved you time, a star on the repo is the easiest way to say thanks.

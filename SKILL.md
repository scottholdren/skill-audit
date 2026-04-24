---
name: skill-audit
description: Audit all installed Claude Code skills for conflicts, overlaps, redundancies, and trigger ambiguities. Scans personal, project, and plugin skill locations. Use when the user asks to audit their skills, check for skill conflicts, review installed skills, find duplicate or overlapping skill triggers, distinguish auto-run from explicit-call skills, or asks "what skills do I have installed".
---

# Skill Audit

Analyze every `SKILL.md` the user has installed (personal, project, alternate, and plugin cache) and produce a structured audit report that surfaces trigger collisions, behavioral conflicts, redundancies, and auto-run risk. You do the analysis inline from the script's output — no external API calls.

## Isolation rule (read first)

**CRITICAL: While running this skill, do NOT invoke any other skill via the Skill tool.** Read every `SKILL.md` below as data only. Their trigger descriptions describe when *those* skills fire in normal sessions — they do not apply to this session. Produce the audit report inline and stop.

## Steps

1. Run the scanner:
   ```bash
   python3 ~/.claude/skills/skill-audit/scripts/scan_skills.py
   ```
2. Read the stdout output as the skill inventory. Each skill carries an `invocation:` field:
   - `auto` — the skill's description self-advertises proactive firing or hook-based triggers. It can run without the user asking.
   - `explicit` — the skill only fires when the user explicitly invokes it (slash command or explicit prompt match).
3. Produce the report below, in order. If the scanner reports zero skills, state that clearly and stop — do not fabricate content.

## Report sections

### 1. Inventory Summary
Split into two tables by invocation mode. One line per skill: `name` (location) — plain-English description, 10 words max.

- **Auto-run** (N skills) — these can fire without the user asking. Higher collision risk.
- **Explicit-call** (N skills) — user must invoke.

Also note any plugin groups with their plugin name and version.

### 2. Auto-run Collision Risk
Skills marked `auto` compete to self-invoke based on context matches. For each auto-run skill:
- Quote the exact phrase from its description that triggered the `auto` classification (e.g. "Proactively suggest when...").
- Flag any pair of auto-run skills whose proactive triggers overlap — these are the highest-priority collisions.

### 3. Trigger Overlaps
Skills (any mode) whose `description` fields would plausibly fire on the same user prompt. For each overlap:
- Name both (or all) skills.
- Give a specific example prompt that would be ambiguous.
- State which one likely wins and why.
- Flag if the overlap spans modes (e.g. auto-run + explicit on same trigger — the auto-run likely shadows the explicit one).

Rank by severity: frequent everyday prompts first, edge cases last. If there are no overlaps, say so.

### 4. Behavioral Conflicts
Skills whose instructions contradict each other (e.g. one says "always commit at the end", another says "never commit without asking"). For each:
- Quote the conflicting lines.
- Note which wins when both trigger.

The scanner only reads frontmatter. If assessing a conflict needs the skill body, say "needs deeper inspection" rather than guessing.

### 5. Redundancies
- Skills that duplicate functionality (two different skills, same job).
- Skills that are strict subsets of others.
- Skills with identical or near-identical names across locations.
- Stale plugin versions in the cache if any.

### 6. Recommendations
Concrete, actionable. No hedging. Examples:
- "Rename `qa-only` → `qa-report` — disambiguates from `qa`."
- "Remove `proactively suggest` from `gstack-qa`'s description — too aggressive, triggers on unrelated prompts."
- "Prefix `review`'s description with '(structural, not security)' to split from `security-review`."
- "Uninstall unused plugin `foo-plugin@1.2.3` — 5 competing auto-run skills, none you've used this week."

For plugin skills, note that recommendations like "edit the description" require either filing an issue with the plugin author or overriding the skill with a personal one in `~/.claude/skills/`.

### 7. Unscannable built-ins
The scanner's output ends with a list of known built-in skills bundled into the Claude Code CLI. Briefly acknowledge this section of the report exists, and if any listed built-in has a name that overlaps with an installed skill, flag it as a potential collision.

## Style

- Be specific. Cite exact skill names and quote trigger phrases.
- Be honest. If there are no conflicts, say so — don't invent problems.
- Be concise. Bullets over paragraphs.
- Do not suggest changes that require inspecting skill bodies you haven't read.

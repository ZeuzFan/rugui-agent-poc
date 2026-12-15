# Rugui Agent POC

**Rugui Agent POC** (skill ID: `rugui-content`) is a portable Agent Skill for **brand and product zoom-in videos**, with a starting target of about 15 seconds. It runs as instructions in the host agent; there is no bundled model, video provider, or required Feishu integration.

## v0.2: two creative routes, one production workflow

| Route | Use it when | First handoff |
| --- | --- | --- |
| A · Reference-led | “Borrow this reference's look or pacing for our product.” | Observed traits, what to keep/adapt/exclude, and a migration direction |
| B · Concept-led | “Here is the product; propose ways to tell its story.” | Product insight, three distinct concepts by default, recommendation and decision |

An inspiration image is not automatically a product asset. “Borrow just the lighting; invent the story” is B with a lighting constraint, not a third route. A reference-only run can plan and list captures but cannot use the borrowed object as the user's product. After a direction is chosen, both routes use the same storyboard, editing/generation, review, and handoff. Selection is not permission to generate externally or publish.

- Start at [SKILL.md](SKILL.md) and [creative-router.md](creative-router.md).
- A: [reference analysis and transfer](reference-analysis.md).
- B: [creative engine](creative-engine.md), [method library](creative-library.md), [concept brief](concept-brief.md) and [creative review](creative-review.md).
- Shared: [brand profile](brand-profile.md), [video brief](video-brief.md), [video workflow](video-workflow.md), [video review](video-review.md) and [supporting copy](editorial-workflow.md).
- Optional: [planning handoff contract](plan-contract.md) and its offline Python checker.
- Optional: [read-only shot review](review-handoff.md). Prepare a reduced JSON packet and check a reply for coverage, allowed fields and staleness; no network transport or agent invocation is included.
- Optional: [export checks](video-review.md). Check a local constant-frame-rate clip against the brief with Python and FFmpeg; actual playback, product fidelity and final acceptance remain separate.

## Install into a project

```sh
python3 install.py --agent codex --project /path/to/project
```

| Agent target | Project-local destination |
| --- | --- |
| Codex | `.agents/skills/rugui-content/` |
| Claude Code | `.claude/skills/rugui-content/` |
| Cursor | `.cursor/skills/rugui-content/` |
| GitHub Copilot | `.github/skills/rugui-content/` |
| Gemini CLI | `.gemini/skills/rugui-content/` |
| Windsurf | `.windsurf/skills/rugui-content/` |
| Cline | `.cline/skills/rugui-content/` |
| OpenCode | `.opencode/skills/rugui-content/` |

Use `python3 install.py --skills-dir /path/to/custom-skills` for a different install location. If Python is unavailable, copy the files in `install.py`'s `SKILL_FILES` list into `rugui-content/`, preserving relative paths. The installer refuses to overwrite an existing skill; back up the old copy and install to a clean location to test an upgrade. For agents without native discovery, explicitly ask them to read `SKILL.md` and its relevant references.

### Test the handoffs

```sh
# A: reference-only planning is allowed.
python3 scripts/validate_plan.py examples/reference-only.json
# B: a fictional user-selected concept, with a timed storyboard and recorded missing footage.
python3 scripts/validate_plan.py examples/selected-concept.json --stage storyboard
# The same plan must fail the production check until the blockers are resolved.
python3 scripts/validate_plan.py examples/selected-concept.json --stage production
python3 -B -m unittest discover -s tests
```

The unit tests cover installation, relative links, source roles, task/revision/mode-specific selection and production checks, timeline coverage, video timing checks and read-only review exchange. The two examples are synthetic; they contain no real client assets, approvals or product facts. Plan checks inspect declarations, not actual consent or media. If migrating older records see [the updated contract](plan-contract.md); never manufacture a new approval for an old project.

## What is and is not verified

The repository provides a planning workflow and handoff checks; it does not include a rendering backend, hosted concept service, or automatic Feishu synchronization. Keep actual brand choices, per-run approvals, private briefs, media and credentials out of this public repository unless specifically approved for publication.

Installation targets are copy-tested, not a claim of native discovery or successful video production in those products. Before claiming native support on an agent/version, use a clean project to verify discovery, reference loading, an A and B run, resume after selection, tool-unavailable handling, and end-to-end production/review with an authorized example. Record versions, tools and limitations. [WorkBuddy delivery](FEATURES.md) remains a separate feature to implement and live-test.

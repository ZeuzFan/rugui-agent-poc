#!/usr/bin/env python3
"""Copy the portable skill into a project without overwriting existing skills."""
import argparse
from pathlib import Path
import shutil

TARGETS = {
    "codex": ".agents/skills",
    "claude": ".claude/skills",
    "cursor": ".cursor/skills",
    "copilot": ".github/skills",
    "gemini": ".gemini/skills",
    "windsurf": ".windsurf/skills",
    "cline": ".cline/skills",
    "opencode": ".opencode/skills",
}

SKILL_FILES = (
    "SKILL.md",
    "pack-workflow.md",
    "product-source.md",
    "studio.md",
    "campaign.md",
    "pack-review.md",
    "templates/content-brief.json",
    "scripts/content_pack.py",
    "scripts/pack_rules.py",
    "scripts/pack_review.py",
    "brand-profile.md",
    "video-brief.md",
    "video-workflow.md",
    "video-review.md",
    "editorial-workflow.md",
    "creative-router.md",
    "reference-analysis.md",
    "creative-engine.md",
    "creative-library.md",
    "concept-brief.md",
    "creative-review.md",
    "plan-contract.md",
    "review-handoff.md",
    "scripts/validate_plan.py",
    "scripts/review_handoff.py",
    "scripts/check_export.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=TARGETS)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--skills-dir", type=Path, help="Explicit destination skills directory for another agent")
    args = parser.parse_args()
    if bool(args.agent) == bool(args.skills_dir):
        parser.error("choose exactly one of --agent or --skills-dir")
    source = Path(__file__).resolve().parent
    base = args.skills_dir if args.skills_dir else args.project / TARGETS[args.agent]
    destination = base.resolve() / "rugui-content"
    if destination.exists():
        parser.exit(1, f"Refusing to overwrite existing skill: {destination}\n")
    missing = [name for name in SKILL_FILES if not (source / name).is_file()]
    if missing:
        parser.exit(1, f"Incomplete source package: {', '.join(missing)}\n")
    try:
        destination.mkdir(parents=True, exist_ok=False)
        for name in SKILL_FILES:
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / name, target)
    except OSError as exc:
        parser.exit(1, f"Could not install skill: {exc}\n")
    print(f"Installed {destination}")


if __name__ == "__main__":
    main()

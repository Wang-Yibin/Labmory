#!/usr/bin/env python3
"""Initialize an independent Research-Memory workspace in a target project directory."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = REPO_ROOT / "template"


def render_text(text: str, project_name: str, init_date: str) -> str:
    return (
        text.replace("{{PROJECT_NAME}}", project_name)
        .replace("{{INIT_DATE}}", init_date)
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Copy the Research-Memory template into a target project directory."
    )
    parser.add_argument(
        "target",
        type=Path,
        help="Path to the target project root directory (will be created if absent).",
    )
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="Project display name (defaults to target directory name).",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=date.today().isoformat(),
        help="Initialization date in YYYY-MM-DD format (defaults to today).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing Research-Memory/ files and AGENTS.md if present.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview files to be created without writing to disk.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target_root = args.target.expanduser().resolve()
    project_name = args.name or target_root.name
    init_date = args.date

    if not TEMPLATE_DIR.is_dir():
        print(f"[ERROR] Template directory not found: {TEMPLATE_DIR}", file=sys.stderr)
        return 1

    target_memory = target_root / "Research-Memory"
    if target_memory.exists() and not args.force:
        print(
            f"[ERROR] Target already has Research-Memory/: {target_memory}\n"
            "Use --force to overwrite, or pick a different target directory.",
            file=sys.stderr,
        )
        return 1

    planned: list[tuple[Path, Path, str]] = []
    agents_merge_note = False

    for src in sorted(TEMPLATE_DIR.rglob("*")):
        if src.is_dir():
            continue
        rel = src.relative_to(TEMPLATE_DIR)
        dst = target_root / rel
        note = "create"

        if rel == Path("AGENTS.md") and dst.exists() and not args.force:
            dst = target_root / "AGENTS.research-memory.md"
            note = "create (existing AGENTS.md preserved; merge manually)"
            agents_merge_note = True
        elif dst.exists() and args.force:
            note = "overwrite"

        planned.append((src, dst, note))

    if args.dry_run:
        print(f"[DRY-RUN] Target: {target_root} (project={project_name}, date={init_date})")
        for _, dst, note in planned:
            print(f"  - {note}: {dst}")
        return 0

    target_root.mkdir(parents=True, exist_ok=True)
    for src, dst, _ in planned:
        dst.parent.mkdir(parents=True, exist_ok=True)
        content = src.read_text(encoding="utf-8")
        rendered = render_text(content, project_name=project_name, init_date=init_date)
        dst.write_text(rendered, encoding="utf-8")

    print(f"[OK] Initialized Research-Memory for '{project_name}' at: {target_root}")
    print(f"     Created {len(planned)} files.")
    if agents_merge_note:
        print(
            "[NOTICE] Existing AGENTS.md was NOT overwritten. "
            "Review and merge AGENTS.research-memory.md into AGENTS.md."
        )
    print(
        f"[NEXT] Run check: python3 {REPO_ROOT / 'scripts' / 'check_memory.py'} {target_root}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

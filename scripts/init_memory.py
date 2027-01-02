#!/usr/bin/env python3
"""Initialize an independent Labmory workspace in a target project directory."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import shlex
import shutil
import sys
import tempfile


REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = {lang: REPO_ROOT / "template" / lang for lang in ("zh", "en")}


def render_text(text: str, project_name: str, init_date: str) -> str:
    return (
        text.replace("{{PROJECT_NAME}}", project_name)
        .replace("{{INIT_DATE}}", init_date)
    )


def missing_ignore_rules(original: bytes) -> list[bytes]:
    # Later negations can override earlier ignore rules.
    active = set()
    for line in original.splitlines():
        if line.startswith(b"!"):
            active.clear()
        else:
            active.add(line)
    return [r for r in (b"/Labmory/", b"/.labmory-backup-*/") if r not in active]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Copy the Labmory template into a target project directory."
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
        help="Destructive reset of matching files after backup. Not for upgrades. Keep AGENTS.md.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview files to be created without writing to disk.",
    )
    parser.add_argument(
        "--lang", choices=tuple(TEMPLATES), default="en",
        help="Template language: zh for Simplified Chinese or en for English (default).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target = args.target.expanduser()
    target_root = target.resolve()
    if target.is_symlink() or target_root == REPO_ROOT or REPO_ROOT in target_root.parents:
        print("[ERROR] Choose a real project directory outside the template repository.", file=sys.stderr)
        return 1
    for parent in (target_root, *target_root.parents):
        if parent.name == "Labmory" and (parent / "INDEX.md").is_file():
            print(f"[ERROR] Target inside existing Labmory memory: {parent}", file=sys.stderr)
            return 1
    project_name = args.name or target_root.name
    init_date = args.date

    lang = args.lang
    template_dir = TEMPLATES[lang]
    if not template_dir.is_dir():
        print(f"[ERROR] Template directory not found: {template_dir}", file=sys.stderr)
        return 1

    target_memory = target_root / "Labmory"
    if target_memory.exists() and not args.force:
        print(
            f"[ERROR] Target already has Labmory/: {target_memory}\n"
            "For upgrades, initialize a separate temporary project and merge changes manually. Do not reset existing research records.",
            file=sys.stderr,
        )
        return 1

    planned: list[tuple[Path, Path, str]] = []
    agents_merge_note = False

    query = REPO_ROOT / "scripts/query_memory.py"
    if not query.is_file():
        print(f"[ERROR] Missing query script: {query}", file=sys.stderr)
        return 1
    for src in [*sorted(template_dir.rglob("*")), query]:
        if src.is_dir():
            continue
        rel = Path("Labmory/query_memory.py") if src == query else src.relative_to(template_dir)
        dst = target_root / rel
        note = "create"

        if rel == Path("AGENTS.md") and (dst.exists() or dst.is_symlink()):
            dst = target_root / "AGENTS.labmory.md"
            agents_merge_note = True

        for part in (dst, *dst.parents):
            if part.is_symlink() or (part.exists() and not (
                part.is_file() if part == dst else part.is_dir()
            )):
                print(f"[ERROR] Unsafe destination: {part}", file=sys.stderr)
                return 1
            if part == target_root:
                break
        if dst.exists():
            if not args.force:
                print(f"[ERROR] Refusing to overwrite {dst}", file=sys.stderr)
                return 1
            note = "back up and overwrite"

        planned.append((src, dst, note))

    ignore = target_root / ".gitignore"
    if ignore.is_symlink() or (ignore.exists() and (
        not ignore.is_file() or ignore.stat().st_nlink > 1
    )):
        print(f"[ERROR] Unsafe destination: {ignore}", file=sys.stderr)
        return 1
    original = ignore.read_bytes() if ignore.exists() else b""
    rules = missing_ignore_rules(original)

    if args.dry_run:
        print(f"[DRY-RUN] Target: {target_root} (project={project_name}, date={init_date}, lang={lang})")
        if rules:
            print(f"  - update {ignore}: {', '.join(r.decode() for r in rules)}")
        for _, dst, note in planned:
            print(f"  - {note}: {dst}")
        return 0

    target_root.mkdir(parents=True, exist_ok=True)
    if rules:
        newline = b"\r\n" if b"\r\n" in original else b"\n"
        with ignore.open("ab") as stream:
            if original and not original.endswith(b"\n"):
                stream.write(newline)
            stream.write(newline.join(rules) + newline)
        print(f"[OK] Updated {ignore}")

    conflicts = [dst for _, dst, _ in planned if dst.exists()]
    if conflicts:
        backup = Path(tempfile.mkdtemp(prefix=".labmory-backup-", dir=target_root))
        print(f"[BACKUP] {backup}")
        for dst in conflicts:
            saved = backup / dst.relative_to(target_root)
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, saved)
            print(f"  - replacing {dst}")

    for src, dst, _ in planned:
        dst.parent.mkdir(parents=True, exist_ok=True)
        content = src.read_text(encoding="utf-8")
        rendered = content if src == query else render_text(content, project_name=project_name, init_date=init_date)
        # Replace the directory entry without mutating hard-linked originals.
        if dst in conflicts:
            dst.unlink()
        with dst.open("x", encoding="utf-8") as output:
            output.write(rendered)

    print(f"[OK] Initialized Labmory ({lang}) for '{project_name}' at: {target_root}")
    print(f"     Wrote {len(planned)} files.")
    if agents_merge_note:
        print(
            "[NOTICE] Existing AGENTS.md was NOT overwritten. "
            "Review and merge AGENTS.labmory.md into AGENTS.md."
        )
    print("[NEXT] For ongoing research, consult Labmory/05_history/reconstruction.md before rebuilding history. Installation alone does not reconstruct records.")
    command = shlex.join(["python3", str(REPO_ROOT / "scripts/check_memory.py"), str(target_root)])
    print(f"[NEXT] Run check: {command}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

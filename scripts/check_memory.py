#!/usr/bin/env python3
"""Validate Labmory links, 2-level depth, orphan files, and line-count limits."""

from __future__ import annotations

import argparse
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
import sys

if __package__:
    from .init_memory import missing_ignore_rules
    from .query_memory import GROUP as GROUP_ID, body, local_links, rows, evidence_rules, evidence_path
else:
    from init_memory import missing_ignore_rules
    from query_memory import GROUP as GROUP_ID, body, local_links, rows, evidence_rules, evidence_path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = (ROOT / "template" / "zh", ROOT / "template" / "en")
PLACEHOLDERS = ("{{PROJECT_NAME}}", "{{INIT_DATE}}")


def extract_local_links(md_path: Path, text: str):
    for line in body(text.splitlines()):
        yield from local_links(md_path, line)


def resolve_memory_root(path_arg: Path) -> Path:
    p = path_arg.expanduser().resolve()
    nested = p / "Labmory"
    if nested.is_dir():
        return nested
    return p if p.name == "Labmory" else nested


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check Labmory integrity (links, reachability, depth, line limits)."
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".",
        type=Path,
        help="Project root or Labmory directory (defaults to current directory).",
    )
    parser.add_argument("--check-evidence", action="store_true",
                        help="Also warn if derived evidence paths are unavailable. No file contents read.")
    return parser.parse_args()


def check_tables(md, text, deep, errors, warnings):
    lines = list(body(text.splitlines()))
    bad = []
    previous = None
    for i, header, cells in rows(lines, bad):
        try:
            if header is not previous:  # rows shares one header object per table
                rules = evidence_rules(md, lines, i)
                previous = header
            target = evidence_path(md, rules, header, cells)
            if deep and target and not target.exists():
                warnings.append(f"{md.name}:{i+1}: Evidence unavailable: {target}")
        except (ValueError, OSError, RuntimeError) as exc:
            warnings.append(f"{md.name}:{i+1}: {exc}")
    if bad:
        errors.append(f"Incomplete table in {md.name}. Unparsed row lines: {bad}")


def main() -> int:
    args = parse_args()
    mem_root = resolve_memory_root(args.target)
    errors: list[str] = []
    warnings: list[str] = []

    if not mem_root.is_dir():
        print(f"[FAIL] Labmory directory not found: {mem_root}", file=sys.stderr)
        return 1

    index_path = mem_root / "INDEX.md"
    current_state_path = mem_root / "07_progress" / "current_state.md"
    if not index_path.is_file():
        errors.append(f"Missing required file: {index_path}")
    if not current_state_path.is_file():
        errors.append(f"Missing required file: {current_state_path}")

    all_md = sorted(mem_root.rglob("*.md"))
    link_map: dict[Path, list[Path]] = {}

    exp_dir = mem_root / "04_experiments"
    ledger = exp_dir / "experiments.md"
    groups = {p for p in all_md if p.parent == exp_dir and GROUP_ID.fullmatch(p.stem)}
    parents: dict[Path, Path] = {}

    if mem_root.parent not in TEMPLATES:
        query = mem_root / "query_memory.py"
        if query.is_symlink() or not query.is_file():
            warnings.append("Missing or symlinked query_memory.py. Check the installed copy.")
        ignore = mem_root.parent / ".gitignore"
        content = ignore.read_bytes() if ignore.is_file() and not ignore.is_symlink() else b""
        missing = missing_ignore_rules(content)
        if missing:
            warnings.append("Verify privacy. Default .gitignore rules missing or possibly overridden: "
                            + ", ".join(rule.decode() for rule in missing))

    agents = mem_root.parent / "AGENTS.md"
    folder = mem_root.name
    fallback = mem_root.parent / f"AGENTS.{folder.lower()}.md"
    if fallback.is_file():
        warnings.append(f"Check manual merge of {fallback.name} into AGENTS.md.")
        agents = fallback
    elif not agents.is_file():
        warnings.append(f"AGENTS.md missing. Verify new sessions read {folder}/INDEX.md.")
    elif f"{folder}/INDEX.md" not in agents.read_text(encoding="utf-8"):
        warnings.append(f"AGENTS.md has no explicit {folder}/INDEX.md entry.")
    # Use the deployed index, independent of the machine running the check.
    english = index_path.is_file() and index_path.read_text(
        encoding="utf-8-sig"
    ).startswith("<!-- labmory-lang: en -->")
    limits = {
        index_path: (60, 2500),
        current_state_path: (30, 2000),
        mem_root / "06_collaboration" / "preferences.md": (30, 1000 if english else 600),
        agents: (50, 3500 if english else 2500),
    }
    for md in all_md + ([agents] if agents.is_file() else []):
        rel = md.name if md == agents else md.relative_to(mem_root)
        if md != agents and len(rel.parts) > 2:
            warnings.append(f"Depth > 2 levels ({rel}): keep archives flat.")
        text = md.read_text(encoding="utf-8")
        if mem_root.parent not in TEMPLATES and any(token in text for token in PLACEHOLDERS):
            errors.append(f"Unresolved template placeholder in {rel}")
        if md != mem_root / "COMPACT.md" and not md.name.startswith("archive_"):
            lines, chars = (300, 30000) if md == ledger or md in groups else limits.get(md, (120, 8000))
            if len(text.splitlines()) > lines or len(text) > chars:
                warnings.append(f"{rel} exceeds {lines} lines or {chars} characters.")

        if md == ledger or md in groups or (md.parent == exp_dir and md.match("archive_*.md")):
            check_tables(md, text, args.check_evidence, errors, warnings)

        resolved_targets: list[Path] = []
        for label, raw_link, resolved in extract_local_links(md, text):
            # Only a bare group ID declares a child. Descriptive links are references.
            if (md == ledger or md in groups) and GROUP_ID.fullmatch(label):
                if resolved != exp_dir / f"{label}.md" or resolved not in groups:
                    errors.append(f"Invalid child [{label}] in {rel}: {raw_link}")
                elif resolved in parents and parents[resolved] != md:
                    errors.append(f"Multiple parents for {label}: {parents[resolved].name}, {md.name}")
                else:
                    parents[resolved] = md
            # Project instructions may also link to unrelated project docs.
            if md == agents and not raw_link.removeprefix("./").startswith(f"{folder}/"):
                continue
            if not resolved.exists():
                errors.append(f"Broken link in {rel}: ({raw_link}) -> {resolved}")
            else:
                resolved_targets.append(resolved)
        link_map[md.resolve()] = resolved_targets

    for group in sorted(groups - parents.keys()):
        errors.append(f"Missing parent link for experiment group {group.name}")
    try:
        order = list(TopologicalSorter({g: [p] for g, p in parents.items()}).static_order())
    except CycleError as exc:
        errors.append("Experiment group cycle: " + " -> ".join(p.name for p in exc.args[1]))
        order = []

    # Ordinary notes keep the two-hop rule. Only follow declared tree edges beyond it.
    if index_path.is_file():
        hop1 = {p for p in link_map.get(index_path.resolve(), []) if p.is_file()}
        hop2: set[Path] = set()
        for p in hop1:
            hop2.update(t for t in link_map.get(p, []) if t.is_file())
        reachable = {index_path.resolve()} | hop1 | hop2

        if ledger in hop1:
            tree = {ledger}
            for group in order:
                if parents.get(group) in tree:
                    tree.add(group)
            reachable.update(tree)
            reachable.update(
                target for group in tree for target in link_map[group]
                if target.parent == exp_dir and target.match("archive_*.md")
            )
        elif groups:
            errors.append("Link 04_experiments/experiments.md directly from INDEX.md")

        for md in all_md:
            if md.resolve() not in reachable:
                rel = md.relative_to(mem_root)
                errors.append(
                    f"Orphan file outside INDEX.md two-hop routes and experiment tree: {rel}"
                )

    # Report
    print(f"Checked Labmory at: {mem_root} ({len(all_md)} markdown files)")
    for err in errors:
        print(f"  [FAIL] {err}")
    for warn in warnings:
        print(f"  [WARN] {warn}")

    if not errors and not warnings:
        print("  [PASS] All links valid, all files reachable, all line limits OK.")
        return 0
    if not errors:
        print(f"  [PASS with {len(warnings)} warning(s)] No broken links.")
        return 0
    print(f"  [FAILED] {len(errors)} error(s), {len(warnings)} warning(s).")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

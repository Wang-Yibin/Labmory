#!/usr/bin/env python3
"""Validate Labmory links, 2-level depth, orphan files, and line-count limits."""

from __future__ import annotations

import argparse
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
import re
import sys


GROUP_ID = re.compile(r"G[0-9]+(?:-[0-9]+)*")
LINK_RE = re.compile(r"(!?)\[([^\]]*)\]\(([^)]+)\)")
FENCE_RE = re.compile(r"^```")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = (ROOT / "template" / "zh", ROOT / "template" / "en")
PLACEHOLDERS = ("{{PROJECT_NAME}}", "{{INIT_DATE}}")


def strip_non_body(text: str) -> str:
    """Remove HTML comments, fenced code blocks, and inline code spans before scanning links."""
    no_comments = HTML_COMMENT_RE.sub("", text)
    kept_lines: list[str] = []
    in_fence = False
    for line in no_comments.splitlines():
        if FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            continue
        if not in_fence:
            kept_lines.append(INLINE_CODE_RE.sub("", line))
    return "\n".join(kept_lines)


def extract_local_links(md_path: Path) -> list[tuple[str, str, Path]]:
    text = strip_non_body(md_path.read_text(encoding="utf-8"))
    results: list[tuple[str, str, Path]] = []
    for image, label, raw in LINK_RE.findall(text):
        target = raw.strip().partition(" ")[0]
        if (
            not target
            or target.startswith("#")
            or target.startswith("http://")
            or target.startswith("https://")
            or target.startswith("mailto:")
        ):
            continue
        path_part = target.split("#", 1)[0]
        if not path_part:
            continue
        resolved = (md_path.parent / path_part).resolve()
        results.append(("" if image else label, target, resolved))
    return results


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
    return parser.parse_args()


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

        resolved_targets: list[Path] = []
        for label, raw_link, resolved in extract_local_links(md):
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

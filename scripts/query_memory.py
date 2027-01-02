#!/usr/bin/env python3
"""Read-only retrieval from local Labmory Markdown. No index files or dependencies."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
ID = re.compile(r"(?<![A-Za-z0-9_-])(?:[A-Z][A-Z0-9_]*-\d+|G\d+(?:-\d+)*)(?![A-Za-z0-9_-])")
GROUP = re.compile(r"G\d+(?:-\d+)*")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.+)")
PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+/)\)[^\n`]*`([^\n`]*\{[^{}]+\}[^\n`]*)`")


def read(path):
    return path.read_text(encoding="utf-8-sig").splitlines()


def rows(lines):
    """Yield line number, header and fields of ordinary pipe tables."""
    header = None
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            header = None
            continue
        cells = [s.strip().replace(r"\|", "|") for s in
                 re.split(r"(?<!\\)\|", line.strip()[1:].removesuffix("|"))]
        if all(re.fullmatch(r":?-+:?", x) for x in cells):
            continue
        if header is None:
            header = cells
        elif len(header) == len(cells):
            yield i, header, cells
        else:
            print(f"Unparsed row at line {i+1}, check Markdown.", file=sys.stderr)


def evidence(path, lines, header, cells):
    fields = dict(zip(header, cells))
    patterns = PATTERN.findall("\n".join(lines))
    for root, pattern in patterns:
        if all(
            key in fields for key in re.findall(r"\{([^{}]+)\}", pattern)
        ):
            suffix = re.sub(r"\{([^{}]+)\}", lambda m: fields[m[1]], pattern)
            if "://" not in root and not Path(suffix).is_absolute() and ".." not in Path(suffix).parts:
                yield "Derived (verify): " + str((path.parent / root / suffix).resolve())


def location(path, i):
    return f"{path.relative_to(ROOT)}:{i+1}"


def group_path(key):
    key = "experiments" if key.casefold() == "experiments" else key.upper()
    if key == "experiments" or GROUP.fullmatch(key):
        path = ROOT / "04_experiments" / (key + ".md")
        if path.is_file() and not path.is_symlink() and not path.parent.is_symlink():
            return path
    return None


def tree():
    for p in sorted(ROOT.iterdir()):
        if not p.is_dir() or p.is_symlink():
            continue
        yield p.name
        if p.name != "04_experiments":
            continue
        todo = [(group_path("experiments"), 1)]
        seen = set()
        while todo:
            node, depth = todo.pop()
            if not node or node in seen:
                continue
            seen.add(node)
            lines = read(node)
            title = next((s[2:] for s in lines if s.startswith("# ")), "")
            yield "  " * depth + f"{node.stem} {title}"
            children = [group_path(label) for line in lines for label, dst in LINK.findall(line)
                        if GROUP.fullmatch(label) and dst == label + ".md"]
            todo.extend((child, depth+1) for child in reversed(children))


def sections(lines, key):
    """Select headings and table entries, falling back to literal mentions."""
    covered = set()
    for i, line in enumerate(lines):
        h = HEADING.match(line)
        if h and ID.match(h[2]) and ID.match(h[2])[0] == key:
            end = i+1
            while end < len(lines):
                other = HEADING.match(lines[end])
                if other and len(other[1]) <= len(h[1]):
                    break
                end += 1
            covered.update(range(i, end))
            yield i, "\n".join(lines[i:end]).strip(), None
    for i, header, cells in rows(lines):
        if i not in covered and key in ID.findall(lines[i]):
            covered.add(i)
            yield i, lines[i], (header, cells)
    for i, line in enumerate(lines):
        if i not in covered and key in ID.findall(line):
            yield i, line, None


def records(args):
    key = args.terms[0].upper()
    group = group_path(key)
    if args.action == "links" and group and not args.reverse:
        for i, line in enumerate(read(group)):
            if LINK.search(line) or ID.search(line):
                yield location(group, i) + " " + line.strip()
        return
    if args.action == "get" and group:
        lines = read(group)
        end = next((i for i, s in enumerate(lines) if s.lstrip().startswith("|")), len(lines))
        yield location(group, 0) + " " + "\n".join(lines[:end]).strip()
        return
    for path in sorted(ROOT.rglob("*.md")):
        if path.is_symlink() or not path.is_file() or ROOT not in path.resolve().parents:
            continue
        if args.scope and args.scope.casefold() not in str(path.relative_to(ROOT)).casefold():
            continue
        lines = read(path)
        if args.action == "search":
            for i, line in enumerate(lines):
                if all(term.casefold() in line.casefold() for term in args.terms):
                    yield location(path, i) + " " + line.strip()
            continue
        if args.action == "links" and args.reverse:
            for i, line in enumerate(lines):
                if (key in ID.findall(line) or (group and any(
                    (path.parent / url.split("#")[0]).resolve() == group
                    for _, url in LINK.findall(line) if "://" not in url
                ))) and not re.match(
                    rf"^\s*(?:#+|\|)\s*{re.escape(key)}(?![A-Za-z0-9_-])", line
                ):
                    yield location(path, i) + " " + line.strip()
            continue
        for i, text, table in sections(lines, key):
            loc = location(path, i)
            if args.action == "links":
                if not re.match(rf"^(?:#+|\|)\s*{re.escape(key)}(?![A-Za-z0-9_-])", text):
                    continue
                refs = [ref for ref in ID.findall(text) if ref != key]
                refs.extend(f"[{label}]({url})" for label, url in LINK.findall(text))
                if refs:
                    yield loc + " " + " ".join(dict.fromkeys(refs))
            elif table:
                header, cells = table
                body = " | ".join(f"{h}={v}" for h, v in zip(header, cells))
                yield "\n".join([loc + " " + body, *evidence(path, lines, header, cells)])
            else:
                yield loc + " " + text


def main():
    parser = argparse.ArgumentParser(description="Read local notes. Use Markdown for gaps and verify sources.")
    cmds = parser.add_subparsers(dest="action", required=True)
    for name, help_text in [
        ("tree", "topics and groups"), ("get", "ID matches or summary of G01 / experiments"),
        ("search", "all terms on one line"), ("group", "table rows, e.g. G01 or experiments"),
        ("links", "ID references and links, or --reverse mentions"),
    ]:
        sub = cmds.add_parser(name, help=help_text)
        if name != "tree":
            sub.add_argument("terms", nargs="+" if name == "search" else 1)
        if name in ("get", "search", "links"):
            sub.add_argument("--scope", help="path substring, e.g. experiments")
        if name == "links":
            sub.add_argument("--reverse", action="store_true")
        if name == "group":
            sub.add_argument("--format", choices=["text", "csv"], default="text")
        sub.add_argument("--limit", type=int, default=30 if name in ("tree", "group") else 10)
        sub.add_argument("--offset", type=int, default=0)
    args = parser.parse_args()
    if args.limit < 1 or args.offset < 0:
        parser.error("Use positive limit and nonnegative offset")
    if not (ROOT / "INDEX.md").is_file():
        parser.error("Run the installed copy inside Labmory/")
    csv_mode = getattr(args, "format", None) == "csv"
    if args.action == "tree":
        results = list(tree())
    elif args.action == "group":
        path = group_path(args.terms[0])
        if not path:
            parser.error("Unknown group. Check tree or search the original Markdown.")
        results = list(rows(read(path)))
        if csv_mode and len({tuple(labels) for _, labels, _ in results}) > 1:
            parser.error("Mixed table schemas. Use --format text or read Markdown.")
    else:
        key = args.terms[0].upper()
        if args.action != "search" and key != "EXPERIMENTS" and not ID.fullmatch(key):
            if args.action != "get" or not args.terms[0].strip():
                parser.error("Expected ID such as EXP-001. Use search for free text.")
            print("[fallback: non-ID -> search]")
            args.action = "search"
        results = list(records(args))
    start = args.offset
    page = results[start:start+args.limit]
    end = start + len(page)
    msg = f"{start+1 if page else 0}-{end if page else 0}/{len(results)}"
    if end < len(results):
        msg += f" remaining={len(results)-end} next: --offset {end}"
    if not page:
        msg += " No rows here. Check offset, scope or source Markdown."
    print(msg, file=sys.stderr if csv_mode else sys.stdout)
    if args.action != "group":
        for entry in page:
            print(entry)
    else:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        header = None
        for i, labels, values in page:
            if header != labels:
                header = labels
                if csv_mode:
                    writer.writerow(labels)
                else:
                    print(location(path, i), " | ".join(labels))
            if csv_mode:
                writer.writerow(values)
            else:
                print(" | ".join(values))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Read-only retrieval from local Labmory Markdown. No index files or dependencies."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
ID = re.compile(r"(?i)(?<![A-Za-z0-9_-])(?:[A-Z][A-Z0-9_]*-\d+|G\d+(?:-\d+)*)(?![A-Za-z0-9_-])")
GROUP = re.compile(r"G\d+(?:-\d+)*")
LINK = re.compile(r"(!?)\[([^\]]*)\]\(([^)]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.+)")
PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+/)\)[^\n`]*`([^\n`]*\{[^{}]+\}[^\n`]*)`")


def read(path):
    return path.read_text(encoding="utf-8-sig").splitlines()


CODE = re.compile(r"(\x60+)(.*?)\1")
DEFINITION = re.compile(r"^\s*(?:#+\s+|\|\s*)[*_~\[]*")


def body(lines):
    """Exclude comments and fenced examples without shifting source line numbers."""
    fence = None
    comment = False
    for line in lines:
        if fence:
            if re.fullmatch(fence, line.strip()):
                fence = None
            yield ""
            continue
        start = re.match(r"^\s*(\x60{3,}|~{3,})", line)
        if start and not comment:
            marker = start[1]
            fence = marker[0] + "{%d,}" % len(marker)
            yield ""
            continue
        visible = ""
        while line:
            if comment:
                _, end, line = line.partition("-->")
                comment = not end
            else:
                part, begin, line = line.partition("<!--")
                visible += part
                comment = bool(begin)
        yield visible


def prose(line):
    return CODE.sub(" ", line)


def local_links(path, line):
    for image, label, target in LINK.findall(prose(line)):
        target = target.strip().partition(" ")[0]
        part = target.partition("#")[0]
        if part and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", part):
            yield "" if image else label, target, (path.parent / part).resolve()


def ids(line):
    # Filenames are not citations. Keep visible labels and ID anchors.
    text = LINK.sub(lambda m: m[2] + " " + m[3].partition("#")[2], prose(line))
    return [s.upper() for s in ID.findall(text)]


def owner(line):
    prefix = DEFINITION.match(line)
    match = ID.match(line, prefix.end()) if prefix else None
    return match[0].upper() if match else None


def rows(lines, errors=None):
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
        elif header[0].casefold() in ("child link", "子组链接"):
            continue
        elif len(header) == len(cells):
            yield i, header, cells
        elif errors is not None:
            errors.append(i+1)


def evidence_rules(path, lines, i):
    # Only declarations between the preceding heading/table and this table apply.
    while i and lines[i-1].lstrip().startswith("|"):
        i -= 1
    patterns = set()
    for line in reversed(lines[:i]):
        if HEADING.match(line) or line.lstrip().startswith("|"):
            break
        for root, pattern in PATTERN.findall(line):
            if any(url == root for _, url, _ in local_links(path, line)):
                patterns.add((root, pattern))
    return patterns


def evidence_path(path, patterns, header, cells):
    if not patterns:
        return None
    root, pattern = next(iter(patterns))
    keys = re.findall(r"\{([^{}]+)\}", pattern)
    fields = dict(zip(header, cells))
    if len(patterns) != 1 or any(header.count(k) != 1 or not fields.get(k) for k in keys):
        raise ValueError("Ambiguous evidence rule or missing field. Check the original table.")
    suffix = re.sub(r"\{([^{}]+)\}", lambda m: fields[m[1]], pattern)
    if Path(suffix).is_absolute() or ".." in Path(suffix).parts:
        raise ValueError("Invalid evidence path. Check the original table.")
    return (path.parent / root / suffix).resolve()


def evidence(path, lines, i, header, cells):
    try:
        target = evidence_path(path, evidence_rules(path, lines, i), header, cells)
        if target:
            yield f"Derived (verify): {target}"
    except (ValueError, OSError, RuntimeError) as exc:
        yield str(exc)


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
            lines = list(body(read(node)))
            title = next((s[2:] for s in lines if s.startswith("# ")), "")
            yield "  " * depth + f"{node.stem} {title}"
            children = [group_path(label) for line in lines for label, _, dst in local_links(node, line)
                        if GROUP.fullmatch(label) and dst == group_path(label)]
            todo.extend((child, depth+1) for child in reversed(children))


def sections(lines, key):
    """Select headings and table entries, falling back to literal mentions."""
    covered = set()
    for i, line in enumerate(lines):
        h = HEADING.match(line)
        if h and owner(line) == key:
            end = i+1
            while end < len(lines):
                other = HEADING.match(lines[end])
                if other and len(other[1]) <= len(h[1]):
                    break
                end += 1
            covered.update(range(i, end))
            yield i, "\n".join(lines[i:end]).strip(), None
    for i, header, cells in rows(lines):
        if i not in covered and key in ids(lines[i]):
            covered.add(i)
            yield i, lines[i], (header, cells)
    for i, line in enumerate(lines):
        if i not in covered and key in ids(line):
            yield i, line, None


def records(args):
    key = args.terms[0].upper()
    group = group_path(key)
    if group and (args.action == "get" or (args.action == "links" and not args.reverse)):
        if args.scope and args.scope.casefold() not in str(group.relative_to(ROOT)).casefold():
            return
        lines = list(body(read(group)))
        if args.action == "links":
            for i, line in enumerate(lines):
                if LINK.search(prose(line)) or ids(line):
                    yield location(group, i) + " " + line.strip()
        else:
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
        lines = list(body(lines))
        if args.action == "links" and args.reverse:
            for i, line in enumerate(lines):
                target = group and any(dst == group for _, _, dst in local_links(path, line))
                if target or (owner(line) != key and key in ids(line)):
                    yield location(path, i) + " " + line.strip()
            continue
        for i, text, table in sections(lines, key):
            loc = location(path, i)
            if args.action == "links":
                if owner(text) != key:
                    continue
                refs = [ref for ref in ids(text) if ref != key]
                refs.extend(f"[{label}]({url})" for image, label, url in LINK.findall(prose(text))
                            if not image and label.upper() != key)
                if refs:
                    yield loc + " " + " ".join(dict.fromkeys(refs))
            elif table:
                header, cells = table
                record = " | ".join(f"{h}={v}" for h, v in zip(header, cells))
                yield "\n".join([loc + " " + record, *evidence(path, lines, i, header, cells)])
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
    if hasattr(args, "terms"):
        args.terms = [term.strip() for term in args.terms]
        if not all(args.terms):
            parser.error("Empty query term")
    if args.limit < 1 or args.offset < 0:
        parser.error("Use positive limit and nonnegative offset")
    if not (ROOT / "INDEX.md").is_file():
        parser.error("Run the installed copy inside Labmory/")
    csv_mode = getattr(args, "format", None) == "csv"
    needs_root = args.action == "tree" or (
        args.action != "search" and args.terms[0].casefold() == "experiments"
    )
    if needs_root and not group_path("experiments"):
        parser.error("Missing or unavailable 04_experiments/experiments.md")
    if args.action == "tree":
        results = list(tree())
    elif args.action == "group":
        path = group_path(args.terms[0])
        if not path:
            parser.error(f"Missing or unavailable group: {args.terms[0]}. Check tree or source Markdown.")
        errors = []
        lines = list(body(read(path)))
        if any(dst.parent == path.parent and (dst.match("archive_*.md") or GROUP.fullmatch(label))
               for line in lines for label, _, dst in local_links(path, line)):
            print("Current page only. Check linked archives and child groups for full history.",
                  file=sys.stderr)
        results = list(rows(lines, errors))
        if errors:
            message = (f"Incomplete table: parsed={len(results)}, failed={len(errors)}. "
                       f"Unparsed row lines: {errors}")
            if csv_mode:
                parser.error(message)
            print(message, file=sys.stderr)
        if csv_mode and len({tuple(labels) for _, labels, _ in results}) > 1:
            parser.error("Mixed table schemas. Use --format text or read Markdown.")
    else:
        key = args.terms[0].upper()
        if args.action != "search" and key != "EXPERIMENTS" and not ID.fullmatch(key):
            if args.action != "get":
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

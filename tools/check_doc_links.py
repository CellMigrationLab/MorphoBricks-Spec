#!/usr/bin/env python3
"""Check repository-relative inline Markdown links in the Spec documentation.

External URLs and reference-style links are not checked. Heading slugs follow
GitHub's common ATX-heading conventions, including repeated headings.
"""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

CODE_SPAN = re.compile(r"(\x60+)(?:(?!\1).)+?\1")
"""An inline code span: its text is shown literally, never a link."""
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")


def lines(path):
    fence = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        marker = re.match(r"^\s{0,3}(\x60{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence is None:
            yield number, line


def anchors(path):
    result = set()
    for _, line in lines(path):
        match = HEADING.match(line)
        if match:
            name = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", match.group(1))
            name = re.sub(r"<[^>]*>", "", name).lower()
            slug = re.sub(r"[^\w\- ]", "", name).replace(" ", "-")
            candidate, count = slug, 0
            while candidate in result:
                count += 1
                candidate = f"{slug}-{count}"
            result.add(candidate)
        result.update(re.findall(r'<a\s+(?:id|name)=["\x27]([^"\x27]+)', line))
    return result


def check(root, paths):
    issues, checked, cache = [], 0, {}
    for path in paths:
        for number, line in lines(path):
            for raw in LINK.findall(CODE_SPAN.sub("", line)):
                link = urlsplit(raw)
                if link.scheme or link.netloc:
                    continue
                checked += 1
                target = (path.parent / unquote(link.path)).resolve() if link.path else path
                if not target.is_relative_to(root) or not target.exists():
                    issues.append(f"{path.relative_to(root)}:{number}: missing target {raw}")
                elif link.fragment and target.suffix.lower() == ".md":
                    if target not in cache:
                        cache[target] = anchors(target)
                    if unquote(link.fragment) not in cache[target]:
                        issues.append(f"{path.relative_to(root)}:{number}: missing anchor {raw}")
    return checked, issues


def documents(root):
    """Return every Markdown document of the repository, but the data folders under ``fixtures/``."""
    found = []
    for path in sorted(root.rglob("*.md")):
        parts = path.relative_to(root).parts
        if ".git" in parts or (parts[0] == "fixtures" and len(parts) > 2):
            continue
        found.append(path)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    checked, issues = check(root, documents(root))
    for issue in issues:
        print(issue)
    print(f"{checked} relative inline links checked; {len(issues)} issues")
    return bool(issues)


if __name__ == "__main__":
    sys.exit(main())

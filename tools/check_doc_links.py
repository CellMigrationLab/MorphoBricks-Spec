#!/usr/bin/env python3
"""Check repository-relative inline Markdown links in the Spec documentation.

External URLs and reference-style links are not checked. Heading slugs follow
GitHub's common ATX-heading conventions, including repeated headings.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "gates"))
from doc_links import anchors, check, lines  # noqa: E402,F401  (shared with D1/D2, ADR 0016 S5)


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

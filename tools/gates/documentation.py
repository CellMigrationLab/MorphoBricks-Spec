"""Draft D1/D2: the MorphoBricks README and entry-guide structure.

This is a proposal, not an accepted Spec gate. Run offline with Python 3.11+:
    python tools/gates/documentation.py [BRICK_ROOT]

Only literal, column-zero ATX headings in the two source Markdown files are
part of this contract. No website, imports of the brick, or network are needed.
The checker is deliberately not a general Markdown renderer or scientific audit.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))  # ``python -I`` does not add the script's folder

import documentation_usage  # noqa: E402

README = "README.md"
GUIDE = "docs/usage.md"
APPLICATIONS = "What can you use it for?"
REQUIRED = {
    README: (
        "What it does",
        APPLICATIONS,
        "Supported inputs",
        "What you get",
        "Get started",
        "Limitations",
        "Documentation",
    ),
    GUIDE: (
        "Before you start",
        "Installation",
        "Prepare your inputs",
        "Your first analysis",
        "Change the settings",
        "Check that it worked",
        "If something does not work",
    ),
}
GATES = {README: "D1", GUIDE: "D2"}
ATX = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*$")
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
RAW_BLOCK = re.compile(r"^\s*<(details|div|pre|script|style|textarea|table|section|article|figure)\b[^>]*>", re.I)
# Any other CommonMark type-6 HTML block start: raw HTML up to the next blank line, never Markdown.
HTML_BLOCK = re.compile(
    r"^[ ]{0,3}</?(address|aside|blockquote|center|dd|dir|dl|dt|fieldset|footer|form|h[1-6]|header|hr|li|main|"
    r"nav|ol|p|summary|ul)(?:\s|/?>|$)", re.I)
# The required link uses this deliberately simple, portable Markdown form.
GUIDE_LINK = re.compile(r"(?<![!\\])\[[^\]\n]+\]\((?:\./)?docs/usage\.md\)")
# One portable, standalone inline Markdown image; not a linked badge or HTML.
FIGURE = re.compile(r"^[ ]{0,3}!\[([^\]\n]+)\]\(([^\s()<>]+)\)[ \t]*$")
IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".avif"})
INLINE_CODE = re.compile(r"(`+)(?!`)(.*?)\1(?!`)")
PLACEHOLDER = re.compile(r"^(?:TODO|TBD|FIXME|WIP|PLACEHOLDER|COMING SOON|\.\.\.)[.!:]?$", re.I)


@dataclass(frozen=True)
class Issue:
    """Stable finding data; adapt to scan.Finding when the draft is adopted."""

    gate: str
    file: str
    section: str
    rule: str
    size: int
    detail: str

    @property
    def key(self) -> str:
        return f"{self.gate} {self.file}::{self.section} {self.rule}"


@dataclass
class Section:
    title: str
    line: int
    has_content: bool = False
    prose: list[str] = field(default_factory=list)


@dataclass
class Page:
    titles: list[tuple[str, int]] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)
    unclosed: list[tuple[str, int]] = field(default_factory=list)
    blocks: list[documentation_usage.Block] = field(default_factory=list)


def heading_text(line: str) -> tuple[int, str] | None:
    """Accept only column-zero ATX headings, with optional closing hashes."""
    match = ATX.fullmatch(line)
    if match is None:
        return None
    title = re.sub(r"[ \t]+#+[ \t]*$", "", match[2]).strip()
    return len(match[1]), "" if re.fullmatch(r"#+", title) else title


def strip_comments(line: str, in_comment: bool) -> tuple[str, bool]:
    """Remove HTML comments outside code spans; preserve literal inline code."""
    if not in_comment:
        # Protect code spans from being mistaken for comment delimiters.
        spans = list(INLINE_CODE.finditer(line))
    else:
        spans = []
    result = []
    pos = 0
    while pos < len(line):
        if in_comment:
            end = line.find("-->", pos)
            if end < 0:
                return "".join(result), True
            pos = end + 3
            in_comment = False
            continue
        start = line.find("<!--", pos)
        if start < 0:
            result.append(line[pos:])
            break
        if any(span.start() <= start < span.end() for span in spans):
            span = next(span for span in spans if span.start() <= start < span.end())
            result.append(line[pos:span.end()])
            pos = span.end()
            continue
        result.append(line[pos:start])
        pos = start + 4
        in_comment = True
    return "".join(result), in_comment


def substantive(line: str) -> bool:
    """A minimal non-empty check, not an assessment of prose quality."""
    text = line.strip()
    if not text or PLACEHOLDER.fullmatch(text):
        return False
    # Horizontal rules, empty list markers and table separators are not content.
    if re.fullmatch(r"[\s|:\-*_]+", text) or re.fullmatch(r"(?:[-+*]|\d+[.)])\s*", text):
        return False
    return True


def parse_page(text: str) -> Page:
    """Scan the project's restricted Markdown source convention.

    Fences (including indented fences), comments and common raw HTML containers
    cannot supply headings or the required guide link. Indented code and quoted
    headings are not top-level headings. This is not a full CommonMark parser.
    """
    page = Page()
    current: Section | None = None
    fence: tuple[str, int, int] | None = None
    block: documentation_usage.Block | None = None
    comment = False
    comment_line = 0
    raw: tuple[str, int, int] | None = None
    html = False
    indent = 0
    for number, line in enumerate(text.splitlines(), 1):
        if html:
            html = bool(line.strip())
            continue
        if fence is not None:
            char, length, _ = fence
            if re.fullmatch(rf"[ \t]*{re.escape(char)}{{{length},}}[ \t]*", line):
                fence = None
                if block is not None:
                    page.blocks.append(block)
                block = None
            else:
                if block is not None:
                    # CommonMark: remove up to the opening fence's indentation from each content line.
                    block[2].append(line[min(indent, len(line) - len(line.lstrip(" "))):])
                if current is not None and substantive(line):
                    current.has_content = True
            continue
        if raw is not None:
            tag, start, depth = raw
            depth += len(re.findall(rf"<{tag}\b[^>]*>", line, re.I))
            depth -= len(re.findall(rf"</{tag}\s*>", line, re.I))
            raw = (tag, start, depth) if depth > 0 else None
            # Raw HTML is not evidence that a required section has content.
            continue
        was_comment = comment
        clean, comment = strip_comments(line, comment)
        if comment and not was_comment:
            comment_line = number
        # Opening a fence inside a comment is not a fence.
        match = FENCE.fullmatch(clean)
        if match and not comment:
            token, info = match.groups()
            if token[0] == "~" or "`" not in info:
                fence = token[0], len(token), number
                indent = len(clean) - len(clean.lstrip(" "))
                language = info.strip().split(maxsplit=1)
                block = (current.title if current else "<page>", language[0].lower() if language else "", [])
                continue
        match = RAW_BLOCK.match(clean)
        if match:
            tag = match[1]
            depth = len(re.findall(rf"<{tag}\b[^>]*>", clean, re.I))
            depth -= len(re.findall(rf"</{tag}\s*>", clean, re.I))
            if depth > 0:
                raw = tag, number, depth
            continue
        if not comment and HTML_BLOCK.match(clean):
            html = True
            continue
        # A required heading must start at column zero in the original source,
        # not become a heading after stripping a preceding comment.
        found = heading_text(clean) if line.startswith("#") and not was_comment else None
        if found is not None:
            level, title = found
            if level == 1:
                page.titles.append((title, number))
                current = None
            elif level == 2:
                current = Section(title, number)
                page.sections.append(current)
            continue
        if current is not None and substantive(clean):
            current.has_content = True
            # Require the navigational link in visible, non-code Markdown.
            if not clean.startswith(("    ", "\t", ">")):
                current.prose.append(INLINE_CODE.sub("", clean))
    if fence is not None:
        page.unclosed.append(("fence", fence[2]))
    if comment:
        page.unclosed.append(("comment", comment_line))
    if raw is not None:
        page.unclosed.append(("raw HTML container", raw[1]))
    return page


def local_figure(root: Path, line: str) -> bool:
    """Recognise a portable Markdown image pointing to a non-empty local asset.

    This is a path and markup check, not an image decoder or a scientific review.
    """
    match = FIGURE.fullmatch(line)
    if not match or not match[1].strip():
        return False
    try:
        target = unquote(match[2], errors="strict")
        if any(c in target for c in (":", "?", "#", "\\", "\x00")):
            return False
        relative = PurePosixPath(target)
        if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() not in IMAGE_SUFFIXES:
            return False
        asset = (root / relative).resolve()
        return asset.is_relative_to(root) and asset.is_file() and asset.stat().st_size > 0
    except (OSError, UnicodeError, ValueError, RuntimeError):
        return False


def check_page(file: str, page: Page, root: Path) -> list[Issue]:
    """Check required sections once, in order, and with actual content."""
    gate, required = GATES[file], REQUIRED[file]
    issues: list[Issue] = []

    def add(section: str, rule: str, detail: str, size: int = 1) -> None:
        issues.append(Issue(gate, file, section, rule, size, detail))

    for kind, line in page.unclosed:
        add("<page>", f"unclosed-{kind}", f"line {line}: unclosed {kind}")
    if len(page.titles) != 1 or not page.titles[0][0]:
        add("<page>", "title", "Expected exactly one non-empty top-level # title.", max(1, len(page.titles) - 1))
    elif page.sections and page.titles[0][1] > page.sections[0].line:
        add("<page>", "title-order", "The title must precede all level-2 sections.")
    positions: list[int] = []
    for title in required:
        matches = [section for section in page.sections if section.title == title]
        if not matches:
            add(title, "missing-section", f"Missing required heading: ## {title}")
            continue
        positions.append(matches[0].line)
        if len(matches) > 1:
            add(title, "duplicate-section", f"Required heading occurs {len(matches)} times.", len(matches) - 1)
        if not any(section.has_content for section in matches):
            add(title, "empty-section", "Required section has no content (or only a placeholder).")
    if positions != sorted(positions):
        add("<page>", "section-order", "Required sections must occur in this order: " + "; ".join(required))
    # Supplemental level-2 sections are permitted after the essential sections.
    if positions:
        last = max(positions)
        extras: dict[str, list[int]] = {}
        for section in page.sections:
            if section.line < last and section.title not in required:
                extras.setdefault(section.title, []).append(section.line)
        for title, lines in extras.items():
            add(title, "extra-section", f"line {lines[0]}: move optional level-2 sections after the essential sections or use a subsection.", len(lines))
    if file == README:
        applications = [section for section in page.sections if section.title == APPLICATIONS]
        if applications and not any(local_figure(root, line) for s in applications for line in s.prose):
            add(APPLICATIONS, "figure", "Include a standalone Markdown image with descriptive alt text and a non-empty local image file inside the repository.")
        if applications and not any(substantive(line) and not FIGURE.fullmatch(line)
                                    for s in applications for line in s.prose):
            add(APPLICATIONS, "application-text", "Explain the scientific applications in text as well as a figure.")
        started = [section for section in page.sections if section.title == "Get started"]
        if started and not any(GUIDE_LINK.search(line) for s in started for line in s.prose):
            add("Get started", "guide-link", "Link directly to docs/usage.md with [link text](docs/usage.md).")
    first = [line for section in page.sections if section.title == "Your first analysis" for line in section.prose]
    for section, rule, detail, size in documentation_usage.content_findings(root, file, page.blocks, first):
        add(section, rule, detail, size)
    return issues


def findings(root: Path) -> list[Issue]:
    """Check both fixed paths; missing/unreadable files are reported, never skipped."""
    root = root.resolve()
    issues: list[Issue] = []
    for name in REQUIRED:
        path = root / name
        try:
            if not path.resolve().is_relative_to(root):
                raise OSError("path escapes the brick root")
            text = path.read_text(encoding="utf-8-sig")  # a BOM is valid UTF-8
        except (OSError, UnicodeError, RuntimeError) as exc:
            issues.append(Issue(GATES[name], name, "<page>", "unreadable", 1, str(exc)))
            continue
        issues.extend(check_page(name, parse_page(text), root))
    # Same stable issue key convention as G2; no line numbers in keys.
    unique: dict[str, Issue] = {}
    for issue in issues:
        if issue.key not in unique or issue.size > unique[issue.key].size:
            unique[issue.key] = issue
    return sorted(unique.values(), key=lambda issue: issue.key)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd(), help="brick root (default: working directory)")
    args = parser.parse_args(argv)
    issues = findings(args.root)
    for issue in issues:
        print(f"{issue.key}: {issue.detail}")
    if issues:
        print(f"Documentation draft gate: {len(issues)} finding(s).")
        return 1
    print("Documentation draft gate: D1/D2 passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Write a brick's feature glossary from its code, and check that the page still matches.

For a brick without a generator of its own, vendored byte for byte with
``tools/vendor_glossary.py`` (``docs/vendoring.md``, "The glossary tool"). A brick has only a small
Python file whose ``features()`` lists its features from its own code, and a table in its
``pyproject.toml``::

    [tool.morphobricks.glossary]
    module = "tools/glossary_features.py"
    page = "docs/advanced/feature-glossary.md"
    title = "Feature glossary"
    intro = "Every feature this brick measures today."  # optional Markdown, without headings
    index_columns = ["Priority"]                        # optional: extras the index shows too

Run it in the brick, in an environment where the brick can be imported::

    python tools/glossary_tool.py write
    python tools/glossary_tool.py check

``features()`` returns a list of mappings. Each has ``key``, ``column``, ``family``,
``definition``, ``formula``, ``unit`` and ``undefined_when`` (one text, or a list of texts), and
may have ``cellprofiler``, ``status`` and ``extra`` (a mapping of label to text). Every text is one
line, written as given: this tool works out nothing, no unit either. ``column``, ``formula`` and the
key are shown as code; every other text is Markdown, in which a word in angle brackets such as
``<region>`` stays visible instead of being read as an HTML tag.

Exit codes: 0 written, or the page matches; 1 the page differs from the code; 2 a feature, the
declaration, the brick's code or the page cannot be used. Standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
import tomllib
import traceback
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

REQUIRED = ("key", "column", "family", "definition", "formula", "unit", "undefined_when")
OPTIONAL = ("cellprofiler", "status", "extra")
TABLE = "tool.morphobricks.glossary"
_KEY = re.compile(r"[A-Za-z0-9_.-]+")
_CODE_SPAN = re.compile(r"((?<!`)(`+)(?!`).+?(?<!`)\2(?!`))")
_TAG = re.compile(r"<(?=[A-Za-z/!?])(?!https?://)")
_LABELS = ("Formula", "Unit", "Undefined when", "CellProfiler", "Status")
"""The labels of an entry's own lines: an extra may not take one."""
_CODE_FAULTS = (
    ArithmeticError,
    AssertionError,
    AttributeError,
    ImportError,
    LookupError,
    NameError,
    OSError,
    RuntimeError,
    SyntaxError,
    TypeError,
    ValueError,
)
"""What a brick's ``features()`` file may raise: exit code 2, not "the page differs"."""


class GlossaryError(ValueError):
    """A feature list, declaration or page that cannot be used; ``problems`` names each fault."""

    def __init__(self, problems: Iterable[str]) -> None:
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))


@dataclass(frozen=True)
class Config:
    """The brick's ``[tool.morphobricks.glossary]`` table."""

    module: str
    page: str
    title: str
    intro: str = ""
    index_columns: tuple[str, ...] = ()


def _text_problem(value: object) -> str:
    """Return what is wrong with one text, or an empty string."""
    if not isinstance(value, str):
        return f"must be text, not {type(value).__name__}"
    if not value.strip():
        return "is empty"
    if value != value.strip() or len(value.splitlines()) > 1:
        return "must be one line without spaces around it"
    return ""


def _undefined_problems(cases: object) -> list[str]:
    """Return every fault of ``undefined_when``: one text, or a list of at least one."""
    if not isinstance(cases, (list, tuple)):
        cases = [cases]
    if not cases:
        return ["undefined_when is empty"]
    return [f"undefined_when {fault}" for case in cases if (fault := _text_problem(case))]


def _extra_problems(extra: object) -> list[str]:
    """Return every fault of ``extra``: labels and texts, no label the tool uses itself."""
    if not isinstance(extra, Mapping):
        return ["extra must be a mapping of label to text"]
    problems = [f"extra {label!r} is a label of the tool" for label in extra if label in _LABELS]
    for label, text in extra.items():
        fault = _text_problem(label)
        problems += [f"extra label {label!r} {fault}"] if fault else []
        fault = _text_problem(text)
        problems += [f"extra {label!r} {fault}"] if fault else []
    return problems


def _feature_problems(feature: Mapping) -> list[str]:
    """Return every fault of one feature."""
    problems = [f"{name} is missing" for name in REQUIRED if name not in feature]
    known = [*REQUIRED, *OPTIONAL]
    unknown = sorted(str(name) for name in feature if name not in known)
    if unknown:
        problems.append(f"unknown fields {unknown}; known: {known}")
    for name in known:
        if name not in feature:
            continue
        if name == "undefined_when":
            problems += _undefined_problems(feature[name])
        elif name == "extra":
            problems += _extra_problems(feature[name])
        elif fault := _text_problem(feature[name]):
            problems.append(f"{name} {fault}")
        elif name == "key" and not _KEY.fullmatch(feature[name]):
            problems.append("key may hold only letters, digits, '_', '.' and '-'")
    return problems


def check_features(features: Sequence[Mapping]) -> None:
    """Refuse a list with a missing, empty or unknown field or a repeated key, naming them all."""
    if not isinstance(features, (list, tuple)):
        raise GlossaryError([f"features() must return a list, not {type(features).__name__}"])
    if not features:
        raise GlossaryError(["features() returned no feature"])
    problems: list[str] = []
    seen: dict[str, int] = {}
    for number, feature in enumerate(features, 1):
        if not isinstance(feature, Mapping):
            problems.append(f"feature {number}: must be a mapping, not {type(feature).__name__}")
            continue
        key = feature.get("key")
        name = f"feature {key!r}" if isinstance(key, str) and key.strip() else f"feature {number}"
        problems += [f"{name}: {problem}" for problem in _feature_problems(feature)]
        if isinstance(key, str) and key in seen:
            problems.append(f"{name}: the key is used twice (features {seen[key]} and {number})")
        elif isinstance(key, str):
            seen[key] = number
    if problems:
        raise GlossaryError(problems)


def _code(text: str) -> str:
    """Return ``text`` as a Markdown code span that shows it unchanged, whatever it holds."""
    fence = "`" * (max(map(len, re.findall("`+", text)), default=0) + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def _shown(text: str) -> str:
    """Return Markdown ``text`` with ``<`` escaped where a browser would hide a tag."""
    pieces = _CODE_SPAN.split(text)  # text, code span, its fence, text, ...
    pieces[::3] = [_TAG.sub(r"\\<", piece) for piece in pieces[::3]]
    del pieces[2::3]
    return "".join(pieces)


def _row(cells: Iterable[str]) -> str:
    """Return one table row; a ``|`` in a cell is escaped, as it would end the cell."""
    return "| " + " | ".join(cell.replace("|", r"\|") for cell in cells) + " |"


def _anchors(headings: Iterable[str]) -> list[str]:
    """Return the anchor GitHub gives each heading of a page, in order (a repeat gets ``-1``)."""
    used: set[str] = set()
    anchors = []
    for heading in headings:
        base = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        anchor, repeat = base, 0
        while anchor in used:
            repeat += 1
            anchor = f"{base}-{repeat}"
        used.add(anchor)
        anchors.append(anchor)
    return anchors


def _entry(feature: Mapping) -> str:
    """Return one feature's entry."""
    cases = feature["undefined_when"]
    lines = [
        f"### {feature['key']}",
        "",
        _code(feature["column"]),
        "",
        _shown(feature["definition"]),
        "",
        f"- **Formula:** {_code(feature['formula'])}",
        f"- **Unit:** {_shown(feature['unit'])}",
        f"- **Undefined when:** {_shown(cases if isinstance(cases, str) else '; '.join(cases))}",
    ]
    lines += [f"- **{label}:** {_shown(text)}" for label, text in feature.get("extra", {}).items()]
    for label, name in (("CellProfiler", "cellprofiler"), ("Status", "status")):
        if name in feature:
            lines.append(f"- **{label}:** {_shown(feature[name])}")
    return "\n".join(lines)


def _index(
    features: Sequence[Mapping], links: Mapping[str, str], index_columns: Sequence[str]
) -> str:
    """Return the index table; the status column is there when a feature has a status."""
    status = ["Status"] if any("status" in feature for feature in features) else []
    columns = ["Feature", "Column", "Family", "Unit", *index_columns, *status]
    rows = [_row(columns), _row(["---"] * len(columns))]
    for feature in features:
        extra = feature.get("extra", {})
        texts = [feature["family"], feature["unit"], *(extra.get(c, "") for c in index_columns)]
        texts += [feature.get("status", "")] if status else []
        link = f"[`{feature['key']}`](#{links[feature['key']]})"
        rows.append(_row([link, _code(feature["column"]), *map(_shown, texts)]))
    return "\n".join(rows)


def render(
    features: Sequence[Mapping],
    *,
    title: str,
    intro: str = "",
    index_columns: Sequence[str] = (),
) -> str:
    """Return the glossary page: title, intro, index, then the entries family by family.

    The index keeps the order of ``features``; families come in the order they first appear. The
    same input always gives the same text.
    """
    check_features(features)
    labels = {label for feature in features for label in feature.get("extra", {})}
    unknown = [column for column in index_columns if column not in labels]
    if unknown:
        raise GlossaryError([f"index_columns: no feature has an extra {c!r}" for c in unknown])
    families: dict[str, list[Mapping]] = {}
    for feature in features:
        families.setdefault(feature["family"], []).append(feature)
    entries = []
    headings = [(title, ""), ("Index", "")]  # each heading, and the key of the feature it is for
    for family, members in families.items():
        entries += [f"## {_shown(family)}", *map(_entry, members)]
        headings += [(family, ""), *((feature["key"], feature["key"]) for feature in members)]
    anchors = _anchors(text for text, _ in headings)
    links = {key: anchor for (_, key), anchor in zip(headings, anchors, strict=True) if key}
    parts = [
        f"# {title}",
        "<!-- Generated by `python tools/glossary_tool.py write`; do not edit by hand. -->",
        *([intro.strip()] if intro.strip() else []),
        "## Index",
        _index(features, links, index_columns),
        *entries,
    ]
    return "\n\n".join(parts) + "\n"


def _by_feature(page: str) -> tuple[dict[str, list[str]], list[str]]:
    """Return each feature's own lines of a page (index row and entry), and all other lines.

    Empty lines are left out: they move with the order of the features, not with their text.
    """
    own: dict[str, list[str]] = {}
    other: list[str] = []
    key = ""
    for line in filter(None, page.splitlines()):
        row = re.match(r"\| \[`([^`]+)`\]\(#", line)
        if line.startswith("### "):
            key = line[4:]
        elif line.startswith(("# ", "## ")):
            key = ""
        target = row[1] if row else key
        (own.setdefault(target, []) if target else other).append(line)
    return own, other


def differences(page: str, expected: str) -> list[str]:
    """Return how ``page`` differs from ``expected``, naming each feature; empty when equal."""
    if page == expected:
        return []
    (old, old_rest), (new, new_rest) = _by_feature(page), _by_feature(expected)
    found = [f"{key}: in the code, not on the page" for key in new if key not in old]
    found += [f"{key}: on the page, not in the code" for key in old if key not in new]
    found += [f"{k}: the page differs from the code" for k in new if k in old and old[k] != new[k]]
    if old_rest != new_rest:
        found.append("the title, introduction, index columns or family headings differ")
    return found or ["the order of the features or the spacing differs"]


def _table_problems(table: Mapping) -> list[str]:
    """Return every fault of the brick's table."""
    problems = [f"unknown key {k!r}" for k in table if k not in Config.__dataclass_fields__]
    for name in ("module", "page", "title"):
        fault = _text_problem(table[name]) if name in table else "is missing"
        problems += [f"{name} {fault}"] if fault else []
    intro, columns = table.get("intro", ""), table.get("index_columns", [])
    if not isinstance(intro, str) or re.search(r"^ {0,3}#", intro, re.MULTILINE):
        problems.append("intro must be text without headings")
    if not isinstance(columns, list) or not all(isinstance(c, str) for c in columns):
        problems.append("index_columns must be a list of texts")
    return problems


def load_config(root: Path) -> Config:
    """Return the brick's declaration, refusing a missing table and a wrong or unknown key."""
    path = root / "pyproject.toml"
    try:
        table = tomllib.loads(path.read_text(encoding="utf-8"))
        for part in TABLE.split("."):
            table = table[part]
    except KeyError as error:
        raise GlossaryError([f"{path} has no [{TABLE}] table"]) from error
    except (OSError, ValueError) as error:
        raise GlossaryError([f"{path} cannot be read: {error}"]) from error
    problems = _table_problems(table)
    if problems:
        raise GlossaryError([f"{path}, [{TABLE}]: {problem}" for problem in problems])
    table = {**table, "index_columns": tuple(table.get("index_columns", []))}
    return Config(**table)


def read_features(root: Path, config: Config) -> list[Mapping]:
    """Return what ``features()`` of the brick's module gives, with the brick's ``src`` first."""
    path = root / config.module
    if not path.is_file():
        raise GlossaryError([f"{path} does not exist: [{TABLE}] module names it"])
    spec = importlib.util.spec_from_file_location("_glossary_features", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(root / "src"))
    try:
        spec.loader.exec_module(module)
        if not callable(getattr(module, "features", None)):
            raise GlossaryError([f"{path} has no function features()"])
        return module.features()
    except GlossaryError:
        raise
    except _CODE_FAULTS as error:
        last = traceback.extract_tb(error.__traceback__)[-1]
        where = f"{last.filename}, line {last.lineno}"
        fault = f"{type(error).__name__}: {error} ({where})"
        raise GlossaryError([f"{path} cannot list the features: {fault}"]) from error
    finally:
        sys.path.remove(str(root / "src"))


def render_brick(root: Path) -> tuple[Path, str]:
    """Return the path of the brick's page and the text its code gives."""
    config = load_config(root)
    text = render(
        read_features(root, config),
        title=config.title,
        intro=config.intro,
        index_columns=config.index_columns,
    )
    return root / config.page, text


def check(root: Path) -> list[str]:
    """Return how the brick's page differs from its code; empty when it matches."""
    path, expected = render_brick(root)
    if not path.is_file():
        return [f"{path} does not exist"]
    return differences(path.read_text(encoding="utf-8"), expected)  # reads CRLF as LF


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line; return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("write", "check"))
    parser.add_argument("--root", type=Path, default=Path(), help="the brick (default: here)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "write":
            path, text = render_brick(root)
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {path}")
            return 0
        problems = check(root)
    except (GlossaryError, OSError, UnicodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    if problems:
        print("Run `python tools/glossary_tool.py write` and commit the page.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

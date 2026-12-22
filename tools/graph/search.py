"""Search the function index by words, before writing a helper.

Adapted from MorphoCoverage's ``tools/search.py`` (``lexical`` and its word rules), which searches the index
of that one brick; here the rows come from every brick given. Ranks rows by the query's words found in their
names (split at ``_`` and capitals), the first line of their docstring, their module's docstring and their
role, weighted by how rare a word is (BM25-like). Words match by a shared stem (``standardise`` and
``standardization``), and :data:`SYNONYMS` joins the abbreviations and the words of the field ("BH" finds
``benjamini_hochberg``). Left out: its optional ranking by a local embedding model, a dependency.
"""

from __future__ import annotations

import functools
import math
import re
from collections import Counter

SYNONYMS: tuple[tuple[str, ...], ...] = (
    ("bh", "benjamini hochberg", "fdr", "false discovery rate", "q value", "multiple testing"),
    ("mad", "median absolute deviation", "robust", "robust scale", "robustly"),
    ("sd", "standard deviation", "std", "stdev"),
    ("se", "sem", "standard error"),
    ("ci", "confidence interval", "interval"),
    ("clopper pearson", "exact binomial", "binomial bound", "binomial interval"),
    ("effect size", "cohen d", "cohen s d", "standardized difference", "hedges g"),
    ("effective sample size", "effective number"),
    ("cv", "coefficient of variation"),
    ("iqr", "interquartile range"),
    ("pca", "principal component", "principal components"),
    ("mmd", "maximum mean discrepancy"),
    ("knn", "nearest neighbour", "nearest neighbor", "neighbours", "neighbors"),
    ("fov", "field of view", "field", "acquisition position"),
    ("object", "cell", "observation"),
    ("repeat", "replicate", "biological repeat"),
    ("p value", "pvalue", "significance"),
    ("percent", "percentage"),
    ("log scale", "logarithm", "log transform"),
    ("bootstrap", "resample", "resampling"),
    ("plural", "pluralize"),
    ("hash", "checksum", "digest", "fingerprint", "sha256", "sha 256"),
    ("requirement", "requirements", "dependency", "dependencies"),
    ("library", "libraries", "package", "packages", "distribution"),
    ("memory", "ram"),
    ("js", "javascript"),
    ("moved", "renamed", "deprecated"),
    ("folder", "directory"),
    ("missing", "none", "nan", "absent", "empty"),
    ("label", "name", "title"),
    ("read", "load"),
    ("write", "save", "export"),
    ("check", "validate", "verify"),
    ("refuse", "reject", "refusal"),
    ("edge", "boundary", "border"),
    ("intensity", "brightness"),
    ("projection", "project"),
    ("shuffle", "permutation", "permute", "shuffled", "shuffling"),
    ("table", "dataframe", "data frame"),
    ("setting", "settings", "option", "options"),
    ("mean", "average"),
    ("square", "squared"),
)
"""Each group: phrases that mean the same here. Finding one in a query or a row adds the group's token."""
WEIGHTS = {"name": 3.0, "owner": 1.0, "summary": 1.0, "module": 0.6, "module summary": 0.3, "role": 0.3, "more": 0.3}
_K1, _B = 1.2, 0.5


def words(text: str) -> list[str]:
    """Lower-case words, ``camelCase`` and ``snake_case`` split, ``'s`` dropped."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text).replace("'s", "")
    return [w for w in re.split(r"[^a-z0-9]+", text.lower()) if w]


@functools.lru_cache(maxsize=None)
def stem(word: str) -> str:
    """A crude stem: British and American spellings joined, plural and verb endings cut."""
    word = re.sub(r"is(e|ed|es|ing|ation|ations)$", r"iz\1", word)
    for ending in ("izations", "ization", "izing", "ized", "izes", "ize"):
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            return word[: -len(ending)] + "iz"
    for ending in ("ations", "ation", "ings", "ing", "ies", "es", "ed", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            return word[: -len(ending)]
    return word


GROUPS = [(f"~{group[0].replace(' ', '_')}", " " + " ".join(words(phrase)) + " ")
          for group in SYNONYMS for phrase in group]


@functools.lru_cache(maxsize=None)
def terms(text: str) -> tuple[str, ...]:
    """The stems of a text and the synonym groups it mentions."""
    found = words(text)
    line = f" {' '.join(found)} "
    return (*(stem(w) for w in found), *dict.fromkeys(token for token, phrase in GROUPS if phrase in line))


def _fields(row: dict, modules: dict[tuple[str, str], str]) -> dict[str, tuple[str, ...]]:
    if row["kind"] == "module":
        return {"name": terms(row["module"].partition(".")[2]), "summary": terms(row["summary"]),
                "more": terms(row["more"])}
    owner, _, own = row["name"].rpartition(".")
    return {"name": terms(own), "owner": terms(owner), "summary": terms(row["summary"]),
            "module": terms(row["module"].partition(".")[2]),
            "more": terms(row["more"]), "module summary": terms(modules.get((row["brick"], row["module"]), "")), "role": terms(row["role"])}


def _matches(term: str, vocabulary: set[str]) -> list[str]:
    if term.startswith("~") or len(term) < 5:
        return [term] if term in vocabulary else []
    return [w for w in vocabulary if w == term or (
        len(w) >= 5 and w.startswith(term[:5]) and (w.startswith(term) or term.startswith(w)))]


def lexical(query: str, rows: list[dict]) -> list[tuple[float, dict]]:
    """The rows matching ``query`` with their score, best first; the more used one first on a tie."""
    modules = {(r["brick"], r["module"]): r["summary"] for r in rows if r["kind"] == "module"}
    documents = [(_fields(r, modules), r) for r in rows]
    frequency = Counter(t for fields, _ in documents for t in {t for values in fields.values() for t in values})
    lengths = [sum(map(len, fields.values())) for fields, _ in documents]
    average, count = sum(lengths) / max(len(rows), 1), len(rows)
    expanded = [_matches(t, set(frequency)) for t in dict.fromkeys(terms(query))]
    scored = []
    for (fields, row), length in zip(documents, lengths):
        score = 0.0
        for matches in expanded:
            best = 0.0
            for word in matches:
                times = sum(WEIGHTS[f] * values.count(word) for f, values in fields.items())
                if times:
                    rare = math.log(1 + (count - frequency[word] + 0.5) / (frequency[word] + 0.5))
                    best = max(best, rare * times * (_K1 + 1) / (times + _K1 * (1 - _B + _B * length / average)))
            score += best
        if score:
            scored.append((score, row))
    return sorted(scored, key=lambda s: (-s[0], s[1]["access"] != "public", -s[1]["users"], s[1]["id"]))

"""A fast variant gives its canonical function's results (MorphoBricks-Spec ADR 0014 S2, G7).

Shared by every brick (ADR 0014 S9), vendored with the gates. S2 allows a faster equivalent
(vectorised, batched, GPU) of a canonical function only with a test that compares the two on
random data and on the edge cases: constant, missing and tied values. This module makes those
inputs and that comparison the same in every brick::

    from fast_variants import check_fast_variant

    def test_fast_d_equals_cohens_d():
        check_fast_variant(cohens_d, fast_d, make_args=lambda x: (x[:32], x[32:]))

The G7 gate accepts a test that names both functions and calls :func:`check_fast_variant`
without narrowing its ``cases``: the edge cases are then covered by construction.

- **Inputs** (:func:`edge_cases`): ``random`` (normal values), ``constant`` (one value
  everywhere: zero spread), ``missing`` (random with NaNs), ``tied`` (few distinct values, many
  ties), ``all_missing`` (only NaNs). Each is built from one seed, so a failure reproduces.
- **Comparison**: the outputs must be equal, NaN equal to NaN, structure and dtype included
  (scalars, arrays, tuples, lists, mappings, pandas objects); by default exactly. A tolerance
  (``rtol``, ``atol``) is a scientific choice the test states. When the canonical function
  refuses a case (raises), the fast one must raise the same exception class.

``numpy`` is required (``pandas`` only when an output is a pandas object).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

CASES = ("random", "constant", "missing", "tied", "all_missing")
"""The inputs of S2: random data and the edge cases (constant, missing, tied values)."""


def edge_cases(shape: int | Sequence[int] = 64, seed: int = 0, dtype: Any = "float64") -> dict[str, Any]:
    """Return the S2 inputs of ``shape``: random, constant, missing, tied and all-missing arrays."""
    import numpy as np

    rng = np.random.default_rng(seed)
    random = rng.normal(loc=1.0, scale=2.0, size=shape).astype(dtype)
    missing = random.copy()
    missing.flat[:: max(3, missing.size // 8 or 1)] = np.nan
    tied = np.round(rng.normal(size=shape) * 2).astype(dtype) / 2
    return {"random": random, "constant": np.full(shape, 1.5, dtype=dtype), "missing": missing, "tied": tied,
            "all_missing": np.full(shape, np.nan, dtype=dtype)}


def differences(expected: Any, actual: Any, rtol: float = 0.0, atol: float = 0.0, where: str = "output") -> list[str]:
    """Return how two outputs differ (empty when equal within the tolerance, NaN equal to NaN)."""
    import numpy as np

    if type(expected).__module__.startswith("pandas"):
        import pandas as pd

        try:
            if isinstance(expected, pd.DataFrame):
                pd.testing.assert_frame_equal(expected, actual, check_exact=not (rtol or atol), rtol=rtol, atol=atol)
            else:
                pd.testing.assert_series_equal(expected, actual, check_exact=not (rtol or atol), rtol=rtol, atol=atol)
        except AssertionError as error:
            return [f"{where}: {str(error).splitlines()[0]}"]
        return []
    if isinstance(expected, Mapping):
        if not isinstance(actual, Mapping) or set(expected) != set(actual):
            return [f"{where}: keys differ"]
        return [p for key in expected for p in differences(expected[key], actual[key], rtol, atol, f"{where}[{key!r}]")]
    if isinstance(expected, (tuple, list)):
        if type(actual) is not type(expected) or len(actual) != len(expected):
            return [f"{where}: {type(expected).__name__} of {len(expected)} != {type(actual).__name__}"]
        return [p for i, (e, a) in enumerate(zip(expected, actual)) for p in differences(e, a, rtol, atol, f"{where}[{i}]")]
    first, second = np.asarray(expected), np.asarray(actual)
    if first.shape != second.shape:
        return [f"{where}: shape {first.shape} != {second.shape}"]
    if first.dtype != second.dtype:
        return [f"{where}: dtype {first.dtype} != {second.dtype}"]
    if first.dtype.kind in "fc":
        equal = np.isclose(first, second, rtol=rtol, atol=atol, equal_nan=True) if (rtol or atol) else (
            (first == second) | (np.isnan(first) & np.isnan(second)))
    else:
        equal = first == second
    if not np.all(equal):
        count = int(np.size(equal) - np.count_nonzero(equal))
        return [f"{where}: {count} of {np.size(equal)} values differ"]
    return []


def _outcome(function: Callable[..., Any], args: tuple, kwargs: dict) -> tuple[str, Any]:
    """Return ``("value", result)`` or ``("refusal", exception class)``."""
    try:
        return "value", function(*args, **kwargs)
    except Exception as error:  # noqa: BLE001 - a refusal is part of the behaviour compared
        return "refusal", type(error)


def check_fast_variant(
    canonical: Callable[..., Any],
    fast: Callable[..., Any],
    make_args: Callable[[Any], tuple | Mapping] = lambda data: (data,),
    *,
    cases: Iterable[str] = CASES,
    shape: int | Sequence[int] = 64,
    seeds: Iterable[int] = (0, 1, 2),
    rtol: float = 0.0,
    atol: float = 0.0,
    prepare: Callable[[Any], Any] | None = None,
) -> None:
    """Fail (``AssertionError``) unless ``fast`` gives ``canonical``'s results on every S2 input.

    ``make_args`` turns one input array into the functions' arguments (a tuple, or a mapping of
    keyword arguments). ``prepare`` turns the fast function's input into its own type (a torch
    tensor, a GPU array) and back is the fast function's job. Narrowing ``cases`` makes the G7
    gate look for the missing edge cases elsewhere.
    """
    problems = []
    for seed in seeds:
        for case, data in edge_cases(shape, seed).items():
            if case not in set(cases):
                continue
            made = make_args(data)
            args, kwargs = ((), dict(made)) if isinstance(made, Mapping) else (tuple(made), {})
            expected = _outcome(canonical, args, kwargs)
            fast_args = tuple(prepare(a) for a in args) if prepare else args
            actual = _outcome(fast, fast_args, kwargs)
            label = f"{case} (seed {seed})"
            if expected[0] != actual[0] or (expected[0] == "refusal" and expected[1] is not actual[1]):
                problems.append(f"{label}: canonical {expected[0]} {expected[1]!r}, fast {actual[0]} {actual[1]!r}")
            elif expected[0] == "value":
                problems += [f"{label}: {p}" for p in differences(expected[1], actual[1], rtol, atol)]
    if problems:
        name = f"{getattr(fast, '__name__', fast)} ~ {getattr(canonical, '__name__', canonical)}"
        raise AssertionError(f"{name} differ (ADR 0014 S2, G7):\n" + "\n".join(problems))

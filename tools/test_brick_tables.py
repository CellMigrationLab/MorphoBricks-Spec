"""ADR 0007 A15: the shared table writer ``brick_tables.py`` and ``vendor_tables.py``.

The module is tested as a brick holds it, in a package beside the settings module. Run with
``python -I -m pytest tools`` (pandas, NumPy and pyarrow from ``tools/requirements.txt``).
"""

from __future__ import annotations

import hashlib
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import vendor_settings  # noqa: E402
import vendor_tables  # noqa: E402

OLDER_SETTINGS = "c466e26ee98ed91e4ef9d803ae459702ceafe6cb"  # has the writer, in an older version
TYPES = {"id": "string", "label": "int64", "area": "float64", "code": "float32", "edge": "bool"}
ARROW = {"id": "string", "label": "int64", "area": "double", "code": "float", "edge": "bool"}


@pytest.fixture(scope="module")
def tables(tmp_path_factory):
    """The module as vendored: ``a15_brick._brick_tables`` beside ``_brick_settings``."""
    package = tmp_path_factory.mktemp("src") / "a15_brick"
    package.mkdir()
    (package / "__init__.py").touch()
    shutil.copy(TOOLS / "brick_settings.py", package / "_brick_settings.py")
    shutil.copy(TOOLS / "brick_tables.py", package / "_brick_tables.py")
    sys.path.insert(0, str(package.parent))
    yield importlib.import_module("a15_brick._brick_tables")
    sys.path.remove(str(package.parent))
    for name in [name for name in sys.modules if name.split(".")[0] == "a15_brick"]:
        del sys.modules[name]


def full() -> pd.DataFrame:
    """Rows with a value, a missing one and an empty text in every kind of column."""
    return pd.DataFrame(
        {
            "id": ["01", None, ""],
            "label": pd.array([2**53 + 1, None, 3], dtype="Int64"),
            "area": [0.1, float("nan"), 1e-300],
            "code": np.array([0.1, np.nan, 2.0], dtype=np.float32),
            "edge": [True, None, False],
        },
        index=[7, 8, 9],
    )


def schema(path: Path) -> dict[str, str]:
    return {field.name: str(field.type) for field in pq.read_schema(path)}


def test_both_formats_hold_the_same_table(tables, tmp_path):
    table = full()
    table.attrs = {"private": {1: "note"}}
    before = table.copy()
    found = {}
    for kind in tables.FORMATS:
        path = tmp_path / "new" / f"cells.v2.{kind}"
        record = tables.write_table(table, path, TYPES)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert record == tables.TableFile(path.name, kind, digest, 3)
        found[kind] = path
    pd.testing.assert_frame_equal(table, before)
    csv = found["csv"].read_bytes()
    assert csv == (
        b"id,label,area,code,edge\n01,9007199254740993,0.1,0.1,True\n,,,,\n,3,1e-300,2.0,False\n"
    )
    assert schema(found["parquet"]) == ARROW
    assert b"private" not in found["parquet"].read_bytes()
    parquet = pq.read_table(found["parquet"]).to_pydict()
    assert parquet["id"] == ["01", None, None]
    assert parquet["label"] == [2**53 + 1, None, 3]
    assert parquet["area"] == [0.1, None, 1e-300]
    assert parquet["code"] == [float(np.float32(0.1)), None, 2.0]
    assert parquet["edge"] == [True, None, False]
    assert sorted(p.name for p in (tmp_path / "new").iterdir()) == [
        "cells.v2.csv",
        "cells.v2.parquet",
    ]


@pytest.mark.parametrize("empty", ["no rows", "None", "NaN", "NA", "text"])
def test_types_do_not_depend_on_the_data(tables, tmp_path, empty):
    if empty == "no rows":
        table = pd.DataFrame(columns=list(TYPES))
    elif empty == "text":
        table = pd.DataFrame({name: pd.array([None], dtype="string") for name in TYPES})
    else:
        value = {"None": None, "NaN": float("nan"), "NA": pd.NA}[empty]
        table = pd.DataFrame({name: [value] for name in TYPES})
    tables.write_table(table, tmp_path / "t.parquet", TYPES)
    assert schema(tmp_path / "t.parquet") == ARROW
    tables.write_table(table, tmp_path / "t.csv", TYPES)
    rows = b"" if empty == "no rows" else b",,,,\n"
    assert (tmp_path / "t.csv").read_bytes() == b"id,label,area,code,edge\n" + rows


def test_an_undeclared_column_keeps_its_type_and_objects_are_text(tables, tmp_path):
    table = pd.DataFrame({"n": np.array([1], dtype="int32"), "note": [None], "x": [1.5]})
    tables.write_table(table, tmp_path / "t.parquet")
    assert schema(tmp_path / "t.parquet") == {"n": "int32", "note": "string", "x": "double"}


def test_a_declared_type_changes_only_integers_in_the_csv(tables, tmp_path):
    table = pd.DataFrame({"n": [2.0, None], "area": [3, 4], "raw": [2.0, None]})
    tables.write_table(table, tmp_path / "t.csv", {"n": "int64", "area": "float64"})
    assert (tmp_path / "t.csv").read_bytes() == b"n,area,raw\n2,3,2.0\n,4,\n"


def test_a_csv_has_the_same_line_ends_on_every_system(tables, tmp_path, monkeypatch):
    monkeypatch.setattr("os.linesep", "\r\n")
    tables.write_table(pd.DataFrame({"a": ["x"]}), tmp_path / "t.csv")
    assert (tmp_path / "t.csv").read_bytes() == b"a\nx\n"


def test_empty_and_missing_text_can_be_kept_apart(tables, tmp_path):
    table = pd.DataFrame({"a": ["", None]})
    tables.write_table(table, tmp_path / "t.parquet", empty_text_as_null=False)
    assert pq.read_table(tmp_path / "t.parquet").to_pydict() == {"a": ["", None]}
    with pytest.raises(tables.TableError, match="'a' holds empty and missing"):
        tables.write_table(table, tmp_path / "t.csv", empty_text_as_null=False)
    assert not (tmp_path / "t.csv").exists()


def test_a_category_is_written_as_its_values(tables, tmp_path):
    table = pd.DataFrame({"a": pd.Categorical(["", None, "x"]), "n": pd.Categorical([2, None, 1])})
    tables.write_table(table, tmp_path / "t.parquet", {"n": "int64"})
    tables.write_table(table, tmp_path / "t.csv", {"n": "int64"})
    assert schema(tmp_path / "t.parquet") == {"a": "string", "n": "int64"}
    rows = pq.read_table(tmp_path / "t.parquet").to_pydict()
    assert rows == {"a": [None, None, "x"], "n": [2, None, 1]}
    assert (tmp_path / "t.csv").read_bytes() == b"a,n\n,2\n,\nx,1\n"


def test_a_nan_beside_missing_values_is_missing_too(tables, tmp_path):
    values = pd.arrays.FloatingArray(np.array([np.nan, 0.1, 0.0]), np.array([False, False, True]))
    table = pd.DataFrame({"a": values, "b": values * 0})
    for types in (None, {"a": "float64", "b": "int64"}):
        tables.write_table(table, tmp_path / "t.parquet", types)
        assert pq.read_table(tmp_path / "t.parquet").to_pydict() == {
            "a": [None, 0.1, None],
            "b": [None, 0, None],
        }
        tables.write_table(table, tmp_path / "t.csv", types)
        zero = b"0" if types else b"0.0"
        assert (tmp_path / "t.csv").read_bytes() == b"a,b\n,\n0.1," + zero + b"\n,\n"


def test_an_integer_beside_a_float_stays_exact(tables):
    column = pd.Series([2**53 + 1, 1.0, None], dtype=object)
    assert tables.as_exact_int64("x", column)[0] == 2**53 + 1


F32 = np.array([0.1], dtype=np.float32)
REFUSED = {
    "rounded": ([2.0**53, None], "int64", r"above 2\*\*53"),
    "rounded float32": (np.array([2.0**24], dtype=np.float32), "int64", r"above 2\*\*24"),
    "rounded object": (pd.Series([2.0**53, 1], dtype=object), "int64", r"above 2\*\*53"),
    "not whole": ([1.5], "int64", "not a whole number"),
    "infinite": ([float("inf")], "int64", "not a whole number"),
    "too large": (np.array([2**63], dtype=np.uint64), "int64", "64 bits"),
    "too large object": (pd.Series([2**64], dtype=object), "int64", "64 bits"),
    "too large nullable": (pd.array([2**63], dtype="UInt64"), "int64", "64 bits"),
    "too large NumPy object": (pd.Series([np.uint64(2**63)], dtype=object), "int64", "64 bits"),
    "rounded category": (
        pd.Categorical(np.array([2**24 + 1], dtype="float32")),
        "int64",
        r"above 2\*\*24",
    ),
    "undeclared category": (pd.Categorical([1]), None, "not text"),
    "period": (pd.period_range("2026", periods=1, freq="M"), None, "is period"),
    "date": (pd.to_datetime(["2026-12-23"]), None, "is datetime64"),
    "complex": ([1j], None, "is complex128"),
    "half float": (np.array([1], dtype="float16"), None, "is float16"),
    "sparse": (pd.arrays.SparseArray([1.0]), None, "is Sparse"),
    "surrogate": (pd.Series(["\ud800"], dtype=object), None, "not Unicode"),
    "Arrow text of other bytes": (
        pd.arrays.ArrowStringArray(
            pa.LargeStringArray.from_buffers(
                1, pa.py_buffer(np.array([0, 2])), pa.py_buffer(b"\xff\xfe")
            )
        ),
        None,
        "not Unicode",
    ),
    "text as integer": (["1"], "int64", "not whole numbers"),
    "bool as integer": ([True], "int64", "not whole numbers"),
    "text as float": (["1.5"], "float64", "not numbers"),
    "bool as float": ([True], "float64", "not numbers"),
    "wider": (F32, "float64", "float32.*not float64"),
    "wider object": (pd.Series([F32[0]], dtype=object), "float64", "float32.*not float64"),
    "narrower": ([0.1], "float32", "float64.*not float32"),
    "integer as float": ([2**53 + 1], "float64", "may round"),
    "number as text": ([1], "string", "not text"),
    "number as bool": ([1], "bool", "not true or false"),
    "undeclared objects": (pd.Series(["a", True], dtype=object), None, "'bool'.*not text"),
}


@pytest.mark.parametrize("case", REFUSED)
def test_what_is_not_exact_is_refused_in_both_formats(tables, tmp_path, case):
    values, kind, message = REFUSED[case]
    table = pd.DataFrame({"x": values})
    for path in (tmp_path / "t.parquet", tmp_path / "t.csv"):
        path.write_text("old")
        with pytest.raises(tables.TableError, match=message) as error:
            tables.write_table(table, path, {"x": kind} if kind else None)
        assert "'x'" in str(error.value)
        assert path.read_text() == "old"
    assert len(list(tmp_path.iterdir())) == 2


@pytest.mark.parametrize(
    ("bad", "kind", "message"),
    [
        (True, "string", r"\['bool'\] values, not text"),
        ([1], "string", r"\['list'\] values, not text"),
        ("\ud800", "string", "not Unicode"),
        ("1", "bool", r"\['str'\] values, not true or false"),
        ("1", "int64", r"\['str'\] values, not whole numbers"),
        (1.5, "int64", "holds .*1.5.*, not a whole number"),
        (2**64, "int64", "64 bits"),
        ("1", "float64", r"\['str'\] values, not numbers"),
        (2**53 + 1, "float64", "may round"),
    ],
)
def test_one_bad_value_after_many_good_ones_is_refused(tables, tmp_path, bad, kind, message):
    good = {"string": ["a", "\u00b5", "", None], "bool": [True, False, None]}
    cells = good.get(kind, [1, 2, None]) * 1000 + [bad]
    table = pd.DataFrame({"fine": 1, "x": pd.Series(cells, dtype=object)})
    for suffix in tables.FORMATS:
        with pytest.raises(tables.TableError, match=f"column 'x' .*{message}"):
            tables.write_table(table, tmp_path / f"t.{suffix}", {"x": kind})
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("storage", ["python", "pyarrow"])
def test_text_of_either_storage_is_the_same_file(tables, tmp_path, storage):
    texts = ["\u00b5", "", None, "01"]
    for kind in tables.FORMATS:
        given = pd.DataFrame({"x": pd.array(texts, dtype=pd.StringDtype(storage))})
        tables.write_table(given, tmp_path / f"a.{kind}")
        tables.write_table(pd.DataFrame({"x": texts}, dtype=object), tmp_path / f"b.{kind}")
    assert (tmp_path / "a.csv").read_bytes() == (tmp_path / "b.csv").read_bytes()
    assert pq.read_table(tmp_path / "a.parquet").equals(pq.read_table(tmp_path / "b.parquet"))


def test_a_wrong_call_is_refused(tables, tmp_path):
    table = pd.DataFrame({"a": [1]})
    twice = pd.DataFrame([[1, 2]], columns=["a", "a"])
    for frame, name, types, message in (
        (table, "t.xlsx", None, "ends in one of .parquet, .csv"),
        (table, "t.csv", {"b": "int64"}, r"does not have: \['b'\]"),
        (table, "t.csv", {"a": "int32"}, "unknown column types"),
        (pd.DataFrame(), "t.csv", None, "needs columns"),
        (twice, "t.csv", None, "name of its own"),
    ):
        with pytest.raises(tables.TableError, match=message):
            tables.write_table(frame, tmp_path / name, types)
    assert not list(tmp_path.iterdir())


def test_parquet_without_pyarrow_is_refused_never_a_csv(tables, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "pyarrow", None)
    table = pd.DataFrame({"a": [1]})
    with pytest.raises(tables.TablePackageError, match='pyarrow>=18.*format = "csv"'):
        tables.write_table(table, tmp_path / "t.parquet")
    assert not list(tmp_path.iterdir())
    assert tables.write_table(table, tmp_path / "t.csv").rows == 1


def test_a_failed_write_leaves_the_old_file(tables, tmp_path, monkeypatch):
    path = tmp_path / "t.csv"
    path.write_text("old")

    def fail(self, target, **_):
        Path(target).write_text("part")
        raise OSError("disk full")

    monkeypatch.setattr(pd.DataFrame, "to_csv", fail)
    with pytest.raises(OSError, match="disk full"):
        tables.write_table(pd.DataFrame({"a": [1]}), path)
    assert path.read_text() == "old" and list(tmp_path.iterdir()) == [path]


def test_importing_it_loads_no_table_library(tables):
    folder = Path(tables.__file__).parents[1]
    code = (
        f"import sys; sys.path.insert(0, {str(folder)!r}); import a15_brick._brick_tables; "
        "print([n for n in ('numpy', 'pandas', 'pyarrow') if n in sys.modules])"
    )
    ran = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert ran.stdout.strip() == "[]", ran.stderr


def test_vendor_check_and_the_brick_template(tmp_path):
    spec = TOOLS.parent
    package = tmp_path / "src" / "brick"
    package.mkdir(parents=True)
    needs = "run first: python tools/vendor_settings.py --into .* --package brick --commit"
    with pytest.raises(vendor_tables.VendorError, match=needs):
        vendor_tables.vendor(spec, tmp_path, "brick", "HEAD")
    vendor_settings.vendor(spec, tmp_path, "brick", OLDER_SETTINGS)
    assert b"def write_via_temp(" in (package / "_brick_settings.py").read_bytes()
    with pytest.raises(vendor_tables.VendorError, match=needs):
        vendor_tables.vendor(spec, tmp_path, "brick", "HEAD")
    assert not (package / "_brick_tables.py").exists()
    vendor_settings.vendor(spec, tmp_path, "brick", "HEAD")
    module, _ = vendor_tables.vendor(spec, tmp_path, "brick", "HEAD")
    assert vendor_tables.check(spec, tmp_path, "brick") == []
    text = (TOOLS / "brick_templates" / "test_brick_tables_pin.py").read_text("utf-8")
    test = tmp_path / "tests" / "test_brick_tables_pin.py"
    space = {"__file__": str(test), "__name__": "pin_test"}
    exec(compile(text.replace('"CHANGE_ME"', '"brick"'), str(test), "exec"), space)
    pinned = space["test_the_vendored_table_module_is_the_pinned_copy"]
    pinned()
    module.write_bytes(module.read_bytes() + b"# edited\n")
    assert "differs from the blob" in " ".join(vendor_tables.check(spec, tmp_path, "brick"))
    with pytest.raises(AssertionError):
        pinned()

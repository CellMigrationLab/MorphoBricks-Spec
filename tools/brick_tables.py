"""MorphoBricks table files (ADR 0007 A15): one way to write a table, as Parquet or as CSV.

The **reference copy**: each brick vendors it byte for byte as ``src/<package>/_brick_tables.py``,
beside ``_brick_settings.py`` (whose atomic writer it uses), and pins its git blob ID. It never
imports a brick. pandas, NumPy and pyarrow are imported only when a table is written.

Both formats hold the same columns, rows, order and values, without the index:

- **Types** come from the caller's declaration, never from what a run happened to find. A column
  not declared is text when pandas holds it as text or objects, keeps its own type when that is a
  number or a truth value, and is refused otherwise (a date, a period). Declare every column that
  can be empty, or whose type can change from one run to the next. A category counts as its values.
- **Integers** are exact or refused, with the column named: a float may already be rounded.
- **CSV** is UTF-8 with pandas' shortest round-trip floats and, on every system, line feeds as line
  ends; a missing value, NaN and an empty text are an empty cell. A declaration changes one thing
  in it: an integer is written whole (``2``, not ``2.0``). **Parquet** has null there, and one text
  type, ``string``.

Nothing falls back: Parquet without pyarrow is refused.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

from ._brick_settings import write_via_temp

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd

FORMATS = ("parquet", "csv")
"""The formats, which are also the file extensions; the first is the default of A15."""
TYPES = ("string", "int64", "float64", "float32", "bool")
"""What a column can be declared as; every one of them can hold missing values."""


class TableError(ValueError):
    """A table that cannot be written as declared; the column is named and nothing is written."""


class TablePackageError(ImportError):
    """Parquet was asked for and pyarrow cannot be imported."""


@dataclass(frozen=True)
class TableFile:
    """What a run's record says of one table file: its name, format, SHA-256 and rows."""

    name: str
    format: str
    sha256: str
    rows: int


def require_pyarrow() -> ModuleType:
    """Return the ``pyarrow`` module, or refuse with what to do. Call it before a long run."""
    try:
        import pyarrow
    except ImportError as error:
        raise TablePackageError(
            f"Parquet tables need pyarrow ({error}): install it (pip install 'pyarrow>=18') "
            'or ask for format = "csv"'
        ) from error
    return pyarrow


def write_table(
    table: pd.DataFrame,
    path: str | os.PathLike,
    types: Mapping[str, str] | None = None,
    *,
    empty_text_as_null: bool = True,
) -> TableFile:
    """Write ``table`` to ``path`` atomically, in the format its extension names.

    Parameters
    ----------
    table
        The table; it is not changed, and its index is not written.
    path
        The file, ending in ``.parquet`` or ``.csv``. Its folder is made when missing.
    types
        Column -> one of :data:`TYPES`. A name the table does not have is refused.
    empty_text_as_null
        False keeps an empty text apart from a missing one in Parquet. A CSV cannot: there a text
        column that holds both is refused (encode its missing cells first).

    Returns
    -------
    TableFile
        The file's record; the SHA-256 is that of the bytes written.

    Raises
    ------
    TableError
        Another extension, or a table that cannot be written exactly as declared.
    TablePackageError
        Parquet without pyarrow.
    """
    path = Path(path)
    table_format = path.suffix[1:]
    if table_format not in FORMATS:
        raise TableError(f"{path.name}: a table file ends in one of .{', .'.join(FORMATS)}")
    if table_format == "parquet":
        require_pyarrow()
    plain = _plain_table(table)
    declared, text = _declared(plain, dict(types or {}))
    digest = ""

    def write(temporary: Path) -> None:
        nonlocal digest
        if table_format == "parquet":
            _write_parquet(declared, text, temporary, empty_text_as_null)
        else:
            shown = _csv_cells(plain, declared, text, empty_text_as_null)
            shown.to_csv(temporary, index=False, lineterminator="\n", encoding="utf-8")
        with temporary.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()

    path.parent.mkdir(parents=True, exist_ok=True)
    write_via_temp(path, write)
    return TableFile(path.name, table_format, digest, len(table))


def _plain_table(table: pd.DataFrame) -> pd.DataFrame:
    """Return the table with every column as :func:`_plain`, after checking the column names."""
    names = list(table.columns)
    if not names or len(set(names)) != len(names) or not all(isinstance(n, str) for n in names):
        raise TableError(f"a table needs columns, each with a name of its own; got {names}")
    found = table.copy(deep=False)
    found.attrs = {}  # notes that pandas would copy into the Parquet file
    for name in names:
        _check_unicode(name, [name])
        given = table[name]
        column = _plain(given)
        if column is not given:
            found[name] = column
    return found


def _plain(column: pd.Series) -> pd.Series:
    """Return a category as objects, each of its own type, and any float column as NumPy floats.

    A nullable float column can hold a NaN beside its missing values, which pandas does not count
    as missing; in a NumPy one they are the same.
    """
    import numpy as np
    import pandas as pd

    dtype = column.dtype
    if isinstance(dtype, pd.CategoricalDtype):
        values = pd.Series(list(column.cat.categories.array), dtype=object).to_numpy()
        cells = pd.api.extensions.take(values, column.cat.codes.to_numpy(), allow_fill=True)
        return pd.Series(cells, index=column.index, dtype=object)
    if pd.api.types.is_float_dtype(dtype) and not isinstance(dtype, (np.dtype, pd.SparseDtype)):
        floats = column.to_numpy(dtype=dtype.numpy_dtype, na_value=np.nan)
        return pd.Series(floats, index=column.index)
    return column


def _declared(table: pd.DataFrame, types: dict[str, str]) -> tuple[pd.DataFrame, list[str]]:
    """Return the table with its declared types, every value checked, and its text columns."""
    from pandas.api.types import is_bool, is_string_dtype

    names = list(table.columns)
    if unknown := [name for name in types if name not in names]:
        raise TableError(f"types are declared for columns the table does not have: {unknown}")
    if unknown := {name: kind for name, kind in types.items() if kind not in TYPES}:
        raise TableError(f"unknown column types {unknown}; use one of {list(TYPES)}")
    found = table.copy(deep=False)
    text = []
    for name in names:
        column = table[name]
        plain = column.dtype == object or is_string_dtype(column.dtype)
        kind = types.get(name, "string" if plain else None)
        if kind == "string":
            _check_text(name, column)
            text.append(name)
        elif kind == "int64":
            found[name] = as_exact_int64(name, column)
        elif kind == "bool":
            _only(name, column, is_bool, "true or false")
            found[name] = column.astype(object).astype("boolean")
        elif kind is not None:
            floats = _as_float(name, column, kind)
            if floats is not column:
                found[name] = floats
        elif not _is_number_or_bool(column.dtype):
            raise TableError(f"column {name!r} is {column.dtype}: give it as one of {list(TYPES)}")
    return found, text


def _csv_cells(
    table: pd.DataFrame, declared: pd.DataFrame, text: list[str], empty_text_as_null: bool
) -> pd.DataFrame:
    """Return the table as its CSV shows it: as given, with the declared integers whole."""
    if not empty_text_as_null:
        for name in text:
            if table[name].isna().any() and (table[name] == "").any():
                raise TableError(
                    f"column {name!r} holds empty and missing text: a CSV cannot tell them apart"
                )
    shown = table.copy(deep=False)
    for name in declared.columns:
        if str(declared[name].dtype) == "Int64":
            shown[name] = declared[name]
    return shown


def _write_parquet(
    declared: pd.DataFrame, text: list[str], path: Path, empty_text_as_null: bool
) -> None:
    """Write the declared table as Parquet, each text column as Arrow's ``string``."""
    import pyarrow
    import pyarrow.parquet

    for name in text if empty_text_as_null else ():
        declared[name] = declared[name].where(declared[name] != "", None)
    arrow = pyarrow.Table.from_pandas(declared, preserve_index=False)
    for name in text:  # pandas' own text is large_string, a column without a text has no type
        index = arrow.schema.get_field_index(name)
        arrow = arrow.set_column(index, name, arrow.column(index).cast(pyarrow.string()))
    pyarrow.parquet.write_table(arrow, path)


def _is_number_or_bool(dtype: object) -> bool:
    """Return whether both formats can hold a column of this type as it is."""
    from pandas import SparseDtype
    from pandas.api.types import is_bool_dtype, is_float_dtype, is_integer_dtype

    if isinstance(dtype, SparseDtype):
        return False
    if is_float_dtype(dtype):
        return dtype in ("float32", "float64")
    return is_bool_dtype(dtype) or is_integer_dtype(dtype)


def _check_text(name: str, column: pd.Series) -> None:
    """Refuse a column with a value that is not text, or that no file can hold."""
    import pandas as pd

    if isinstance(column.dtype, pd.StringDtype) and column.dtype.storage == "pyarrow":
        try:  # a file, or another program, can have given bytes that are not UTF-8
            column.array.__arrow_array__().validate(full=True)
        except ValueError as error:  # pyarrow.ArrowInvalid
            raise TableError(f"column {name!r} holds text that is not Unicode: {error}") from error
        return
    try:
        _check_unicode(name, column.tolist())
    except TypeError:  # a missing value, or one that is not text
        _check_unicode(name, _only(name, column, lambda value: isinstance(value, str), "text"))


def _check_unicode(name: str, texts: list[str]) -> None:
    """Refuse text that no file can hold as UTF-8: half of a surrogate pair."""
    try:
        "".join(texts).encode("utf-8")  # all at once: a table can hold millions
    except UnicodeEncodeError:
        for value in texts:
            try:
                value.encode("utf-8")
            except UnicodeEncodeError as error:
                message = f"column {name!r} holds text that is not Unicode: {error}"
                raise TableError(message) from error


def _only(name: str, column: pd.Series, allowed: Callable[[object], bool], what: str) -> list:
    """Return a column's values without the missing ones; refuse a type that is not ``allowed``."""
    present = column[column.notna()]
    present = present.tolist() if column.dtype == object else list(present)
    one_of_each = dict(zip(map(type, present), present, strict=True))
    if other := {kind.__name__ for kind, one in one_of_each.items() if not allowed(one)}:
        raise TableError(
            f"column {name!r} holds {sorted(other)} values, not {what}: declare its type"
        )
    return present


def as_exact_int64(name: str, column: pd.Series) -> pd.Series:
    """Return ``column`` (``name`` in messages) as pandas' nullable ``Int64``, exact or refused.

    A float holds every integer only up to a bound (``2**53`` for float64, ``2**24`` for float32):
    a float at or above it may already be another integer, and is refused like one that is not
    whole, also when it is one element of an object column.
    """
    import numpy as np
    import pandas as pd
    from pandas.api.types import is_float, is_float_dtype, is_integer, is_integer_dtype

    column = _plain(column)
    if is_float_dtype(column.dtype):
        values = column.to_numpy(dtype=np.float64, na_value=np.nan)
        _check_whole(name, values, _exact_bound(column.dtype))
        return column.astype("Int64")
    present = column[column.notna()]
    if is_integer_dtype(column.dtype):
        ends = [int(present.min()), int(present.max())] if len(present) else []
    else:
        _only(name, column, lambda value: is_integer(value) or is_float(value), "whole numbers")
        for value in filter(is_float, present):
            _check_whole(name, np.array([value], dtype=np.float64), _exact_bound(type(value)))
        ends = [int(value) for value in present]
    if any(not -(2**63) <= value < 2**63 for value in ends):  # a cast may wrap it to another one
        raise TableError(f"column {name!r} does not fit whole numbers of 64 bits")
    if is_integer_dtype(column.dtype):
        return column.astype("Int64")
    cells = [
        int(value) if there else None for value, there in zip(column, column.notna(), strict=True)
    ]
    return pd.Series(cells, index=column.index, dtype="Int64")


def _exact_bound(dtype: object) -> int:
    """Return the bound up to which a float type holds every integer."""
    import numpy as np

    return 2 ** (np.finfo(dtype).nmant + 1)


def _check_whole(name: str, values: np.ndarray, bound: int) -> None:
    """Refuse floats that are not whole, or so large that they may have been rounded."""
    import numpy as np

    present = values[~np.isnan(values)]
    whole = np.isfinite(present) & (present == np.round(present))
    if not whole.all():
        raise TableError(f"column {name!r} holds {present[~whole][0]!r}, not a whole number")
    unsafe = np.abs(present) > bound - 1
    if unsafe.any():
        raise TableError(
            f"column {name!r} holds {int(present[unsafe][0])} as a float, above "
            f"2**{bound.bit_length() - 1} - 1 where a float may already have rounded it to "
            "another integer; give the column as integers"
        )


def _as_float(name: str, column: pd.Series, kind: str) -> pd.Series:
    """Return a column of another type as the float type ``kind``, every value unchanged.

    A float of the other width is refused: float32 ``0.1``, which a CSV shows as ``0.1``, is
    0.10000000149 as float64, so the two formats would hold different values.
    """
    import numpy as np
    from pandas.api.types import is_float, is_float_dtype, is_integer

    if str(column.dtype) == kind:
        return column
    _only(name, column, lambda value: is_integer(value) or is_float(value), "numbers")
    present = column[column.notna()]
    if is_float_dtype(column.dtype):
        widths = {str(column.dtype)} if len(present) else set()
    else:
        widths = {np.dtype(type(value)).name for value in present if is_float(value)}
    if widths - {kind}:
        raise TableError(f"column {name!r} holds {sorted(widths)} values, not {kind}")
    bound = _exact_bound(np.dtype(kind))
    if any(is_integer(value) and abs(int(value)) > bound for value in present):
        raise TableError(f"column {name!r} holds a whole number that {kind} may round")
    values = column.astype(object).to_numpy(dtype=kind, na_value=np.nan)
    return column.__class__(values, index=column.index)


__all__ = [
    "FORMATS",
    "TYPES",
    "TableError",
    "TableFile",
    "TablePackageError",
    "as_exact_int64",
    "require_pyarrow",
    "write_table",
]

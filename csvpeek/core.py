"""Core inspection logic: type inference, summaries, and stats for CSV files."""

from __future__ import annotations

import csv
import statistics
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ColumnSummary:
    name: str
    inferred_type: str  # "int", "float", "bool", "str", "empty"
    non_empty: int = 0
    empty: int = 0
    unique: int = 0
    sample: str = ""


@dataclass
class FileSummary:
    path: str
    rows: int
    columns: list[ColumnSummary] = field(default_factory=list)


_BOOL_VALUES = {"true", "false", "yes", "no", "0", "1"}


def _infer_type(values: list[str]) -> str:
    """Infer the narrowest type that fits every non-empty value in a column."""
    non_empty = [v for v in values if v.strip() != ""]
    if not non_empty:
        return "empty"

    def all_match(predicate) -> bool:
        return all(predicate(v) for v in non_empty)

    def is_int(v: str) -> bool:
        try:
            int(v)
            return True
        except ValueError:
            return False

    def is_float(v: str) -> bool:
        try:
            float(v)
            return True
        except ValueError:
            return False

    if all_match(is_int):
        return "int"
    if all_match(is_float):
        return "float"
    if all_match(lambda v: v.strip().lower() in _BOOL_VALUES):
        return "bool"
    return "str"


def read_table(path: str | Path, delimiter: str = ",") -> tuple[list[str], list[list[str]]]:
    """Read a CSV file into (header, rows). Raises ValueError on an empty file."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh, delimiter=delimiter)
        try:
            header = next(reader)
        except StopIteration:
            raise ValueError(f"{path}: file is empty") from None
        rows = [row for row in reader if row]
    return header, rows


def summarize(path: str | Path, delimiter: str = ",") -> FileSummary:
    """Build a per-column summary: inferred type, fill rate, cardinality."""
    header, rows = read_table(path, delimiter)
    summary = FileSummary(path=str(path), rows=len(rows))

    for idx, name in enumerate(header):
        values = [row[idx] if idx < len(row) else "" for row in rows]
        non_empty = [v for v in values if v.strip() != ""]
        summary.columns.append(
            ColumnSummary(
                name=name,
                inferred_type=_infer_type(values),
                non_empty=len(non_empty),
                empty=len(values) - len(non_empty),
                unique=len(set(non_empty)),
                sample=non_empty[0] if non_empty else "",
            )
        )
    return summary


def numeric_stats(path: str | Path, delimiter: str = ",") -> dict[str, dict[str, float]]:
    """Compute min/max/mean/median/stdev for every numeric column."""
    header, rows = read_table(path, delimiter)
    result: dict[str, dict[str, float]] = {}

    for idx, name in enumerate(header):
        values = [row[idx] if idx < len(row) else "" for row in rows]
        if _infer_type(values) not in ("int", "float"):
            continue
        nums = [float(v) for v in values if v.strip() != ""]
        if not nums:
            continue
        result[name] = {
            "count": len(nums),
            "min": min(nums),
            "max": max(nums),
            "mean": statistics.fmean(nums),
            "median": statistics.median(nums),
            "stdev": statistics.stdev(nums) if len(nums) > 1 else 0.0,
        }
    return result


def head(path: str | Path, n: int = 10, delimiter: str = ",") -> tuple[list[str], list[list[str]]]:
    """Return the header and the first n data rows."""
    header, rows = read_table(path, delimiter)
    return header, rows[:n]

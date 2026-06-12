"""Command-line interface for csvpeek."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .core import head, numeric_stats, summarize


def _render_table(header: list[str], rows: list[list[str]], max_width: int = 24) -> str:
    """Render rows as an aligned plain-text table, truncating long cells."""

    def clip(value: str) -> str:
        return value if len(value) <= max_width else value[: max_width - 1] + "…"

    all_rows = [header] + rows
    clipped = [[clip(cell) for cell in row] for row in all_rows]
    n_cols = max(len(row) for row in clipped)
    widths = [
        max(len(row[i]) if i < len(row) else 0 for row in clipped) for i in range(n_cols)
    ]

    lines = []
    for r, row in enumerate(clipped):
        cells = [
            (row[i] if i < len(row) else "").ljust(widths[i]) for i in range(n_cols)
        ]
        lines.append("  ".join(cells).rstrip())
        if r == 0:
            lines.append("  ".join("-" * w for w in widths))
    return "\n".join(lines)


def cmd_head(args: argparse.Namespace) -> int:
    header, rows = head(args.file, n=args.lines, delimiter=args.delimiter)
    print(_render_table(header, rows))
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    summary = summarize(args.file, delimiter=args.delimiter)
    print(f"{summary.path}: {summary.rows} rows x {len(summary.columns)} columns\n")
    table_header = ["column", "type", "non-empty", "empty", "unique", "sample"]
    table_rows = [
        [c.name, c.inferred_type, str(c.non_empty), str(c.empty), str(c.unique), c.sample]
        for c in summary.columns
    ]
    print(_render_table(table_header, table_rows))
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    stats = numeric_stats(args.file, delimiter=args.delimiter)
    if not stats:
        print("No numeric columns found.", file=sys.stderr)
        return 1
    table_header = ["column", "count", "min", "max", "mean", "median", "stdev"]
    table_rows = [
        [
            name,
            f"{s['count']:.0f}",
            f"{s['min']:g}",
            f"{s['max']:g}",
            f"{s['mean']:.4g}",
            f"{s['median']:g}",
            f"{s['stdev']:.4g}",
        ]
        for name, s in stats.items()
    ]
    print(_render_table(table_header, table_rows))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csvpeek",
        description="Peek inside CSV files: preview rows, inspect columns, compute stats.",
    )
    parser.add_argument("--version", action="version", version=f"csvpeek {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("file", help="path to the CSV file")
        p.add_argument(
            "-d", "--delimiter", default=",", help="field delimiter (default: ',')"
        )

    p_head = sub.add_parser("head", help="show the first rows of the file")
    add_common(p_head)
    p_head.add_argument(
        "-n", "--lines", type=int, default=10, help="number of rows to show (default: 10)"
    )
    p_head.set_defaults(func=cmd_head)

    p_info = sub.add_parser("info", help="per-column summary: types, fill rate, cardinality")
    add_common(p_info)
    p_info.set_defaults(func=cmd_info)

    p_stats = sub.add_parser("stats", help="min/max/mean/median/stdev for numeric columns")
    add_common(p_stats)
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        print(f"csvpeek: {exc.filename}: no such file", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"csvpeek: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

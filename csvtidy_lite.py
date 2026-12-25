#!/usr/bin/env python3
"""csvtidy_lite.py — Offline, zero-dependency CSV header cleaner and key deduplicator.

(c) 2026 FABROQ LLC, free to use, not to resell. Runs locally using only the Python 3 standard library.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Sequence


def _snake_header(name: str) -> str:
    cleaned = re.sub(r"[^\w]+", "_", name.strip(), flags=re.UNICODE)
    cleaned = re.sub(r"_+", "_", cleaned).strip("_").lower()
    return cleaned or "col"


def clean_headers(raw_headers: Sequence[str], mode: str = "trim") -> list[str]:
    """Normalize headers and disambiguate blank or duplicate column names."""
    seen: dict[str, int] = {}
    out: list[str] = []
    for idx, raw in enumerate(raw_headers, start=1):
        base = raw.strip()
        if mode == "snake":
            base = _snake_header(base) if base else f"col_{idx}"
        else:
            base = base if base else f"col_{idx}"
        count = seen.get(base, 0) + 1
        seen[base] = count
        out.append(base if count == 1 else f"{base}_{count}")
    return out


def tidy_csv(
    input_path: Path,
    output_path: Path | None,
    *,
    header_mode: str = "trim",
    collapse_space: bool = False,
    dedupe_on: Sequence[str] = (),
    ignore_case: bool = False,
    keep: str = "first",
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, object]:
    if output_path is not None and not dry_run and output_path.exists() and not force:
        raise FileExistsError(f"{output_path} already exists; use --force to replace it")

    with input_path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))

    if not rows:
        raise ValueError("input CSV is empty")

    raw_headers = rows[0]
    headers = clean_headers(raw_headers, mode=header_mode)
    col_count = len(headers)

    # Resolve dedupe key indices by either original or cleaned header name
    name_to_idx: dict[str, int] = {}
    for i, (orig, norm) in enumerate(zip(raw_headers, headers)):
        name_to_idx.setdefault(norm, i)
        name_to_idx.setdefault(orig.strip(), i)

    key_indices: list[int] = []
    for k in dedupe_on:
        k_clean = k.strip()
        if k_clean not in name_to_idx:
            raise ValueError(f"dedupe column not found: {k_clean!r}")
        key_indices.append(name_to_idx[k_clean])

    cleaned_rows: list[tuple[int, list[str]]] = []
    for line_no, raw in enumerate(rows[1:], start=2):
        padded = list(raw[:col_count]) + [""] * max(0, col_count - len(raw))
        cells = []
        for cell in padded:
            val = cell.strip()
            if collapse_space:
                val = re.sub(r"[ \t]+", " ", val)
            cells.append(val)
        cleaned_rows.append((line_no, cells))

    removed: list[tuple[int, int]] = []
    if key_indices:
        if keep == "last":
            iter_rows = list(reversed(cleaned_rows))
        else:
            iter_rows = cleaned_rows

        seen_keys: dict[tuple[str, ...], int] = {}
        kept_pairs: list[tuple[int, list[str]]] = []
        for line_no, cells in iter_rows:
            raw_key = tuple(cells[i] for i in key_indices)
            if all(v == "" for v in raw_key):
                kept_pairs.append((line_no, cells))
                continue
            norm_key = tuple(v.casefold() for v in raw_key) if ignore_case else raw_key
            if norm_key in seen_keys:
                removed.append((line_no, seen_keys[norm_key]))
            else:
                seen_keys[norm_key] = line_no
                kept_pairs.append((line_no, cells))
        if keep == "last":
            kept_pairs.reverse()
            removed.reverse()
        final_rows = [cells for _, cells in kept_pairs]
    else:
        final_rows = [cells for _, cells in cleaned_rows]

    if output_path is not None and not dry_run:
        with output_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(headers)
            writer.writerows(final_rows)

    return {
        "headers": headers,
        "rows_in": len(cleaned_rows),
        "rows_out": len(final_rows),
        "duplicates_removed": len(removed),
        "removed_lines": removed,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="csvtidy_lite.py",
        description="Clean CSV headers/whitespace and deduplicate rows by key column(s), offline.",
    )
    parser.add_argument("input", type=Path, help="Input UTF-8 CSV file")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output CSV path")
    parser.add_argument("--headers", choices=("trim", "snake"), default="trim")
    parser.add_argument("--collapse-space", action="store_true")
    parser.add_argument("--dedupe-on", default="", help="Comma-separated key column names")
    parser.add_argument("--ignore-case", action="store_true")
    parser.add_argument("--keep", choices=("first", "last"), default="first")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    if not args.dry_run and args.output is None:
        parser.error("provide -o/--output or use --dry-run")

    dedupe_cols = [c.strip() for c in args.dedupe_on.split(",") if c.strip()]
    try:
        stats = tidy_csv(
            args.input,
            args.output,
            header_mode=args.headers,
            collapse_space=args.collapse_space,
            dedupe_on=dedupe_cols,
            ignore_case=args.ignore_case,
            keep=args.keep,
            dry_run=args.dry_run,
            force=args.force,
        )
    except (OSError, ValueError) as exc:
        print(f"csvtidy-lite: {exc}", file=sys.stderr)
        return 2

    target = "dry-run" if args.dry_run else str(args.output)
    print(
        f"{target}: rows_in={stats['rows_in']} rows_out={stats['rows_out']} "
        f"duplicates_removed={stats['duplicates_removed']}"
    )
    for dup_line, kept_line in stats["removed_lines"]:
        print(f"  removed line {dup_line} (duplicate of line {kept_line})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

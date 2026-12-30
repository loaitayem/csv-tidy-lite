# csv-tidy-lite

Offline, zero-dependency Python 3 CLI for cleaning CSV headers/whitespace and deduplicating rows by key column(s). Runs locally on your own files with no network calls and no external packages.

*Made with AI tools. Tested on macOS with Python 3.12 (`python3 -I -m unittest discover -s tests`).*

## Quick start

Preview changes without writing any file (`--dry-run`):

```sh
python3 csvtidy_lite.py examples/signups.csv \
  --headers snake --collapse-space --dedupe-on Email --ignore-case --dry-run
```

Observed output on `examples/signups.csv`:

```text
dry-run: rows_in=5 rows_out=3 duplicates_removed=2
  removed line 4 (duplicate of line 2)
  removed line 6 (duplicate of line 3)
```

Write the cleaned CSV to a new file (`-o` refuses to overwrite an existing file unless `--force` is passed):

```sh
python3 csvtidy_lite.py examples/signups.csv -o signups.tidy.csv \
  --headers snake --collapse-space --dedupe-on Email --ignore-case
cat signups.tidy.csv
```

```text
email,name,plan,plan_2
ana@example.com,Ana Silva,Free,Notes A
BEN@example.com,Ben Okoye,Pro,Notes B
cleo@example.com,Cleo Brandt,Pro,Notes D
```

Notice that the duplicate `Plan` header became `plan` and `plan_2`, double spaces in names collapsed to single spaces, trailing whitespace on `ana@example.com ` no longer broke deduplication, and `ben@example.com` matched `BEN@example.com` under `--ignore-case`.

## Options

| Flag | Behavior |
|---|---|
| `--headers trim\|snake` | Trim headers or convert to `snake_case`; blank and duplicate headers get unique suffixes (`col_2`, `plan_2`). |
| `--collapse-space` | Collapse repeated spaces and tabs inside cells. |
| `--dedupe-on "Col1,Col2"` | Deduplicate by one or more original or cleaned column names; rows with all-blank keys are kept. |
| `--ignore-case` | Case-insensitive duplicate key matching. |
| `--keep first\|last` | Keep the first or last occurrence of each duplicate key. |
| `--dry-run` | Print row counts and removed line numbers without writing a file. |
| `--force` | Allow replacing an existing output file. |

## Run tests

```sh
python3 -I -m unittest discover -s tests -v
```

## Limits

- Command-line tool for UTF-8 CSV files read into memory; tested on macOS with Python 3.12 only (Windows and Linux not tested here).
- Does not modify your input file, edit `.xlsx` workbooks, evaluate spreadsheet formulas, or normalize dates/numbers.
- For untrusted CSVs, inspect output as plain text or import with formula evaluation disabled.

## License

Free to use, not to resell — see [LICENSE](../LICENSE).

© 2026 FABROQ LLC. Terms of use: see [LICENSE](../LICENSE).

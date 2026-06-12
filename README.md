# csvpeek

A tiny, **zero-dependency** CSV inspector for the command line. Preview rows, inspect column types and fill rates, and get quick numeric stats — without opening a spreadsheet or spinning up pandas.

## Install

```bash
pip install .
```

Or run it straight from the repo without installing:

```bash
python -m csvpeek head data.csv
```

## Usage

### Preview the first rows

```bash
csvpeek head data.csv -n 5
```

```
name   age  score  active  notes
----   ---  -----  ------  -----
alice  34   91.5   true    likes cats
bob    28   77.0   false
```

### Inspect columns

```bash
csvpeek info data.csv
```

```
data.csv: 4 rows x 5 columns

column  type   non-empty  empty  unique  sample
------  ----   ---------  -----  ------  ------
name    str    4          0      4       alice
age     int    4          0      3       34
score   float  3          1      3       91.5
active  bool   4          0      2       true
notes   str    3          1      3       likes cats
```

Column types are inferred from the data: `int`, `float`, `bool`, `str`, or `empty`.

### Numeric stats

```bash
csvpeek stats data.csv
```

```
column  count  min  max   mean   median  stdev
------  -----  ---  ---   ----   ------  -----
age     4      28   41    32.75  31      6.185
score   3      77   91.5  85.58  88.25   7.563
```

### Options

| Flag | Description |
|------|-------------|
| `-n, --lines N` | rows to show with `head` (default 10) |
| `-d, --delimiter C` | field delimiter, e.g. `-d ';'` (default `,`) |
| `--version` | print version |

## Running the tests

```bash
python -m unittest discover tests -v
```

## Why not pandas?

Sometimes you just want to know what's *in* a file before deciding how to process it. `csvpeek` starts instantly, has no dependencies, and works anywhere Python 3.10+ does.

## License

MIT

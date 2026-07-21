# MP-3000A RDX reader

> **Status: experimental.** The reader is under active cleanup and its API may
> change before the first stable release.

Python utilities for splitting and reading Radiometrics MP-3000A ground-based
microwave radiometer CSV exports. A source file can contain several record
types; `RDXRead` separates those records and returns a selected type as a
pandas `DataFrame` with UTC timestamps.

This is an independent community project. It is not affiliated with or
endorsed by Radiometrics Corporation.

## Supported input

The reusable reader currently handles MP-3000A CSV files whose names contain
one of these level markers:

- `_lv0.csv`
- `_lv1.csv`
- `_lv2.csv`

The repository includes example files in `dain/`. These examples should be
reviewed for redistribution rights and sensitive site metadata before a formal
release.

## Installation

Python 3.9 or newer is recommended.

```bash
git clone https://github.com/renochoi/_read_rdx.git
cd _read_rdx
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with
`.venv\\Scripts\\Activate.ps1`.

## Usage

```python
from modules.rdx_reader import RDXRead

reader = RDXRead()

# Read level-1 record type 50. If necessary, the source is first split into
# files such as 2024-04-29_13-07-17_lv1_50.csv.
frame = reader.read_lv1(
    "dain/2024-04-29_13-07-17_lv1.csv",
    record_type="50",
)

print(frame.head())
print(frame["DateTime"].dtype)
```

To keep generated split files separate from the source data:

```python
frame = reader.read_lv2(
    "path/to/observation_lv2.csv",
    record_type="400",
    output_dir="build/split",
)
```

The original method names `read_lv0_data`, `read_lv1_data`, and
`read_lv2_data`, and the original class name `radiometrics`, remain available
for compatibility.

## Record types

Radiometrics files use a header record number followed by related data record
numbers. For example, a header numbered `50` describes data rows numbered
`51` through `55`. `prepare_original()` discovers the header numbers and
writes one normalized CSV for each group.

Default selections are currently `15` for level 0, `50` for level 1, and
`400` for level 2. Because instrument configurations differ, pass
`record_type` explicitly when possible.

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

The automated tests use small synthetic records and do not require access to
an MP-3000A instrument or private observational data.

The top-level plotting scripts are historical research examples. They contain
machine-specific paths and are not yet portable command-line tools. The
reusable interface is `modules.rdx_reader.RDXRead`.

`pytest.ini` deliberately limits discovery to `tests/`; historical files named
`*_test.py` are examples, not automated tests.

## Limitations

- Only the CSV structures represented by the current examples and tests have
  been checked.
- Exported timestamps are interpreted as UTC.
- Binary or proprietary RDX formats are not supported.
- Large files are split with a straightforward line-by-line implementation;
  performance has not been benchmarked.

## License

This project is available under the BSD 3-Clause License. See `LICENSE`.

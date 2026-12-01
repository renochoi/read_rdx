# read_rdx

Python reader for the CSV files written by **Radiometrics MP-3000A** microwave radiometers (MCM-C operating code and VizMet-B).

The operating code writes seven files. Six are CSV. `RDXRead` splits a CSV on its header records and returns one block as a pandas `DataFrame`. `ser.txt` is the serial log, with lines marked `T` (transmit) and `R` (receive), and is not read here.

File names follow `yyyy-mm-dd_hh-mm-ss_xxx.csv`. The stamp in the name is the time the file was opened.

This repository contains the scripts only. MP-3000A data files are not included.

This is an independent project. It is not affiliated with or endorsed by Radiometrics Corporation.

## Output files

Section and table numbers refer to the Operator's Manual (MCM-C), February 2018, Section 5.2. "Record" is the header number passed to the reader. The default is the header of the main product in that file.

| Section | File | Contents | Method | Default record | Status |
|---|---|---|---|---|---|
| 5.2.6, Table 5-5 | `*_lv0.csv` | Raw engineering values, enough to reprocess level 1 with another calibration | `read_lv0` | 15 | Tested |
| 5.2.7, Table 5-6 | `*_lv1.csv` | Brightness temperatures, from level 0 and `mp.cfg` | `read_lv1` | 50 | Tested |
| 5.2.8, Table 5-7 | `*_lv2.csv` | Temperature, vapour, liquid and relative-humidity profiles, and the scalar retrievals | `read_lv2` | 400 | Tested |
| 5.2.10, Table 5-8 | `*_tip.csv` | A successful TIP calibration | `read_tip` | 30 | Tested |
| 5.2.11, Table 5-9 | `*_ln2.csv` | LN2 calibration | `read_ln2` | 30 | No sample file |
| 5.2.5, Table 5-4 | `*_healthstatus.csv` | Subsystem flags. 2 = Good, 1 = Check, 0 = Service | `read_healthstatus` | — | Tested |
| 5.2.9 | `*_ser.txt` | Serial traffic between the control computer and the MCM-C | not read | — | — |

"Tested" means a V9.00 export from 29 April 2024 was read for the default record, and for level-0 records 0 and 99. The columns of a health-status file are the subsystem names on its header line (`System`, `MCM`, `RCV0`, `RCV1`, and so on).

## Record types

The third field of every CSV record is the record type. A line that begins with `Record` is the header of a block. Data lines belong to that header until the next header. The frame for a header contains every data record in the block, and the column named with the header number holds the data-record number.

Tables 5-5 to 5-9:

| File | Header | Data records | Contents |
|---|---|---|---|
| lv0 | 0 | the line itself | Error report (Appendix D) |
| lv0 | 15 | 16, 17 | Sky observations. 16 = `obs`, 17 = `cal21` |
| lv0 | 25 | 26 | Internal ambient black body. 26 = `trcvcal` |
| lv0 | 30 | 31 | GPS (`tdp`): time, date, position |
| lv0 | 40 | 41 | Surface met: Tamb, RH, pressure, Tir, rain |
| lv0 | 60 | 61 | LN2 calibration, including the black-body and LN2 looks |
| lv0 | 90 | 91 | Housekeeping (`eng`) |
| lv0 | 99 | the line itself | Echo of `mp.cfg` |
| lv1 | 40 | 41 | Surface met |
| lv1 | 50 | 51 | Sky brightness temperature for one `obs` |
| lv2 | 100 | 101 | Index of the vector retrievals. One row names each profile |
| lv2 | 200 | 201 | Surface met: Tamb, RH, pressure, Tir, rain |
| lv2 | 300 | 301 | Scalar retrieval |
| lv2 | 400 | 401, 402, 403, 404 | Profiles at 58 heights. 401 temperature (K), 402 vapour density (g/m³), 403 liquid (g/m³), 404 relative humidity (%) |
| lv2 | 99 | the line itself | Echo of the procedure file |
| tip | 10 | 11 | Calibration block copied from `mp.cfg` |
| tip | 30 | 31 | Tnd normalised to TkBB = 290 K, and the regression coefficient r |
| ln2 | 10 | 11 | Calibration block copied from `mp.cfg` |
| ln2 | 30 | 31 | Tnd normalised to TkBB = 290 K |

A reader keeps a header that is not in these tables. The column titles on that header line are the names the file gives. V9.00 writes level-0 headers 10, 20 and 80, which the 2018 tables do not list. Level-2 type 99 is the copy of the procedure file described in the 2019 Radiometrics training notes.

Type 0 and type 99 have no header line. The text after the third comma is returned in `Text`, and commas inside that text stay in the one cell.

## Level-2 heights

Section 2.1. Profiles are retrieved on 58 levels: 50 m steps from the surface to 500 m, 100 m steps to 2 km, and 250 m steps from 2 km to 10 km. `lv2_heights_km()` returns that grid in kilometres. In the CSV the same numbers are column names with two decimal places, from `0.00` to `10.00`. Above about 7 km the vapour density and temperature move toward the climatological mean.

```python
from modules.rdx_reader import RDXRead, lv2_heights_km

profiles = RDXRead().read_lv2("path/to/2024-04-29_13-07-17_lv2.csv")
temperature = profiles[profiles["400"] == 401]
heights = [f"{height:.2f}" for height in lv2_heights_km()]
temperature[heights]          # kelvin, shape (n_times, 58)
```

Record 101, under header 100, is the index the file writes for these four profiles.

## Requirements

- Python 3.9 or newer
- `pandas` (2.x; the reader module)

```bash
pip install pandas
```

`modules/rdx_reader.py` needs only `pandas`.

`rdx_fwhm.py` also needs `numpy` and `matplotlib`. It interpolates Table 2-1 inside each band: full width at half power is 6.3° at 22 GHz and 4.9° at 30 GHz, and 2.5° at 51 GHz and 2.4° at 59 GHz. A frequency between the K band and the V band is left undefined.

## Usage

Run from the repository root so that `modules` can be imported.

```python
from modules.rdx_reader import RDXRead

reader = RDXRead()
bright = reader.read_lv1("path/to/2024-04-29_13-07-17_lv1.csv")

bright["50"]            # 51 on every brightness-temperature row
bright["DateTime"]      # end of the observation, UTC
```

Pass the header number to select another block. Record 0 is the error list in a level-0 file:

```python
errors = reader.read_lv0("path/to/session_lv0.csv", record_type="0")
errors["Text"]

health = reader.read_healthstatus("path/to/session_healthstatus.csv")
```

`output_dir` writes the requested block somewhere other than next to the source. `prepare_original` writes every block. The names `read_lv0_data`, `read_lv1_data`, `read_lv2_data`, and the class name `radiometrics`, call the same methods.

### Return conventions

- Each `read_lv0`, `read_lv1`, `read_lv2`, `read_tip` and `read_ln2` call returns one header block as a `DataFrame`. `read_healthstatus` returns the flag table.
- Field 1 is the sequential record number, column `Record`. Sorting by record type does not destroy the original order.
- Field 2 is the time the observation finished, `mm/dd/yyyy hh:mm:ss`. A two-digit year is accepted. Section 5.3: the stamp is the Windows clock, set from the GPS receiver before each new set of files. The reader returns it as UTC, in `DateTime`.
- Field 3 is the record type. In the frame it is the column named with the header number (`"15"`, `"50"`, `"400"`, …).
- Characters `+ - % / | : ( )` and spaces are removed from header names, so `Date/Time` becomes `DateTime`, `Rh(%)` becomes `Rh`, and `Ch  22.234` becomes `Ch22.234`. Height columns such as `0.00` are unchanged.

### Tests

```bash
python -m pip install pytest
python -m pytest
```

The tests build small records.

## Repository layout

```
read_rdx/
├── README.md
├── LICENSE
├── .gitignore
├── rdx_fwhm.py                # Table 2-1 beam width at the channel frequencies
├── modules/
│   ├── __init__.py
│   └── rdx_reader.py          # RDXRead, record catalogue, 58-height grid
└── tests/
    └── test_rdx_reader.py
```

## Known issues

- A missing path raises `FileNotFoundError`. A header that the file does not contain raises `ValueError`.
- The first read of a record writes that block beside the source, or under `output_dir`, and reuses the file while the source is unchanged. `prepare_original` writes every block.
- `ser.txt` is not parsed.

## Reference

Radiometrics Corporation, *Operator's Manual (MCM-C)*, February 2018, Section 2.1, Section 5.2, Tables 5-4 to 5-9.

Radiometrics Corporation, *Operator's Appendices (MCM-C)*, February 2018, Appendix D (level-0 record type 0) and Appendix N (CSV file format; K band 22.0–30.0 GHz, V band 51.0–59.0 GHz; 35 calibrated channels).

Radiometrics training notes, *Output Files* (2019): a data record uses the same base number as its header, and a level-2 type 99 line is a copy of the procedure file.

## License

BSD 3-Clause. See `LICENSE`.

## Author

Reno Choi, Specube

Version history (from `modules/rdx_reader.py`):

- 0.1 (13 Aug 2018): split a mixed level file and read level 0, 1 and 2
- 0.2 (30 Nov 2026): blocks follow Section 5.2; error reports and `mp.cfg` / procedure echoes are kept; TIP, LN2 and health status; the 58 retrieval heights
- 0.3 (30 Nov 2026): a read builds only the requested block

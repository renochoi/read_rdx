#!/usr/bin/env python3
"""Readers for Radiometrics MP-3000A CSV exports.

The operating code writes seven files (Operator's Manual, MCM-C, February
2018, Section 5.2). Six are CSV. This module splits a CSV into one table per
header record and returns that table as a DataFrame. ser.txt is the serial
log and is not read here.

Reference:
    Radiometrics Corporation, Operator's Manual (MCM-C), February 2018,
    Section 2.1 (58 retrieval heights), Section 5.2 (output files),
    Tables 5-4 to 5-9 (health flags and record types).
    Operator's Appendices (MCM-C), February 2018, Appendix D (record type 0)
    and Appendix N (data file format: ASCII CSV).

History:
    0.1 (13 Aug 2018): split a mixed level file and read lv0, lv1, lv2
    0.2 (30 Nov 2026): record blocks follow Section 5.2; type 0 and type 99
        are kept; tip, ln2 and healthstatus are read; the 58 level-2
        heights are the grid in Section 2.1
    0.3 (30 Nov 2026): a read builds only the requested block. The other
        blocks stay in the source until prepare_original is asked for them
"""

from __future__ import annotations

import io
import re
from pathlib import Path

import pandas as pd


_UNSAFE_HEADER_CHARACTERS = re.compile(r"[+\-%/|: ()]")

# Record types that are the data line itself. They have no "Record,..." header.
# Type 0: Table 5-5 and Appendix D. Type 99: Table 5-5 (mp.cfg echo). Level-2
# files use type 99 for the procedure-file echo.
_STANDALONE_RECORD_TYPES = {"0", "99"}

_FILE_KINDS = ("lv0", "lv1", "lv2", "tip", "ln2", "healthstatus")

# Header record returned when the caller does not name one. Each default is
# the header of the principal product in that file (Tables 5-5 to 5-9).
_DEFAULT_RECORDS = {
    "lv0": "15",
    "lv1": "50",
    "lv2": "400",
    "tip": "30",
    "ln2": "30",
}

# Header number -> what Table 5-5, 5-6, 5-7, 5-8 or 5-9 says that block is.
# Data rows carry the following numbers (16 and 17 belong to header 15, and
# so on) and are returned in the header's table.
RECORD_TYPES = {
    "lv0": {
        "0": "Error report (Appendix D). No header line.",
        "15": "Sky observations. 16 = obs, 17 = cal21.",
        "25": "Internal ambient black body. 26 = trcvcal black-body observation.",
        "30": "GPS (tdp command). 31 = time, date and position.",
        "40": "Surface meteorological sensors. 41 = Tamb, RH, pressure, Tir, rain.",
        "60": "LN2 calibration. 61 = black-body and LN2 observations.",
        "90": "Housekeeping (eng command). 91 = engineering data.",
        "99": "Echo of mp.cfg. No header line.",
    },
    "lv1": {
        "40": "Surface meteorological sensors. 41 = surface met data.",
        "50": "Sky brightness temperatures. 51 = obs brightness temperatures.",
    },
    "lv2": {
        "100": "Vector retrieval index. 101 = one entry per profile record.",
        "200": "Surface meteorological sensors. 201 = Tamb, RH, pressure, Tir, rain.",
        "300": "Scalar retrievals. 301 = integrated vapour, integrated liquid, cloud base.",
        "400": (
            "Vector retrievals at 58 heights. "
            "401 = temperature (K), 402 = vapour density (g/m^3), "
            "403 = liquid (g/m^3), 404 = relative humidity (%)."
        ),
        "99": "Echo of the procedure file. No header line.",
    },
    "tip": {
        "10": "Calibration block copied from mp.cfg. 11 = the coefficient rows.",
        "30": "TIP calibration results. 31 = Tnd at TkBB = 290 K, and r, per frequency.",
    },
    "ln2": {
        "10": "Calibration block copied from mp.cfg. 11 = the coefficient rows.",
        "30": "LN2 calibration results. 31 = Tnd at TkBB = 290 K, per frequency.",
    },
}

# Table 5-4.
HEALTH_STATUS = {2: "Good", 1: "Check", 0: "Service"}


def lv2_heights_km():
    """Return the 58 level-2 retrieval heights, in kilometres.

    Section 2.1: 50 m steps from the surface to 500 m, then 100 m steps to
    2 km, then 250 m steps from 2 km to 10 km. Column names in a level-2
    file are these heights printed with two decimal places (``0.00`` ...
    ``10.00``).
    """

    metres = list(range(0, 501, 50))
    metres += list(range(600, 2001, 100))
    metres += list(range(2250, 10001, 250))
    return [metre / 1000.0 for metre in metres]


def _normalize_record_type(value):
    text = str(value).strip()
    if text.isdigit():
        return str(int(text))
    return text


def _file_kind(path):
    return path.stem.split("_")[-1].lower()


def _quote_csv(value):
    if "," in value or '"' in value or "\n" in value or "\r" in value:
        return '"' + value.replace('"', '""') + '"'
    return value


def _header_for(row_type, header_types):
    """Return the header whose block contains row_type.

    Section 5.2.4: a data record belongs to the header with the same base
    number. The base is the greatest header strictly below the data record,
    provided the data record is still below the next header.
    """

    owner = None
    for header in header_types:
        if header < row_type:
            owner = header
        else:
            break
    if owner is None:
        return None
    for header in header_types:
        if header > owner:
            if row_type >= header:
                return None
            break
    return owner


def _header_rows(lines):
    """Header lines only. A data file has a handful of these, at most."""

    header_lines = {}
    for line in lines:
        if not line.startswith("Record,"):
            continue
        fields = line.split(",")
        if len(fields) < 3:
            continue
        record_type = _normalize_record_type(fields[2])
        if not record_type.isdigit() or record_type in header_lines:
            continue
        cleaned = [_UNSAFE_HEADER_CHARACTERS.sub("", value) for value in fields]
        cleaned[2] = record_type
        header_lines[record_type] = ",".join(cleaned)
    header_types = sorted(int(record_type) for record_type in header_lines)
    return header_lines, header_types


def _third_field(line):
    """Return the third comma-separated field, or None when the line is short."""

    first = line.find(",")
    if first < 0:
        return None
    second = line.find(",", first + 1)
    if second < 0:
        return None
    third = line.find(",", second + 1)
    return first, second, third, line[second + 1:third if third >= 0 else None]


def _csv_for_record(lines, record_type):
    """CSV text of one block, or None when that record is not in the file.

    Only the requested rows are copied. A level-0 file can hold thousands of
    type-0 error lines; asking for the sky block (15) does not format them.
    """

    record_type = _normalize_record_type(record_type)
    header_lines, header_types = _header_rows(lines)
    if record_type in _STANDALONE_RECORD_TYPES:
        rows = [f"Record,DateTime,{record_type},Text"]
        found = False
        wanted = int(record_type)
        for line in lines:
            if line.startswith("Record,"):
                continue
            fields = _third_field(line)
            if fields is None:
                continue
            first, second, third, token = fields
            try:
                if int(token) != wanted:
                    continue
            except ValueError:
                continue
            found = True
            payload = line[third + 1:].strip() if third >= 0 else ""
            rows.append(
                ",".join(
                    (
                        line[:first].strip(),
                        line[first + 1:second].strip(),
                        record_type,
                        _quote_csv(payload),
                    )
                )
            )
        if not found:
            return None
        return "\n".join(rows) + "\n"

    if record_type not in header_lines:
        return None
    wanted = int(record_type)
    next_header = None
    for header in header_types:
        if header > wanted:
            next_header = header
            break
    rows = [header_lines[record_type]]
    for line in lines:
        if line.startswith("Record,"):
            continue
        fields = _third_field(line)
        if fields is None:
            continue
        _first, _second, _third, token = fields
        try:
            row_type = int(token)
        except ValueError:
            continue
        if row_type == 0 or row_type == 99:
            continue
        if row_type > wanted and (next_header is None or row_type < next_header):
            rows.append(line)
    return "\n".join(rows) + "\n"


def _parse_datetime(series):
    """Parse the Section 5.2.3 stamp and label it UTC.

    The manual form is ``mm/dd/yyyy hh:mm:ss``. Exports also use a two-digit
    year. Section 5.3: the stamp is the Windows clock, set from the GPS
    receiver before each new set of files.
    """

    text = series.astype(str).str.strip()
    parsed = pd.to_datetime(text, format="%m/%d/%Y %H:%M:%S", errors="coerce")
    missing = parsed.isna()
    if missing.any():
        parsed.loc[missing] = pd.to_datetime(
            text.loc[missing], format="%m/%d/%y %H:%M:%S", errors="coerce"
        )
    if parsed.isna().any():
        bad = text.loc[parsed.isna()].iloc[0]
        raise ValueError(
            f"Date/Time value is not mm/dd/yyyy hh:mm:ss: {bad}"
        )
    return parsed.dt.tz_localize("UTC")


class RDXRead:
    """Split and load MP-3000A CSV records.

    ``read_lv0``, ``read_lv1``, ``read_lv2``, ``read_tip`` and ``read_ln2``
    return one header block. The column named with the header number holds
    the data-record number (header 15 contains 16 and 17; header 400
    contains 401, 402, 403 and 404). ``read_healthstatus`` returns the
    flag table. Flag values are ``HEALTH_STATUS``.
    """

    def read_lv0(self, filename, record_type=None, output_dir=None):
        """Level 0, raw engineering data. Default record is 15 (sky)."""

        return self._read_level(filename, "lv0", record_type, output_dir)

    def read_lv1(self, filename, record_type=None, output_dir=None):
        """Level 1 brightness temperatures. Default record is 50."""

        return self._read_level(filename, "lv1", record_type, output_dir)

    def read_lv2(self, filename, record_type=None, output_dir=None):
        """Level 2 retrievals. Default record is 400 (58-height profiles)."""

        return self._read_level(filename, "lv2", record_type, output_dir)

    def read_tip(self, filename, record_type=None, output_dir=None):
        """TIP calibration. Default record is 30 (Tnd and r)."""

        return self._read_level(filename, "tip", record_type, output_dir)

    def read_ln2(self, filename, record_type=None, output_dir=None):
        """LN2 calibration. Default record is 30 (Tnd)."""

        return self._read_level(filename, "ln2", record_type, output_dir)

    def read_healthstatus(self, filename):
        """Subsystem health flags. Table 5-4: 2 Good, 1 Check, 0 Service."""

        source = Path(filename)
        if not source.is_file():
            raise FileNotFoundError(source)
        kind = _file_kind(source)
        if kind != "healthstatus":
            raise ValueError(
                f"Expected a healthstatus file, got: {source.name}"
            )
        frame = pd.read_csv(source)
        frame.columns = [
            _UNSAFE_HEADER_CHARACTERS.sub("", str(name))
            for name in frame.columns
        ]
        if "DateTime" not in frame.columns:
            raise ValueError(f"DateTime column is missing from {source.name}")
        frame["DateTime"] = _parse_datetime(frame["DateTime"])
        self.df = frame
        return frame

    # Names used by the 2018 example scripts.
    read_lv0_data = read_lv0
    read_lv1_data = read_lv1
    read_lv2_data = read_lv2

    def _read_level(self, filename, level, record_type=None, output_dir=None):
        source = Path(filename)
        if not source.is_file():
            raise FileNotFoundError(source)
        if _file_kind(source) != level:
            raise ValueError(f"Expected a {level} file, got: {source.name}")

        record_type = _normalize_record_type(
            self._default_record(level) if record_type is None else record_type
        )
        destination = Path(output_dir) if output_dir else source.parent
        destination.mkdir(parents=True, exist_ok=True)
        split_file = destination / f"{source.stem}_{record_type}.csv"
        fresh = split_file.is_file() and (
            split_file.stat().st_mtime >= source.stat().st_mtime
        )
        if fresh:
            frame = pd.read_csv(split_file)
        else:
            # Copy only this block. The split file is the cache for the
            # next read of the same record.
            csv_text = _csv_for_record(
                source.read_text(encoding="utf-8-sig").splitlines(),
                record_type,
            )
            if csv_text is None:
                raise ValueError(
                    f"Record type {record_type} was not found in {source.name}"
                )
            split_file.write_text(csv_text, encoding="utf-8")
            frame = pd.read_csv(io.StringIO(csv_text))
        if "DateTime" not in frame.columns:
            raise ValueError(f"DateTime column is missing from {split_file.name}")
        frame["DateTime"] = _parse_datetime(frame["DateTime"])
        self.df = frame
        return frame

    @staticmethod
    def _default_record(level):
        return _DEFAULT_RECORDS[level]

    def prepare_original(self, filename, output_dir=None):
        """Split a mixed CSV into one CSV per header record.

        A line whose first field is ``Record`` is a header (Section 5.2.4).
        Following data lines whose type falls before the next header are
        written under that header. Type 0 and type 99 are written on their
        own; the text after the third comma is kept as one column, including
        commas inside a procedure or configuration line.

        The returned list is the record numbers in the order they appear.
        """

        source = Path(filename)
        if not source.is_file():
            raise FileNotFoundError(source)
        destination = Path(output_dir) if output_dir else source.parent
        destination.mkdir(parents=True, exist_ok=True)

        text = source.read_text(encoding="utf-8-sig")
        lines = text.splitlines()

        header_lines = {}
        order = []

        def touch(record_type):
            if record_type not in order:
                order.append(record_type)

        for raw_line in lines:
            fields = raw_line.split(",")
            if len(fields) < 3:
                continue
            if fields[0].strip() == "Record":
                record_type = _normalize_record_type(fields[2])
                if not record_type.isdigit():
                    continue
                touch(record_type)
                if record_type not in header_lines:
                    cleaned = [
                        _UNSAFE_HEADER_CHARACTERS.sub("", value)
                        for value in fields
                    ]
                    cleaned[2] = record_type
                    header_lines[record_type] = ",".join(cleaned)
                continue
            try:
                record_type = str(int(fields[2]))
            except ValueError:
                continue
            if record_type in _STANDALONE_RECORD_TYPES:
                touch(record_type)

        header_types = sorted(int(record_type) for record_type in header_lines)
        buckets = {
            record_type: [header_line]
            for record_type, header_line in header_lines.items()
        }

        for raw_line in lines:
            fields = raw_line.split(",")
            if len(fields) < 3 or fields[0].strip() == "Record":
                continue
            try:
                row_type = int(fields[2])
            except ValueError:
                continue
            record_type = str(row_type)
            if record_type in _STANDALONE_RECORD_TYPES:
                buckets.setdefault(
                    record_type,
                    [f"Record,DateTime,{record_type},Text"],
                )
                payload = raw_line.split(",", 3)[3] if raw_line.count(",") >= 3 else ""
                buckets[record_type].append(
                    ",".join(
                        [
                            fields[0].strip(),
                            fields[1].strip(),
                            record_type,
                            _quote_csv(payload.strip()),
                        ]
                    )
                )
                continue
            owner = _header_for(row_type, header_types)
            if owner is None:
                continue
            buckets[str(owner)].append(raw_line)

        for record_type, block in buckets.items():
            path = destination / f"{source.stem}_{record_type}.csv"
            path.write_text("\n".join(block) + "\n", encoding="utf-8")

        self.dataidx = order
        return order


# Class name used by the 2018 example scripts.
radiometrics = RDXRead

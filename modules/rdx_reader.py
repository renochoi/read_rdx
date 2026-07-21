"""Readers for Radiometrics MP-3000A RDX CSV exports."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


_UNSAFE_HEADER_CHARACTERS = re.compile(r"[+\-%/|: ()]")


class RDXRead:
    """Split and load MP-3000A level 0, 1, and 2 CSV records."""

    _DEFAULT_RECORDS = {"lv0": "15", "lv1": "50", "lv2": "400"}

    def read_lv0(self, filename, record_type=None, output_dir=None):
        return self._read_level(filename, "lv0", record_type, output_dir)

    def read_lv1(self, filename, record_type=None, output_dir=None):
        return self._read_level(filename, "lv1", record_type, output_dir)

    def read_lv2(self, filename, record_type=None, output_dir=None):
        return self._read_level(filename, "lv2", record_type, output_dir)

    # Compatibility with the names used by the original example scripts.
    read_lv0_data = read_lv0
    read_lv1_data = read_lv1
    read_lv2_data = read_lv2

    def _read_level(self, filename, level, record_type=None, output_dir=None):
        source = Path(filename)
        if not source.is_file():
            raise FileNotFoundError(source)
        if level not in source.stem.split("_"):
            raise ValueError(f"Expected a {level} file, got: {source.name}")

        record_type = str(record_type or self._DEFAULT_RECORDS[level])
        destination = Path(output_dir) if output_dir else source.parent
        split_file = destination / f"{source.stem}_{record_type}.csv"
        if not split_file.exists():
            self.prepare_original(source, destination)
        if not split_file.exists():
            raise ValueError(
                f"Record type {record_type} was not found in {source.name}"
            )

        frame = pd.read_csv(split_file)
        if "DateTime" not in frame.columns:
            raise ValueError(f"DateTime column is missing from {split_file.name}")
        frame["DateTime"] = pd.to_datetime(
            frame["DateTime"].astype(str).str.strip(), format="mixed", utc=True
        )
        self.df = frame
        return frame

    def prepare_original(self, filename, output_dir=None):
        """Split a mixed RDX CSV into one CSV per header record type.

        MP-3000A headers use a base record number (for example, 50), while
        matching data rows use one of the next five numbers (51 through 55).
        The returned list contains the base record numbers found in the file.
        """

        source = Path(filename)
        if not source.is_file():
            raise FileNotFoundError(source)
        destination = Path(output_dir) if output_dir else source.parent
        destination.mkdir(parents=True, exist_ok=True)

        record_types = []
        output_paths = {}
        with source.open("r", encoding="utf-8-sig", newline="") as stream:
            for raw_line in stream:
                fields = raw_line.rstrip("\r\n").split(",")
                if len(fields) < 3:
                    continue

                cleaned = [_UNSAFE_HEADER_CHARACTERS.sub("", value) for value in fields]
                if cleaned[0] == "Record":
                    record_type = cleaned[2]
                    record_types.append(record_type)
                    output_path = destination / f"{source.stem}_{record_type}.csv"
                    output_paths[record_type] = output_path
                    output_path.write_text(",".join(cleaned) + "\n", encoding="utf-8")
                    continue

                try:
                    row_type = int(cleaned[2])
                except ValueError:
                    continue

                for record_type in record_types:
                    base_type = int(record_type)
                    if base_type < row_type <= base_type + 5:
                        with output_paths[record_type].open("a", encoding="utf-8") as output:
                            output.write(raw_line.rstrip("\r\n") + "\n")
                        break

        self.dataidx = record_types
        return record_types


# Backward-compatible class name used by early versions of this repository.
radiometrics = RDXRead

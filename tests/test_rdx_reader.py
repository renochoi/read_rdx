from pathlib import Path

import pandas as pd
import pytest

from modules.rdx_reader import RDXRead


LV1_SAMPLE = """Record,Date/Time,40,Tamb(K),Rh(%),DataQuality
Record,Date/Time,50,Az(deg),El(deg),TkBB(K),DataQuality
1,04/29/24 13:07:49,41,290.8,80.39,1
2,04/29/24 13:09:24,51,0.01,19.80,303.589,1
3,04/29/24 13:09:57,51,0.01,90.00,303.586,1
"""


def write_sample(path: Path) -> Path:
    path.write_text(LV1_SAMPLE, encoding="utf-8")
    return path


def test_prepare_original_splits_record_types(tmp_path):
    source = write_sample(tmp_path / "2024-04-29_13-07-17_lv1.csv")

    record_types = RDXRead().prepare_original(source)

    assert record_types == ["40", "50"]
    assert (tmp_path / "2024-04-29_13-07-17_lv1_40.csv").exists()
    assert (tmp_path / "2024-04-29_13-07-17_lv1_50.csv").exists()


def test_read_lv1_loads_requested_record_as_utc(tmp_path):
    source = write_sample(tmp_path / "2024-04-29_13-07-17_lv1.csv")

    frame = RDXRead().read_lv1(source, "50")

    assert len(frame) == 2
    assert list(frame["50"]) == [51, 51]
    assert isinstance(frame.loc[0, "DateTime"], pd.Timestamp)
    assert str(frame.loc[0, "DateTime"].tz) == "UTC"


def test_lv0_uses_record_type_15_by_default(tmp_path):
    source = tmp_path / "2024-04-29_13-07-17_lv0.csv"
    source.write_text(
        "Record,Date/Time,15,Az(deg),DataQuality\n"
        "1,04/29/2024 13:07:49,16,0.01,1\n",
        encoding="utf-8",
    )

    frame = RDXRead().read_lv0(source)

    assert list(frame["15"]) == [16]


def test_read_uses_an_explicit_output_directory(tmp_path):
    source = write_sample(tmp_path / "2024-04-29_13-07-17_lv1.csv")
    output_dir = tmp_path / "split"

    RDXRead().read_lv1(source, "50", output_dir)

    assert (output_dir / "2024-04-29_13-07-17_lv1_50.csv").exists()


def test_read_rejects_the_wrong_level(tmp_path):
    source = write_sample(tmp_path / "2024-04-29_13-07-17_lv1.csv")

    with pytest.raises(ValueError, match="Expected a lv2 file"):
        RDXRead().read_lv2(source)

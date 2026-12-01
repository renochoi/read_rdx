import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from modules.rdx_reader import RDXRead, lv2_heights_km
from rdx_fwhm import beamwidth_deg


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


def test_read_writes_only_the_requested_block(tmp_path):
    source = tmp_path / "2024-04-29_13-07-17_lv0.csv"
    source.write_text(
        "1,04/29/2024 13:07:20,99,config line\n"
        "Record,Date/Time,15,Note\n"
        "2,04/29/2024 13:07:21,16,obs\n"
        "3,04/29/2024 13:07:22, 0,RS-422 time out\n",
        encoding="utf-8",
    )

    frame = RDXRead().read_lv0(source, "15")

    assert list(frame["15"]) == [16]
    assert (tmp_path / "2024-04-29_13-07-17_lv0_15.csv").exists()
    assert not (tmp_path / "2024-04-29_13-07-17_lv0_0.csv").exists()
    assert not (tmp_path / "2024-04-29_13-07-17_lv0_99.csv").exists()


def test_read_uses_an_explicit_output_directory(tmp_path):
    source = write_sample(tmp_path / "2024-04-29_13-07-17_lv1.csv")
    output_dir = tmp_path / "split"

    RDXRead().read_lv1(source, "50", output_dir)

    assert (output_dir / "2024-04-29_13-07-17_lv1_50.csv").exists()


def test_read_rejects_the_wrong_level(tmp_path):
    source = write_sample(tmp_path / "2024-04-29_13-07-17_lv1.csv")

    with pytest.raises(ValueError, match="Expected a lv2 file"):
        RDXRead().read_lv2(source)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        RDXRead().read_lv1(tmp_path / "2024-04-29_13-07-17_lv1.csv")


def test_data_stays_inside_its_header_block(tmp_path):
    source = tmp_path / "2024-04-29_13-07-17_lv0.csv"
    source.write_text(
        "Record,Date/Time,10,Note\n"
        "Record,Date/Time,15,Note\n"
        "Record,Date/Time,25,Note\n"
        "1,04/29/2024 13:07:20,11,under-10\n"
        "2,04/29/2024 13:07:21,16,obs\n"
        "3,04/29/2024 13:07:22,17,cal21\n"
        "4,04/29/2024 13:07:23,26,blackbody\n"
        "5,04/29/2024 13:07:24, 0,RS-422 time out, with a comma\n"
        "6,04/29/2024 13:07:25,99,obs,0,19.8,200\n",
        encoding="utf-8",
    )
    reader = RDXRead()

    sky = reader.read_lv0(source, "15")
    blackbody = reader.read_lv0(source, "25")
    errors = reader.read_lv0(source, "0")
    config = reader.read_lv0(source, "99")

    assert list(sky["15"]) == [16, 17]
    assert list(blackbody["25"]) == [26]
    assert list(errors["Text"]) == ["RS-422 time out, with a comma"]
    assert list(config["Text"]) == ["obs,0,19.8,200"]
    assert str(errors.loc[0, "DateTime"].tz) == "UTC"


def test_lv2_profile_block_uses_the_manual_height_grid():
    heights = lv2_heights_km()

    assert len(heights) == 58
    assert heights[0] == 0.0
    assert heights[10] == 0.5
    assert heights[11] == 0.6
    assert 2.0 in heights
    assert 2.25 in heights
    assert heights[-1] == 10.0
    assert [f"{height:.2f}" for height in heights[:3]] == ["0.00", "0.05", "0.10"]


def test_tip_default_is_the_calibration_result(tmp_path):
    source = tmp_path / "2024-04-29_13-07-17_tip.csv"
    source.write_text(
        "Record,Date/Time,10,Freq,Tnd\n"
        "1,04/29/2024 13:07:38,11,22.000,284.34\n"
        "Record,Date/Time,30,TkBB(K),Tnd\n"
        "2,04/29/2024 13:15:51,31,303.603,284.669\n",
        encoding="utf-8",
    )

    frame = RDXRead().read_tip(source)

    assert list(frame["30"]) == [31]


def test_healthstatus_flags_and_clock(tmp_path):
    source = tmp_path / "2024-04-30_00-07-20_healthstatus.csv"
    source.write_text(
        "Date/Time,System,MCM\n"
        "04/30/2024 00:07:57,2,1\n",
        encoding="utf-8",
    )

    frame = RDXRead().read_healthstatus(source)

    assert frame.loc[0, "System"] == 2
    assert frame.loc[0, "MCM"] == 1
    assert str(frame.loc[0, "DateTime"].tz) == "UTC"


def test_a_newer_source_is_split_again(tmp_path):
    source = tmp_path / "2024-04-29_13-07-17_lv1.csv"
    source.write_text(
        "Record,Date/Time,50,Tamb(K)\n"
        "1,04/29/24 13:07:49,51,290.8\n",
        encoding="utf-8",
    )
    reader = RDXRead()
    first = reader.read_lv1(source)
    assert len(first) == 1

    source.write_text(
        "Record,Date/Time,50,Tamb(K)\n"
        "1,04/29/24 13:07:49,51,290.8\n"
        "2,04/29/24 13:09:24,51,290.7\n",
        encoding="utf-8",
    )
    # The split was just written, so force it to look older than the source.
    split = tmp_path / "2024-04-29_13-07-17_lv1_50.csv"
    os.utime(split, (split.stat().st_atime, source.stat().st_mtime - 10))

    second = reader.read_lv1(source)
    assert len(second) == 2


def test_beamwidth_follows_table_2_1():
    assert beamwidth_deg(22.0) == pytest.approx(6.3)
    assert beamwidth_deg(30.0) == pytest.approx(4.9)
    assert beamwidth_deg(51.0) == pytest.approx(2.5)
    assert beamwidth_deg(59.0) == pytest.approx(2.4)
    assert beamwidth_deg(26.0) == pytest.approx(6.3 + (4.9 - 6.3) * (26.0 - 22.0) / 8.0)
    assert np.isnan(beamwidth_deg(40.0))


_REPO = Path(__file__).resolve().parents[1]
SESSION = "2024-04-29_13-07-17"
DAIN = next(
    (
        path
        for path in (_REPO / "dain", _REPO.parent / "dain")
        if (path / f"{SESSION}_lv2.csv").is_file()
    ),
    _REPO / "dain",
)


@pytest.mark.skipif(
    not (DAIN / f"{SESSION}_lv2.csv").is_file(),
    reason="sample session is not in the tree",
)
def test_april_2024_session_matches_the_manual(tmp_path):
    reader = RDXRead()
    output = tmp_path / "split"

    sky = reader.read_lv0(DAIN / f"{SESSION}_lv0.csv", "15", output)
    errors = reader.read_lv0(DAIN / f"{SESSION}_lv0.csv", "0", output)
    config = reader.read_lv0(DAIN / f"{SESSION}_lv0.csv", "99", output)
    bright = reader.read_lv1(DAIN / f"{SESSION}_lv1.csv", "50", output)
    profiles = reader.read_lv2(DAIN / f"{SESSION}_lv2.csv", "400", output)
    tip = reader.read_tip(DAIN / f"{SESSION}_tip.csv", output_dir=output)
    health = reader.read_healthstatus(DAIN / "2024-04-30_00-07-20_healthstatus.csv")

    assert set(sky["15"]) <= {16, 17}
    assert errors["Text"].str.contains("RS-422").any()
    assert config["Text"].str.contains("Radiometrics").any()
    assert set(bright["50"]) == {51}
    assert set(profiles["400"]) == {401, 402, 403, 404}
    columns = [f"{height:.2f}" for height in lv2_heights_km()]
    assert columns[0] in profiles.columns
    assert columns[-1] in profiles.columns
    assert len(columns) == 58
    assert list(tip["30"]) == [31]
    assert set(health["System"]) <= {0, 1, 2}

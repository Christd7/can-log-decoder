import csv

import pytest

from can_log_decoder.cli import main


def run(examples, command, log, output, *extra):
    dbc = examples / "demo.dbc"
    return main([command, str(log), "--dbc", str(dbc), "-o", str(output), *extra])


@pytest.mark.parametrize("log", ["demo.log", "demo.asc"])
def test_decode_writes_csv(examples, tmp_path, capsys, log):
    output = tmp_path / "out.csv"
    assert run(examples, "decode", examples / log, output) == 0

    with output.open(newline="") as file:
        rows = list(csv.DictReader(file))
    # 600 x 3 + 600 x 2 + 120 x 2 + 60 x 2 signals
    assert len(rows) == 3360
    assert rows[0] == {
        "timestamp": "0.000000",
        "can_id": "0x100",
        "message": "EngineData",
        "signal": "EngineSpeed",
        "value": "800",
        "unit": "rpm",
        "label": "",
    }

    summary = capsys.readouterr().out
    assert "1442 total, 1380 decoded, 1 skipped" in summary
    assert "0x7A0 (60x)" in summary
    assert "EngineData (1x)" in summary


def test_plot_writes_png(examples, tmp_path):
    output = tmp_path / "out.png"
    log = examples / "demo.log"
    assert run(examples, "plot", log, output, "-s", "VehicleSpeed", "EngineSpeed") == 0
    assert output.read_bytes().startswith(b"\x89PNG")


def test_plot_reports_missing_signal(examples, tmp_path, capsys):
    output = tmp_path / "out.png"
    assert run(examples, "plot", examples / "demo.log", output, "-s", "Typo") == 1
    assert "Typo" in capsys.readouterr().err
    assert not output.exists()


def test_broken_log_line(examples, tmp_path, capsys):
    log = tmp_path / "broken.log"
    log.write_text("(0.000000) can0 200#27100100\nthis is not a CAN frame\n")
    assert run(examples, "decode", log, tmp_path / "out.csv") == 1
    assert "after frame 1" in capsys.readouterr().err


def test_unsupported_log_type(examples, tmp_path, capsys):
    assert run(examples, "decode", tmp_path / "log.txt", tmp_path / "out.csv") == 1
    assert "unsupported log type '.txt'" in capsys.readouterr().err


def test_missing_log(examples, tmp_path, capsys):
    assert run(examples, "decode", tmp_path / "none.log", tmp_path / "out.csv") == 1
    assert "none.log" in capsys.readouterr().err


def test_output_must_not_overwrite_the_log(examples, tmp_path, capsys):
    log = tmp_path / "trip.log"
    log.write_text("(0.000000) can0 200#27100100\n")
    assert run(examples, "decode", log, log) == 1
    assert "overwrite" in capsys.readouterr().err
    assert log.read_text() == "(0.000000) can0 200#27100100\n"

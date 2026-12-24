"""The expected values are calculated by hand from the bit layout in demo.dbc."""

import can
import pytest

from can_log_decoder.decoder import DbcError, Decoder


def frame(can_id: int, data: str, extended: bool = False, **kwargs) -> can.Message:
    return can.Message(
        arbitration_id=can_id, is_extended_id=extended, data=bytes.fromhex(data), **kwargs
    )


def decode_one(decoder: Decoder, message: can.Message) -> dict[str, float]:
    return {v.signal: v.value for v in decoder.decode([message])}


def test_little_endian_with_scale_and_offset(decoder):
    # 0x2EE0 = 12000 * 0.25 = 3000 rpm; 0x82 = 130 - 40 = 90 degC; 0x7D = 125 * 0.4 = 50 %
    values = decode_one(decoder, frame(0x100, "E02E827D00000000"))
    assert values == pytest.approx({"EngineSpeed": 3000, "CoolantTemp": 90, "ThrottlePosition": 50})


def test_big_endian_signal(decoder):
    # 0x2710 = 10000 * 0.01 = 100 km/h
    values = decode_one(decoder, frame(0x200, "27100100"))
    assert values["VehicleSpeed"] == pytest.approx(100)


def test_negative_signed_signal(decoder):
    # 0xFF83 as signed 16 bit = -125 * 0.1 = -12.5 A
    values = decode_one(decoder, frame(0x18FEF100, "000083FF", extended=True))
    assert values["BatteryCurrent"] == pytest.approx(-12.5)


def test_value_table_gives_label(decoder):
    # Low nibble 3 = Drive, high nibble 5 = fifth gear
    values = {v.signal: v for v in decoder.decode([frame(0x300, "5300")])}
    assert values["GearSelector"].label == "Drive"
    assert (values["CurrentGear"].value, values["CurrentGear"].label) == (5, "")


def test_unknown_id_is_counted(decoder):
    assert decode_one(decoder, frame(0x7A0, "01")) == {}
    assert decoder.stats.unknown_ids == {0x7A0: 1}


def test_same_number_as_extended_id_is_a_different_message(decoder):
    assert decode_one(decoder, frame(0x100, "E02E827D00000000", extended=True)) == {}
    assert decoder.stats.unknown_ids == {0x100: 1}


def test_short_frame_is_counted_and_does_not_stop_decoding(decoder):
    short = frame(0x100, "1027")
    good = frame(0x200, "27100100")
    assert [v.message for v in decoder.decode([short, good])] == ["VehicleMotion"] * 2
    assert decoder.stats.failed == {"EngineData": 1}
    assert decoder.stats.decoded == 1


def test_error_and_remote_frames_are_skipped(decoder):
    frames = [can.Message(is_error_frame=True), frame(0x100, "", is_remote_frame=True)]
    assert list(decoder.decode(frames)) == []
    assert (decoder.stats.total, decoder.stats.skipped) == (2, 2)


def test_invalid_dbc(tmp_path):
    path = tmp_path / "broken.dbc"
    path.write_text("this is not a DBC file")
    with pytest.raises(DbcError, match=r"broken\.dbc"):
        Decoder.from_dbc(path)

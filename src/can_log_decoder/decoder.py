"""Turn raw CAN frames into signal values."""

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

import can
import cantools
from cantools.database.can import Database, Message
from cantools.database.errors import DecodeError
from cantools.database.errors import Error as CantoolsError


class DbcError(Exception):
    """The DBC file cannot be read."""


@dataclass(frozen=True)
class SignalValue:
    """One decoded signal at one point in time."""

    timestamp: float
    can_id: int
    message: str
    signal: str
    value: float
    unit: str
    label: str  # text from the DBC value table, e.g. "Drive"; empty if there is none


@dataclass
class DecodeStats:
    """Counts what happened to every frame, so that no data is lost silently."""

    total: int = 0
    decoded: int = 0
    skipped: int = 0  # error frames and remote frames carry no signal data
    unknown_ids: Counter[int] = field(default_factory=Counter)
    failed: Counter[str] = field(default_factory=Counter)


class Decoder:
    """Decodes frames with the messages of one DBC file."""

    def __init__(self, database: Database) -> None:
        # 0x123 as an 11-bit ID and 0x123 as a 29-bit ID are two different messages,
        # so the frame type has to be part of the lookup key.
        self._messages: dict[tuple[int, bool], Message] = {
            (message.frame_id, message.is_extended_frame): message for message in database.messages
        }
        self.stats = DecodeStats()

    @classmethod
    def from_dbc(cls, path: Path) -> "Decoder":
        try:
            database = cantools.database.load_file(path, database_format="dbc")
        except (CantoolsError, ValueError) as error:
            raise DbcError(f"{path} is not a valid DBC file: {error}") from error
        assert isinstance(database, Database)
        return cls(database)

    def decode(self, frames: Iterable[can.Message]) -> Iterator[SignalValue]:
        """Yield all signal values of the given frames and update ``self.stats``."""
        for frame in frames:
            self.stats.total += 1
            if frame.is_error_frame or frame.is_remote_frame:
                self.stats.skipped += 1
                continue

            message = self._messages.get((frame.arbitration_id, frame.is_extended_id))
            if message is None:
                self.stats.unknown_ids[frame.arbitration_id] += 1
                continue

            try:
                values = message.decode(bytes(frame.data), decode_choices=False)
            except DecodeError:
                # Typical reasons: payload shorter than the DBC says, invalid multiplexer value.
                self.stats.failed[message.name] += 1
                continue

            self.stats.decoded += 1
            assert isinstance(values, dict)
            for name, value in values.items():
                signal = message.get_signal_by_name(name)
                assert isinstance(value, int | float)
                label = signal.choices.get(int(value), "") if signal.choices else ""
                yield SignalValue(
                    timestamp=frame.timestamp,
                    can_id=frame.arbitration_id,
                    message=message.name,
                    signal=name,
                    value=value,
                    unit=signal.unit or "",
                    label=str(label),
                )

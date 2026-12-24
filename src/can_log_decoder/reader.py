"""Read CAN frames from a log file."""

from collections.abc import Iterator
from pathlib import Path

import can

SUPPORTED_SUFFIXES = (".log", ".asc")


class LogFormatError(Exception):
    """The log file has an unsupported type or a line that cannot be parsed."""


def read_frames(path: Path) -> Iterator[can.Message]:
    """Yield the frames of a candump (.log) or Vector ASC (.asc) file one by one.

    The file is streamed, so large logs do not have to fit into memory.
    """
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        supported = ", ".join(SUPPORTED_SUFFIXES)
        raise LogFormatError(f"unsupported log type '{path.suffix}' (supported: {supported})")

    count = 0
    try:
        with can.LogReader(path) as reader:
            for frame in reader:
                count += 1
                yield frame
    except (ValueError, IndexError) as error:
        raise LogFormatError(f"{path}: cannot parse the entry after frame {count}") from error

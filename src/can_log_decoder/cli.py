"""Command line interface."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from can_log_decoder.decoder import DbcError, Decoder, DecodeStats
from can_log_decoder.output import plot_signals, write_csv
from can_log_decoder.reader import LogFormatError, read_frames


class UsageError(Exception):
    """The arguments do not make sense together."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="can-log-decoder",
        description="Decode CAN bus logs into readable signals using a DBC file.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    decode = commands.add_parser("decode", help="write all decoded signals to a CSV file")
    plot = commands.add_parser("plot", help="draw selected signals over time")
    for command in (decode, plot):
        command.add_argument("log", type=Path, help="log file: candump (.log) or Vector (.asc)")
        command.add_argument("--dbc", type=Path, required=True, help="DBC file of the CAN bus")
        command.add_argument("-o", "--output", type=Path, required=True, help="file to write")
    plot.add_argument("-s", "--signals", nargs="+", required=True, help="signal names to draw")
    return parser


def format_stats(stats: DecodeStats) -> str:
    lines = [f"Frames: {stats.total} total, {stats.decoded} decoded, {stats.skipped} skipped"]
    if stats.unknown_ids:
        ids = ", ".join(f"0x{i:X} ({n}x)" for i, n in stats.unknown_ids.most_common(10))
        lines.append(f"Not in DBC: {stats.unknown_ids.total()} frames, most frequent: {ids}")
    if stats.failed:
        names = ", ".join(f"{name} ({n}x)" for name, n in stats.failed.most_common(10))
        lines.append(f"Could not be decoded: {stats.failed.total()} frames: {names}")
    return "\n".join(lines)


def run(args: argparse.Namespace) -> int:
    if args.output.resolve() in (args.log.resolve(), args.dbc.resolve()):
        raise UsageError("the output file would overwrite an input file")

    decoder = Decoder.from_dbc(args.dbc)
    values = decoder.decode(read_frames(args.log))

    if args.command == "decode":
        with open(args.output, "w", encoding="utf-8", newline="") as file:
            rows = write_csv(values, file)
        print(f"Wrote {rows} signal values to {args.output}")
        print(format_stats(decoder.stats))
        return 0

    missing = plot_signals(values, args.signals, args.output)
    print(format_stats(decoder.stats))
    if missing:
        print(f"error: signals not found in the log: {', '.join(missing)}", file=sys.stderr)
    if len(missing) < len(set(args.signals)):
        print(f"Wrote plot to {args.output}")
    return 1 if missing else 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except (OSError, UsageError, LogFormatError, DbcError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

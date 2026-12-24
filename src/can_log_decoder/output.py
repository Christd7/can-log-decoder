"""Write decoded signals as CSV or as a plot."""

import csv
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import TextIO

from can_log_decoder.decoder import SignalValue

CSV_HEADER = ["timestamp", "can_id", "message", "signal", "value", "unit", "label"]


def write_csv(values: Iterable[SignalValue], file: TextIO) -> int:
    """Write one row per signal value and return the number of rows."""
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(CSV_HEADER)
    rows = 0
    for v in values:
        # 10 digits hide float noise such as 14.200000000000001.
        value = f"{v.value:.10g}"
        writer.writerow(
            [f"{v.timestamp:.6f}", f"0x{v.can_id:X}", v.message, v.signal, value, v.unit, v.label]
        )
        rows += 1
    return rows


def plot_signals(values: Iterable[SignalValue], names: Sequence[str], path: Path) -> list[str]:
    """Draw one panel per signal over a shared time axis.

    Returns the requested names that never appeared in the log. If none of them
    appeared, no file is written.
    """
    # Imported here because matplotlib is slow to load and "decode" does not need it.
    from matplotlib.figure import Figure

    series: dict[str, tuple[list[float], list[float]]] = {name: ([], []) for name in names}
    units: dict[str, str] = {}
    start: float | None = None
    for v in values:
        if start is None:
            start = v.timestamp
        if v.signal in series:
            times, numbers = series[v.signal]
            times.append(v.timestamp - start)
            numbers.append(v.value)
            units[v.signal] = v.unit

    found = [name for name in series if name in units]
    if found:
        figure = Figure(figsize=(9, 1 + 1.8 * len(found)), layout="constrained")
        panels = figure.subplots(len(found), 1, sharex=True, squeeze=False)[:, 0]
        for panel, name in zip(panels, found, strict=True):
            times, numbers = series[name]
            # A CAN signal keeps its value until the next frame arrives, hence steps.
            panel.step(times, numbers, where="post", linewidth=2, color="#2a78d6")
            title = f"{name} [{units[name]}]" if units[name] else name
            panel.set_title(title, loc="left", fontsize=10)
            panel.grid(color="#e4e4e0", linewidth=0.8)
            panel.spines[["top", "right"]].set_visible(False)
        panels[-1].set_xlabel("Time since first decoded frame [s]")
        figure.savefig(path, dpi=150)

    return [name for name in series if name not in units]

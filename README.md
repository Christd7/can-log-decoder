# CAN Log Decoder

[![CI](https://github.com/Christd7/can-log-decoder/actions/workflows/ci.yml/badge.svg)](https://github.com/Christd7/can-log-decoder/actions/workflows/ci.yml)

A small command line tool that turns raw CAN bus logs into readable signals, using a DBC file.

**Problem.** A CAN log only contains IDs and bytes. `100#E02E827D00000000` says nothing about the
engine unless you know which bits belong to which signal.

**Solution.** The tool reads a log (candump or Vector ASC), looks up every frame in the DBC file
and writes the physical values to a CSV file or a plot.

**Result.** The same frame becomes:

| message | signal | value | unit |
|---|---|---|---|
| EngineData | EngineSpeed | 3000 | rpm |
| EngineData | CoolantTemp | 90 | degC |
| EngineData | ThrottlePosition | 50 | % |

![Vehicle speed, engine speed and gear of the simulated demo drive](docs/demo.png)

*Plot of the included demo log. The drive is simulated and the DBC file is fictional.*

## How to run

Python 3.11 or newer is required.

```
git clone https://github.com/Christd7/can-log-decoder.git
cd can-log-decoder
pip install .
```

Decode a log to CSV:

```
can-log-decoder decode examples/demo.log --dbc examples/demo.dbc -o demo.csv
```

```
Wrote 3360 signal values to demo.csv
Frames: 1442 total, 1380 decoded, 1 skipped
Not in DBC: 60 frames, most frequent: 0x7A0 (60x)
Could not be decoded: 1 frames: EngineData (1x)
```

Plot some signals:

```
can-log-decoder plot examples/demo.log --dbc examples/demo.dbc -s VehicleSpeed EngineSpeed CurrentGear -o demo.png
```

### With Docker

```
docker build -t can-log-decoder .
docker run --rm -v "${PWD}:/data" can-log-decoder decode examples/demo.log --dbc examples/demo.dbc -o demo.csv
```

On Linux, add `--user "$(id -u):$(id -g)"` after `--rm` so that the container may write to your folder.

## Design decisions

- **No silent data loss.** Unknown IDs, frames that are too short and error frames do not stop the
  tool. They are counted and shown in the summary.
- **11-bit and 29-bit IDs are kept apart.** `0x100` as a standard ID and `0x100` as an extended ID
  are different messages.
- **Streaming.** `decode` handles one frame at a time, so memory use does not grow with the log.
- **One CSV row per signal value.** Messages arrive at different rates, so a table with one column
  per signal would be mostly empty.

## Development

```
pip install -e ".[dev]"
pytest
ruff check .
mypy
```

GitHub Actions runs these checks on Python 3.11, 3.12 and 3.13, builds the Docker image and decodes
the demo log inside the container. The expected values in `tests/test_decoder.py` are calculated by
hand from the bit layout. `examples/generate_demo_log.py` creates the demo logs.

## Limits

- One DBC file per run, so a log with several buses needs one run per bus.
- Reassembly of multi-frame messages (ISO-TP, as used by UDS diagnostics) is not included.
- Tested with simulated data only, not with a log from a real vehicle.

## How this project was made

Developed with AI assistance: the code, tests and documentation were written with Claude (Anthropic).

## License

[MIT](LICENSE)

from pathlib import Path

import pytest

from can_log_decoder.decoder import Decoder

EXAMPLES = Path(__file__).parent.parent / "examples"


@pytest.fixture
def examples() -> Path:
    return EXAMPLES


@pytest.fixture
def decoder() -> Decoder:
    return Decoder.from_dbc(EXAMPLES / "demo.dbc")

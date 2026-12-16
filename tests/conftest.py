from __future__ import annotations

from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest

import tickforge as tf

DATA = Path(__file__).resolve().parents[1] / "data"
REAL_DATE = "07302019"


@pytest.fixture(scope="session")
def synth_events() -> npt.NDArray[np.void]:
    return tf.SyntheticMarket(horizon_s=600.0, seed=7).generate()


@pytest.fixture(scope="session")
def synth_tape(synth_events: npt.NDArray[np.void]) -> npt.NDArray[np.void]:
    _, tape = tf.replay(synth_events)
    return tape


def real_events(symbol: str, date: str = REAL_DATE) -> npt.NDArray[np.void]:
    path = DATA / f"{date}_{symbol}.tfev"
    if not path.exists():
        pytest.skip(f"{path.name} not present (run `make data`)")
    return tf.read_events(path)

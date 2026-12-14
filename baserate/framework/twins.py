"""baserate.framework.twins — random-entry twins: the strategy's rules with the entries replaced by dice.

A twin shares everything with the strategy — instrument, window, exits, stops, holding limit, sizing, costs and
the cash yield on flat bars. Only the entries differ: on each bar it is flat, a twin enters with probability
``p`` (and goes long with probability ``p_long``). This is Episode 0's mechanism ("rolls a die").

``p`` is calibrated from the strategy's own run — entries divided by the bars it was flat — so twins average
the strategy's trade count. Exact per-twin matching is not possible when exits depend on the price path without
truncating or rejection-sampling, which would distort holding time; the twin trade-count spread is reported
next to the strategy's instead.

Random numbers come from one ``numpy.random.default_rng(seed)`` stream, drawn once per bar for every twin
(Episode 0's order), plus one extra draw per bar for direction only when the strategy can go short.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Calibration:
    p: float          # entry probability per flat bar
    p_long: float     # share of entries that are long
    strategy_entries: int
    strategy_flat_bars: int


def calibrate(entries: int, flat_bars: int, n_long: int) -> Calibration:
    if entries == 0:
        raise ValueError("the strategy never entered; there is nothing to compare its twins against")
    return Calibration(p=entries / flat_bars, p_long=n_long / entries,
                       strategy_entries=int(entries), strategy_flat_bars=int(flat_bars))


class TwinEntries:
    """Entry function for the engine: dice-roll entries for ``n`` twins from one seeded stream."""

    def __init__(self, n: int, p: float, p_long: float = 1.0, seed: int = 20261213,
                 rng: np.random.Generator | None = None):
        self.n, self.p, self.p_long = n, p, p_long
        self.rng = rng if rng is not None else np.random.default_rng(seed)

    def __call__(self, t: int, flat: np.ndarray) -> np.ndarray:
        go = self.rng.random(self.n) < self.p
        if self.p_long >= 1.0:
            return go.astype(np.int8)
        side = np.where(self.rng.random(self.n) < self.p_long, 1, -1).astype(np.int8)
        return np.where(go, side, 0).astype(np.int8)


class SignalEntries:
    """Entry function for the engine from a precomputed signal array (+1/-1/0 per bar)."""

    def __init__(self, signal: np.ndarray):
        self.signal = np.asarray(signal, np.int8)

    def __call__(self, t: int, flat: np.ndarray) -> np.ndarray:
        return np.full(flat.shape, self.signal[t], np.int8)


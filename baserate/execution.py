"""baserate.execution — a deliberately pessimistic trading-cost model.

Most public backtests report gross returns, or charge a flat commission and call it done. That is how a
strategy with no edge shows a profit: the edge being claimed is often smaller than the spread being
ignored.

This model is **first-principles, not fitted**:

    slippage_bps = half_spread(liquidity) + K · sigma · sqrt(participation)

- `half_spread` is bucketed by dollar volume, at the pessimistic end of published effective-spread
  estimates. Liquidity lives here.
- The impact term is the standard square-root law. Because `sigma` is *in the formula*, the model is
  volatility-conditional by construction — a stressed day costs more with no regime calibration needed.
- `K = 1.0` is the conservative end of the literature's 0.3-1.0 range.

Erring pessimistic is the right direction: understating an edge is safe, overstating one greenlights
strategies that die with real money.

Limits, stated: the spread buckets are literature estimates rather than measured quotes, and the
small-cap and stressed-regime ends rest on the functional form rather than on observed fills.
"""
from __future__ import annotations

from typing import Optional

# (minimum dollar-volume per day, one-side half-spread in bps) — first matching floor wins
SPREAD_BUCKETS = [
    (200e6, 1.5),     # mega-liquid (SPY, QQQ, ES/NQ)
    (50e6, 3.0),
    (10e6, 6.0),
    (2e6, 12.0),
    (0.0, 25.0),      # micro-cap
]
IMPACT_K = 1.0
DEFAULT_PARTICIPATION = 0.01          # order value / ADV when the caller can't supply size
MAX_PARTICIPATION = 1.0               # you cannot trade more than a day's volume at the close


def half_spread_bps(dollar_volume: Optional[float]) -> float:
    if not dollar_volume or dollar_volume <= 0:
        return SPREAD_BUCKETS[-2][1]              # unknown liquidity -> small-cap prudence
    for floor, bps in SPREAD_BUCKETS:
        if dollar_volume >= floor:
            return bps
    return SPREAD_BUCKETS[-1][1]


def slippage_bps(price: float, dollar_volume: Optional[float] = None,
                 daily_range: Optional[float] = None,
                 participation: Optional[float] = None) -> float:
    """One-side slippage in basis points.

    daily_range — high minus low, in price units; used as a conservative volatility proxy
                  (intraday range overstates close-to-close vol, which biases cost UP).
    """
    spread = half_spread_bps(dollar_volume)
    sigma = (daily_range / price) if (daily_range and price) else 0.0
    part = DEFAULT_PARTICIPATION if participation is None else max(0.0, participation)
    part = min(part, MAX_PARTICIPATION)
    return spread + 1e4 * IMPACT_K * sigma * (part ** 0.5)


def fill_price(close: float, side: str, dollar_volume: Optional[float] = None,
               daily_range: Optional[float] = None,
               participation: Optional[float] = None) -> float:
    """Market-on-close fill: buys pay up, sells receive less. Always derived from `close`."""
    direction = 1.0 if side == "buy" else -1.0
    slip = slippage_bps(close, dollar_volume, daily_range, participation)
    return float(close) * (1.0 + direction * slip / 1e4)


ROUND_TRIP_BPS_INDEX = 3.0
"""All-in round-trip cost for an index ETF or front-month index future, in bps.

Used where a full per-fill model would be noise: 1.5 bps each side. Retail futures commissions on
ES/NQ land around $4-5 per round turn, which on a ~$100k+ notional contract is well under a basis
point, so the spread dominates.
"""

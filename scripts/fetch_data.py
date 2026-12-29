"""Download and cache everything the episodes need. Run once; after that you can work offline.

    python scripts/fetch_data.py            # fill any gaps in the cache
    python scripts/fetch_data.py --refresh  # re-download from scratch

Caching matters for more than speed: it pins the data, so a vendor silently revising a price can't
change your results between runs.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from baserate import data                                            # noqa: E402
from baserate.framework.sources import fred                           # noqa: E402

TICKERS = ["SPY", "VOO", "QQQ", "^IRX",     # ^IRX: 13-week T-bill, the cash yield Episode 0 uses
           "IWM", "TLT", "GLD", "KO", "PEP", "GDX",   # Episode 1's other markets and pairs
           "EFA", "EWJ", "^GSPC",                     # Episode 2: markets abroad, and the index back to 1928
           "TQQQ", "SSO", "^NDX"]                     # Episode 4: the 3x and 2x funds, and the Nasdaq 100 back to 1985
FRED_MONTHLY = ["TB3MS", "M1329AUSM193NNBR"]           # Episode 2: T-bill rates before 1981
START, END = "1993-01-01", None


def main() -> None:
    ap = argparse.ArgumentParser(description="Cache market data for the BaseRateHQ episodes.")
    ap.add_argument("--refresh", action="store_true", help="re-download even if cached")
    ap.add_argument("--tickers", nargs="*", default=TICKERS)
    args = ap.parse_args()

    print(f"Fetching {', '.join(args.tickers)} (split- and dividend-adjusted daily) ...")
    px = data.fetch(args.tickers, start=START, end=END, refresh=args.refresh)
    for t, df in px.items():
        print(f"  {t:<6} {df.index.min().date()} -> {df.index.max().date()}   {len(df):,} sessions")

    idx = next(iter(px.values())).index
    rf = data.risk_free_daily(idx, refresh=args.refresh)
    print(f"  {'DGS3MO':<6} 3-month Treasury from FRED, {len(rf):,} aligned days "
          f"(latest {rf.iloc[-1] * 252 * 100:.2f}% annualised)")
    for sid in FRED_MONTHLY:
        s = fred.series(sid, refresh=args.refresh)
        print(f"  {sid}: {s.index.min().date()} -> {s.index.max().date()}")
    print(f"\nCached to {data.CACHE_DIR}. You can now run the episodes offline.")


if __name__ == "__main__":
    main()

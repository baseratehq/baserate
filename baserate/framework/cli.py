"""Command line: ``python -m baserate.framework <command>``.

    python -m baserate.framework list                       the episodes this checkout can run
    python -m baserate.framework run ep00 verdict --charts  run an episode (arguments go to its script)
    python -m baserate.framework run ep00 --help            that episode's own options

Each episode lives in ``episodes/<id>_<name>/<id>.py`` with a ``main(argv)``; the CLI finds it and hands the
remaining arguments over, so an episode's script and ``run`` behave identically.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EPISODES = ROOT / "episodes"


def episodes() -> dict[str, Path]:
    found = {}
    for d in sorted(EPISODES.glob("ep*_*")):
        ep_id = d.name.split("_", 1)[0]
        script = d / f"{ep_id}.py"
        if script.is_file():
            found[ep_id] = script
    return found


def _load(script: Path):
    sys.path.insert(0, str(script.parent))
    spec = importlib.util.spec_from_file_location(script.stem, script)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod                 # so worker processes can find the episode's functions
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m baserate.framework", description="BaseRateHQ backtest framework")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list runnable episodes")
    r = sub.add_parser("run", help="run an episode; remaining arguments go to its script")
    r.add_argument("episode", help="episode id, e.g. ep00")
    r.add_argument("args", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)

    eps = episodes()
    if a.cmd == "list":
        for k, p in eps.items():
            print(f"{k}  {p.relative_to(ROOT)}")
        return 0
    if a.episode not in eps:
        ap.error(f"unknown episode {a.episode!r}; known: {', '.join(eps) or 'none'}")
    mod = _load(eps[a.episode])
    return mod.main(a.args) or 0

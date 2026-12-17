"""Collect each round 4 rule from results/round4/*_fit.json into frozen.json, committed before the test."""

from __future__ import annotations

import json

from r3common import save
from r4common import OUT4
from r4ideas import IDEAS


def main() -> None:
    frozen = {}
    for name, (grid, _, _) in IDEAS.items():
        fz = json.loads((OUT4 / f"{name}_fit.json").read_text())["frozen"]
        if fz is None:
            continue
        params = list(grid[0])
        frozen[name] = {**{k: fz[k] for k in params}, "params": params, "beta": fz["beta"], "fit_sharpe": fz["sharpe"]}
    save(OUT4 / "frozen.json", frozen)
    print(json.dumps(frozen, indent=1))


if __name__ == "__main__":
    main()

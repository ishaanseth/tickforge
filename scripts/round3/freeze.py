"""Collect each idea's chosen rule from results/round3/*_fit.json into frozen.json, to be committed before the test."""

from __future__ import annotations

import json

from ideas import IDEAS
from r3common import OUT, save


def main() -> None:
    frozen = {}
    for name, (grid, _, _) in IDEAS.items():
        fit = json.loads((OUT / f"{name}_fit.json").read_text())
        fz = fit["frozen"]
        if fz is None:
            continue
        params = list(grid[0])
        frozen[name] = {**{k: fz[k] for k in params}, "params": params, "beta": fz["beta"], "fit_sharpe": fz["sharpe"]}
    save(OUT / "frozen.json", frozen)
    print(json.dumps(frozen, indent=1))


if __name__ == "__main__":
    main()

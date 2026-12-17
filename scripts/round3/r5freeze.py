"""Collect each round 5 rule from results/round5/*_fit.json into frozen.json, committed before the test."""

from __future__ import annotations

import json

from r3common import save
from r5common import OUT5
from r5ideas import IDEAS


def main() -> None:
    frozen = {}
    for name, idea in IDEAS.items():
        fz = json.loads((OUT5 / f"{name}_fit.json").read_text())["frozen"]
        if fz is None:
            continue
        params = list(idea.grid[0])
        frozen[name] = {**{k: fz[k] for k in params}, "params": params, "beta": fz["beta"], "fit_sharpe": fz["sharpe"]}
    save(OUT5 / "frozen.json", frozen)
    print(json.dumps(frozen, indent=1))


if __name__ == "__main__":
    main()

"""Crypto round C8: C6's two books with the fit from October 2018 (docs/crypto/C8_plan.md)."""

from __future__ import annotations

import sys

import c1
import c6
import c7

C8_FIT = (20181001, 20201231)


def main(stage: str) -> None:
    c6.FIT = C8_FIT  # the books and the data check read the fit window from c6
    c7.OUT = c1.ROOT / "results" / "crypto" / "C8"
    c7.CRYPTO_N = 21
    c7.run(stage)


if __name__ == "__main__":
    main(sys.argv[1])

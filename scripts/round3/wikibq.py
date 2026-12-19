"""Daily Wikipedia page views for round 96 from Google BigQuery's public copy of Wikimedia's page-view dumps (CC0).

`titles` writes the article titles of results/round96/title_map.json for a table `wiki.titles` in your own project;
`sql YEAR` prints the query for one year, whose result (title, then `yyyymmdd:views` pairs) is saved as
data/wiki/pageviews_YEAR.tsv. One year of desktop and mobile English views scans about 0.8 TB (about $5 on demand),
so run a dry run first and set a maximum bytes billed. The tables are partitioned by day and clustered by wiki and
title, and a filter on `datehour` is required.

Usage: python wikibq.py titles | sql YEAR
"""

from __future__ import annotations

import json
import sys

from r3common import ROOT

FIRST = "2016-04-01"


def titles() -> list[str]:
    tmap: dict[str, list[str]] = json.loads((ROOT / "results" / "round96" / "title_map.json").read_text())
    return sorted({t for ts in tmap.values() for t in ts})


def sql(year: int, project: str = "YOUR_PROJECT") -> str:
    lo = FIRST if year == 2016 else f"{year}-01-01"
    # The year and project are typed by the person running it, never read from data.
    return (
        "SELECT title, STRING_AGG(CONCAT(FORMAT_DATE('%Y%m%d', d), ':', CAST(v AS STRING)), ',' ORDER BY d) AS s "  # noqa: S608
        "FROM (SELECT DATE(datehour) d, title, SUM(views) v "
        f"FROM `bigquery-public-data.wikipedia.pageviews_{year}` "
        f"WHERE datehour >= TIMESTAMP('{lo}') AND datehour < TIMESTAMP('{year + 1}-01-01') "
        f"AND wiki IN ('en','en.m') AND title IN (SELECT title FROM `{project}.wiki.titles`) "
        "GROUP BY d, title) GROUP BY title"
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["titles"]:
        print("\n".join(titles()))
    elif sys.argv[1:2] == ["sql"]:
        print(sql(int(sys.argv[2])))
    else:
        raise SystemExit(__doc__)

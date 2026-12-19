"""Company news for round 97 from GDELT's Global Knowledge Graph in Google BigQuery. Data: the GDELT Project.

`sql FROM TO` prints the query for publication days FROM (inclusive) to TO (exclusive), as yyyy-mm-dd; its result (a
matched name, then `yyyymmdd:articles:tone` triples) is saved as data/gdelt97/gkg_PART.tsv. It needs a table
`wiki.titles` of round 96's article titles in your own project (`python wikibq.py titles`). A year scans about 40 GB
of `gdelt-bq.gdeltv2.gkg_partitioned`, which is partitioned by day; run a dry run first.

Usage: python gdeltbq.py sql FROM TO
"""

from __future__ import annotations

import sys

STOP = "the|and|of|ltd|limited|co|company|corporation|corp|pvt|inc|india|indian"


def sql(lo: str, hi: str, project: str = "YOUR_PROJECT") -> str:
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
    )
    # The dates and project are typed by the person running it, never read from data.
    return k + (  # noqa: S608
        "WITH names AS (SELECT DISTINCT k(REGEXP_REPLACE(title, r'_\\((company|India)\\)$', '')) AS nm "  # noqa: S608
        f"FROM `{project}.wiki.titles`),\n"
        "g AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, "
        "SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone, k(REGEXP_REPLACE(o, r',\\d+$', '')) AS org "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned`, UNNEST(SPLIT(V2Organizations, ';')) AS o "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL),\n"
        "daily AS (SELECT nm, d, COUNT(*) AS c, AVG(tone) AS t FROM (SELECT DISTINCT id, d, tone, org FROM g) "
        "JOIN names ON org = nm WHERE LENGTH(nm) >= 5 GROUP BY nm, d)\n"
        "SELECT nm, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING), ':', FORMAT('%.2f', t)), ',' "
        "ORDER BY d) AS s FROM daily GROUP BY nm"
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["sql"] and len(sys.argv) == 4:
        print(sql(sys.argv[2], sys.argv[3]))
    else:
        raise SystemExit(__doc__)

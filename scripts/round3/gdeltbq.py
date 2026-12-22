"""Company news for round 97 from GDELT's Global Knowledge Graph in Google BigQuery. Data: the GDELT Project.

`sql FROM TO` prints the query for publication days FROM (inclusive) to TO (exclusive), as yyyy-mm-dd; its result (a
matched name, then `yyyymmdd:articles:tone` triples) is saved as data/gdelt97/gkg_PART.tsv. It needs a table
`wiki.titles` of round 96's article titles in your own project (`python wikibq.py titles`). A year scans about 40 GB
of `gdelt-bq.gdeltv2.gkg_partitioned`, which is partitioned by day; run a dry run first.

`pairs FROM TO` prints round 104's query: for each pair of round 97's symbols and each month, the articles naming
both (`yyyymm:articles` pairs), saved as data/gdelt104/pairs.tsv. It reads round 97's name list and
needs no table of your own.

`ratings FROM TO` prints round 110's query: for each of round 97's symbols and each day, the articles naming the
company and a rating agency, with their mean tone (`yyyymmdd:articles:tone` triples), saved as
data/gdelt110/ratings.tsv.

`enforce FROM TO` prints round 111's query: for each of round 97's symbols and each day, the articles naming the
company and how many of them also name a regulator or investigator (`yyyymmdd:articles:with` triples), saved as
data/gdelt111/enforce.tsv.

`corporate FROM TO` prints round 120's query: for each of round 97's symbols and each day, the articles naming the
company whose web address reads as promoter buying, a buyback, or promoter selling or pledging
(`yyyymmdd:buying:buyback:selling` quadruples), saved as data/gdelt120/corporate.tsv. The 2021 to 2026 pull, made
after the fit froze promoter selling alone, added `WHERE ps` to its `daily` step and is saved as corporate_test.tsv.

`orders FROM TO` prints round 127's query: for each of round 97's symbols and each day, the articles naming the company
whose web address reads as an order or contract win (`yyyymmdd:articles` pairs), saved as data/gdelt127/orders.tsv.

`brokers FROM TO` prints round 128's query: for each of round 97's symbols and each day, the articles naming the
company whose web address reads as a broker's upgrade or downgrade (`yyyymmdd:upgrades:downgrades` triples), saved as
data/gdelt128/brokers.tsv.

`epu FROM TO` prints round 165's query: for each UTC publication day, the articles whose locations include India and
how many carry EPU economy, policy and uncertainty themes together (`d`, `n`, `epu`), saved as
data/gdelt165/epu.tsv.

`corpact FROM TO` prints round 130's query: for each of round 97's symbols and each day, the articles naming the
company whose web address reads as a bonus issue or stock split (`yyyymmdd:articles` pairs), saved as
data/gdelt130/corpact.tsv.

`results FROM TO` prints round 144's query: for each of round 97's symbols and each day, the articles naming the
company whose web address reads as quarterly-results news, with their mean tone (`yyyymmdd:articles:tone` triples),
saved as data/gdelt144/results.tsv.

Usage: python gdeltbq.py sql FROM TO | pairs FROM TO | ratings FROM TO | enforce FROM TO | corporate FROM TO
       | orders FROM TO | brokers FROM TO | corpact FROM TO | raises FROM TO | exits FROM TO | capex FROM TO
       | capex_flags FROM TO DAYS
       | results FROM TO | results_market FROM TO DAYS
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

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


def pairs(lo: str, hi: str) -> str:
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "g AS (SELECT DISTINCT GKGRECORDID AS id, DIV(DATE, 100000000) AS ym, "
        "k(REGEXP_REPLACE(o, r',\\d+$', '')) AS org "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned`, UNNEST(SPLIT(V2Organizations, ';')) AS o "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL),\n"
        "m AS (SELECT DISTINCT id, ym, s FROM g JOIN names ON org = nm)\n"
        "SELECT s1, s2, STRING_AGG(CONCAT(CAST(ym AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY ym) AS s "
        "FROM (SELECT a.s AS s1, b.s AS s2, a.ym AS ym, COUNT(*) AS c FROM m a JOIN m b ON a.id = b.id AND a.s < b.s "
        "GROUP BY s1, s2, ym) GROUP BY s1, s2 HAVING SUM(c) >= 3"
    )


AGENCIES = r"^(crisil|icra|care ratings|credit analysis research|india ratings|fitch|moody|standard poor)"


def ratings(lo: str, hi: str) -> str:
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "g AS (SELECT DISTINCT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, "
        "SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone, "
        "k(REGEXP_REPLACE(o, r',\\d+$', '')) AS org "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned`, UNNEST(SPLIT(V2Organizations, ';')) AS o "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL),\n"
        f"rated AS (SELECT DISTINCT id FROM g WHERE REGEXP_CONTAINS(org, r'{AGENCIES}')),\n"
        "m AS (SELECT DISTINCT g.id, d, tone, s FROM g JOIN rated USING (id) JOIN names ON org = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c, AVG(tone) AS t FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING), ':', FORMAT('%.2f', t)), ',' "
        "ORDER BY d) AS days FROM daily GROUP BY s"
    )


ENFORCERS = (
    r"^(securities exchange board|sebi|enforcement directorate|central bureau investigation|serious fraud investigation"
    r"|income tax department|competition commission|reserve bank|national company law)"
)


def enforce(lo: str, hi: str) -> str:
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "g AS (SELECT DISTINCT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, "
        "k(REGEXP_REPLACE(o, r',\\d+$', '')) AS org "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned`, UNNEST(SPLIT(V2Organizations, ';')) AS o "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL),\n"
        f"hit AS (SELECT DISTINCT id FROM g WHERE REGEXP_CONTAINS(org, r'{ENFORCERS}')),\n"
        "m AS (SELECT DISTINCT g.id, d, s, hit.id IS NOT NULL AS e FROM g JOIN names ON org = nm "
        "LEFT JOIN hit ON g.id = hit.id),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c, COUNTIF(e) AS ce FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING), ':', CAST(ce AS STRING)), ',' "
        "ORDER BY d) AS days FROM daily GROUP BY s"
    )


BUYW = (
    r"buy|buys|buying|bought|hike|hikes|hiked|raise|raises|raised|increase|increases|increased|ups|acquire"
    r"|acquires|acquired|creeping|purchase|purchases|purchased|adds"
)
SELLW = (
    r"sell|sells|selling|sold|offload|offloads|offloaded|trim|trims|trimmed|cut|cuts|pare|pares|pared|dilute"
    r"|dilutes|diluted|ofs|exit|exits|reduce|reduces|reduced|divest|divests|divestment|offer for sale|stake sale"
)
PLEDGEW = r"pledge|pledges|pledged|pledging"
RELEASEW = (
    r"release|releases|released|revoke|revokes|revoked|reduce|reduces|reduced|cut|cuts|free|frees|freed"
    r"|lower|lowers|lowered"
)


def corporate(lo: str, hi: str) -> str:
    """Round 120: per symbol and UTC day, articles whose address reads as promoter buying, buyback, promoter selling."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    promoter = "w(u, 'promoter|promoters')"
    pb = f"{promoter} AND w(u, r'{BUYW}') AND NOT w(u, r'{SELLW}') AND NOT w(u, r'{PLEDGEW}') AND NOT bb"
    ps = f"{promoter} AND (w(u, r'{SELLW}') OR (w(u, r'{PLEDGEW}') AND NOT w(u, r'{RELEASEW}')))"
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'promoter|buy-?back')),\n"
        "b AS (SELECT id, d, orgs, u, REGEXP_CONTAINS(u, r' buy ?back ') AS bb FROM a),\n"
        f"c AS (SELECT id, d, orgs, bb, ({pb}) AS pb, ({ps}) AS ps FROM b),\n"
        "m AS (SELECT DISTINCT c.id, d, s, pb, bb, ps FROM c, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm WHERE pb OR bb OR ps),\n"
        "daily AS (SELECT s, d, COUNTIF(pb) AS npb, COUNTIF(bb) AS nbb, COUNTIF(ps) AS nps FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(npb AS STRING), ':', CAST(nbb AS STRING), ':', "
        "CAST(nps AS STRING)), ',' ORDER BY d) AS days FROM daily GROUP BY s"
    )


ORDERW = r"order|orders|contract|contracts"
WINW = r"bag|bags|bagged|win|wins|won|secure|secures|secured|receive|receives|received|gets|grabs|lands"
NOTW = (
    r"court|sebi|tribunal|nclt|penalty|tax|gst|demand|notice|cancel|cancels|cancelled|terminate|terminates"
    r"|terminated|loses|lost"
)


def orders(lo: str, hi: str) -> str:
    """Round 127: per symbol and UTC day, articles naming the company whose address reads as an order win."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = f"w(u, r'{ORDERW}') AND w(u, r'{WINW}') AND NOT w(u, r'{NOTW}')"
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'order|contract')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


UPW = r"upgrade|upgrades|upgraded"
DOWNW = r"downgrade|downgrades|downgraded"
CREDITW = r"credit|debt|bond|bonds|crisil|icra|care|moody|moodys|fitch|sovereign|outlook"


def brokers(lo: str, hi: str) -> str:
    """Round 128: per symbol and UTC day, articles naming the company whose address reads as an upgrade or downgrade."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'grade')),\n"
        f"b AS (SELECT id, d, orgs, w(u, r'{UPW}') AS up, w(u, r'{DOWNW}') AS dn FROM a "
        f"WHERE NOT w(u, r'{CREDITW}')),\n"
        "c AS (SELECT * FROM b WHERE up != dn),\n"
        "m AS (SELECT DISTINCT c.id, d, s, up FROM c, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNTIF(up) AS nu, COUNTIF(NOT up) AS nd FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(nu AS STRING), ':', CAST(nd AS STRING)), ',' "
        "ORDER BY d) AS days FROM daily GROUP BY s"
    )


BONUSW = r"issue|issues|share|shares|ratio|record"
SPLITW = r"stock|share|shares|face|value"
CANOTW = r"salary|employee|employees|staff|diwali|demerger|court|sebi|penalty"


def corpact(lo: str, hi: str) -> str:
    """Round 130: per symbol and UTC day, articles naming the company whose address reads as a bonus issue or split."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        f"((w(u, 'bonus') AND w(u, r'{BONUSW}')) OR (w(u, 'split|splits') AND w(u, r'{SPLITW}'))) "
        f"AND NOT w(u, r'{CANOTW}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'bonus|split')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


RESULTW = r"result|results|profit|profits|earnings|revenue|quarterly"
PERIODW = r"q1|q2|q3|q4|quarter|quarterly|fy|standalone|consolidated|yoy"


def results(lo: str, hi: str) -> str:
    """Round 144: per symbol and UTC day, articles naming the company whose address reads as quarterly-results news,
    with their mean tone."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z0-9]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'result|profit|earning|revenue')),\n"
        f"b AS (SELECT id, d, orgs, tone FROM a WHERE w(u, r'{RESULTW}') AND w(u, r'{PERIODW}') "
        "AND tone IS NOT NULL),\n"
        "m AS (SELECT DISTINCT b.id, d, tone, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c, AVG(tone) AS t FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING), ':', FORMAT('%.2f', t)), ',' "
        "ORDER BY d) AS days FROM daily GROUP BY s"
    )


def epu(lo: str, hi: str) -> str:
    """Round 165: per UTC publication day, the articles whose locations include India, and how many of them carry an
    EPU economy, an EPU policy and an EPU uncertainty theme together (Baker, Bloom and Davis's word lists)."""
    # The dates are typed by the person running it.
    return (
        "SELECT DIV(DATE, 1000000) AS d, COUNT(*) AS n, "  # noqa: S608
        "COUNTIF(REGEXP_CONTAINS(V2Themes, r'(^|;)EPU_ECONOMY') AND REGEXP_CONTAINS(V2Themes, r'(^|;)EPU_POLICY') "
        "AND REGEXP_CONTAINS(V2Themes, r'(^|;)EPU_UNCERTAINTY')) AS epu "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND REGEXP_CONTAINS(V2Locations, r'#IN#') "
        "GROUP BY d ORDER BY d"
    )


RAISEN = r"sebi|penalty|court|bond|bonds|ncd|ncds|debentures|debt"


def raises(lo: str, hi: str) -> str:
    """Round 210: per symbol and UTC day, articles naming the company whose address reads as raising new equity."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        "(w(u, 'qip|qips') OR (w(u, 'rights') AND w(u, 'issue|issues')) "
        "OR (w(u, 'preferential') AND w(u, 'issue|issues|allotment|allot|shares|warrants')) "
        "OR (w(u, 'institutional') AND w(u, 'placement')) "
        "OR (w(u, 'equity') AND w(u, 'raise|raises|raising|dilution'))) "
        f"AND NOT w(u, r'{RAISEN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'qip|rights|preferential|placement|equity')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


EXITN = r"sebi|court|minister|government|rbi|cabinet"


def exits(lo: str, hi: str) -> str:
    """Round 217: per symbol and UTC day, articles naming the company whose address reads as an officer, director
    or auditor leaving."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        "(w(u, 'resign|resigns|resigned|resignation|quits|quit') OR (w(u, 'steps') AND w(u, 'down'))) "
        "AND w(u, 'ceo|md|cfo|chairman|director|directors|auditor|auditors|independent') "
        f"AND NOT w(u, r'{EXITN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'resign|quit|steps')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


CAPEXN = r"sebi|court|penalty|shut|shutdown|closure|fire|strike"


def capex(lo: str, hi: str) -> str:
    """Round 218: per symbol and UTC day, articles naming the company whose address reads as capacity expansion."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        "(w(u, 'capex') OR (w(u, 'capacity') AND w(u, 'expansion|expand|expands|add|adds|addition|increase')) "
        "OR (w(u, 'new') AND w(u, 'plant|plants|factory|facility|unit'))) "
        f"AND NOT w(u, r'{CAPEXN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'capex|capacity|plant|factory|facility|unit')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


DIVN = r"cut|cuts|slash|slashes|skip|skips|omit|tax|ddt|sebi|court"


def divhike(lo: str, hi: str) -> str:
    """Round 241: per symbol and UTC day, articles naming the company whose address reads as a dividend increase."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        "w(u, 'dividend|dividends') AND w(u, 'hike|hikes|hiked|raise|raises|raised|increase|increases|increased|"
        f"special|bumper|highest|doubles|record') AND NOT w(u, r'{DIVN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'dividend')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


ACQN = r"sebi|court|penalty|probe|denies|deny|rumour|rumours|rumor|talent|land|customer|customers"


def acquire(lo: str, hi: str) -> str:
    """Round 243: per symbol and UTC day, articles naming the company whose address reads as an acquisition."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        f"w(u, 'acquire|acquires|acquiring|acquisition|acquisitions|takeover|takeovers|buyout') AND NOT w(u, r'{ACQN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'acquir|acquisition|takeover|buyout')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


DEMN = r"sebi|penalty|probe|denies|deny|rumour|rumours|rumor|calls|call|scraps|scrapped|drops|dropped|shelves|shelved"


def demerge(lo: str, hi: str) -> str:
    """Round 244: per symbol and UTC day, articles naming the company whose address reads as a demerger."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        "w(u, 'demerger|demergers|demerge|demerges|demerged|demerging|spinoff|spinoffs|hive|hives|hiving') "
        f"AND NOT w(u, r'{DEMN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'demerg|spinoff|hive|hiving')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


SPLN = r"employee|employees|staff|salary|salaries|sebi|denies|deny|rumour|rumours|rumor|reverse|consolidation"


def split(lo: str, hi: str) -> str:
    """Round 246: per symbol and UTC day, articles naming the company whose address reads as a split or bonus issue."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        "((w(u, 'split|splits|subdivision') AND w(u, 'stock|share|shares|face|value')) "
        "OR (w(u, 'bonus') AND w(u, 'issue|issues|share|shares|ratio|record'))) "
        f"AND NOT w(u, r'{SPLN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'split|subdivision|bonus')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


INSN = (
    r"denies|deny|rumour|rumours|rumor|avert|averts|averted|avoid|avoids|avoided|no|not|settles|settled|clears|cleared"
)


def insolv(lo: str, hi: str) -> str:
    """Round 245: per symbol and UTC day, articles naming the company whose address reads as a default or insolvency."""
    names = json.loads((Path(__file__).resolve().parents[2] / "results/round97/name_map.json").read_text())["names"]
    rows = ", ".join(f"('{n}', '{s}')" for s, ns in sorted(names.items()) for n in ns if "'" not in n)
    k = (
        "CREATE TEMP FUNCTION k(x STRING) AS (TRIM(REGEXP_REPLACE(REGEXP_REPLACE(CONCAT(' ', "
        f"REGEXP_REPLACE(LOWER(x), r'[^a-z0-9]+', ' '), ' '), r' ({STOP}) ', ' '), r' ({STOP}) ', ' ')));\n"
        "CREATE TEMP FUNCTION w(u STRING, ws STRING) AS (REGEXP_CONTAINS(u, CONCAT(r' (', ws, r') ')));\n"
    )
    hit = (
        "w(u, 'default|defaults|defaulted|defaulter|defaulters|insolvency|bankruptcy|bankrupt|nclt|ibc') "
        f"AND NOT w(u, r'{INSN}')"
    )
    # The names come from the repo's own fixed list and the dates are typed by the person running it.
    return k + (  # noqa: S608
        f"WITH names AS (SELECT nm, s FROM UNNEST([STRUCT<nm STRING, s STRING>{rows}])),\n"  # noqa: S608
        "a AS (SELECT GKGRECORDID AS id, DIV(DATE, 1000000) AS d, V2Organizations AS orgs, "
        "CONCAT(' ', REGEXP_REPLACE(LOWER(DocumentIdentifier), r'[^a-z]+', ' '), ' ') AS u "
        "FROM `gdelt-bq.gdeltv2.gkg_partitioned` "
        f"WHERE _PARTITIONTIME >= TIMESTAMP('{lo}') AND _PARTITIONTIME < TIMESTAMP('{hi}') "
        "AND V2Organizations IS NOT NULL "
        "AND REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'default|insolven|bankrupt|nclt|ibc')),\n"
        f"b AS (SELECT id, d, orgs FROM a WHERE {hit}),\n"
        "m AS (SELECT DISTINCT b.id, d, s FROM b, UNNEST(SPLIT(orgs, ';')) AS o "
        "JOIN names ON k(REGEXP_REPLACE(o, r',\\d+$', '')) = nm),\n"
        "daily AS (SELECT s, d, COUNT(*) AS c FROM m GROUP BY s, d)\n"
        "SELECT s, STRING_AGG(CONCAT(CAST(d AS STRING), ':', CAST(c AS STRING)), ',' ORDER BY d) AS days "
        "FROM daily GROUP BY s"
    )


def results_market(lo: str, hi: str, days: str) -> str:
    """Round 211: round 144's results articles, summed over all symbols on whole UTC days 1 to 90 before each target
    day (comma-separated yyyymmdd): the article count and the sum of tones."""
    q = results(lo, hi)
    tail = q.index("daily AS (")
    if not all(len(x) == 8 and x.isdigit() for x in days.split(",")):
        raise ValueError("days must be yyyymmdd, comma-separated")
    return q[:tail] + (  # noqa: S608
        f"targets AS (SELECT PARSE_DATE('%Y%m%d', x) AS t FROM UNNEST(SPLIT('{days}', ',')) AS x)\n"  # noqa: S608
        "SELECT FORMAT_DATE('%Y%m%d', t) AS t, COUNT(*) AS n, ROUND(SUM(tone), 4) AS s FROM targets JOIN m "
        "ON PARSE_DATE('%Y%m%d', CAST(d AS STRING)) >= DATE_SUB(t, INTERVAL 90 DAY) "
        "AND PARSE_DATE('%Y%m%d', CAST(d AS STRING)) < t GROUP BY t ORDER BY t"
    )


def event_flags(q: str, days: str, wmax: int) -> str:
    """Turn a per-symbol event query (one ending in a `daily` step over `m`) into one row per target day
    (comma-separated yyyymmdd): each symbol with an article on whole UTC days 1 to wmax before it, and the age in
    days of its latest such article. Keeps the result small enough to copy out of BigQuery's console."""
    if not all(len(x) == 8 and x.isdigit() for x in days.split(",")):
        raise ValueError("days must be yyyymmdd, comma-separated")
    tail = q.index("daily AS (")
    age = "DATE_DIFF(t, PARSE_DATE('%Y%m%d', CAST(d AS STRING)), DAY)"
    return q[:tail] + (  # noqa: S608
        f"targets AS (SELECT PARSE_DATE('%Y%m%d', x) AS t FROM UNNEST(SPLIT('{days}', ',')) AS x),\n"  # noqa: S608
        f"f AS (SELECT t, s, MIN({age}) AS age FROM targets JOIN m ON {age} BETWEEN 1 AND {int(wmax)} GROUP BY t, s)\n"
        "SELECT FORMAT_DATE('%Y%m%d', t) AS t, "
        "STRING_AGG(CONCAT(s, ':', CAST(age AS STRING)), ',' ORDER BY s) AS flags "
        "FROM f GROUP BY t ORDER BY t"
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["sql"] and len(sys.argv) == 4:
        print(sql(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["pairs"] and len(sys.argv) == 4:
        print(pairs(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["ratings"] and len(sys.argv) == 4:
        print(ratings(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["enforce"] and len(sys.argv) == 4:
        print(enforce(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["corporate"] and len(sys.argv) == 4:
        print(corporate(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["orders"] and len(sys.argv) == 4:
        print(orders(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["brokers"] and len(sys.argv) == 4:
        print(brokers(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["corpact"] and len(sys.argv) == 4:
        print(corpact(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["results"] and len(sys.argv) == 4:
        print(results(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["raises"] and len(sys.argv) == 4:
        print(raises(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["results_market"] and len(sys.argv) == 5:
        print(results_market(sys.argv[2], sys.argv[3], sys.argv[4]))
    elif sys.argv[1:2] == ["exits"] and len(sys.argv) == 4:
        print(exits(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["capex"] and len(sys.argv) == 4:
        print(capex(sys.argv[2], sys.argv[3]))
    elif sys.argv[1:2] == ["capex_flags"] and len(sys.argv) == 5:
        print(event_flags(capex(sys.argv[2], sys.argv[3]), sys.argv[4], 60))
    elif sys.argv[1:2] == ["divhike_flags"] and len(sys.argv) == 5:
        print(event_flags(divhike(sys.argv[2], sys.argv[3]), sys.argv[4], 120))
    elif sys.argv[1:2] == ["divhike_flags365"] and len(sys.argv) == 5:
        print(event_flags(divhike(sys.argv[2], sys.argv[3]), sys.argv[4], 365))
    elif sys.argv[1:2] == ["acquire_flags365"] and len(sys.argv) == 5:
        print(event_flags(acquire(sys.argv[2], sys.argv[3]), sys.argv[4], 365))
    elif sys.argv[1:2] == ["demerge_flags365"] and len(sys.argv) == 5:
        print(event_flags(demerge(sys.argv[2], sys.argv[3]), sys.argv[4], 365))
    elif sys.argv[1:2] == ["insolv_flags365"] and len(sys.argv) == 5:
        print(event_flags(insolv(sys.argv[2], sys.argv[3]), sys.argv[4], 365))
    elif sys.argv[1:2] == ["split_flags365"] and len(sys.argv) == 5:
        print(event_flags(split(sys.argv[2], sys.argv[3]), sys.argv[4], 365))
    elif sys.argv[1:2] == ["epu"] and len(sys.argv) == 4:
        print(epu(sys.argv[2], sys.argv[3]))
    else:
        raise SystemExit(__doc__)

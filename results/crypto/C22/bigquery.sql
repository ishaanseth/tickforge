-- Crypto round C22: the BigQuery steps as run on 25 December 2026 (project tickforge, dataset wiki).
-- Bytes and dollars are in the shared cost log. Long literal lists are shortened here as <...>.

-- 1. Candidate contracts (3.45 GB scanned): every tokens row whose symbol matches a perpetual's base.
CREATE TABLE `tickforge.wiki.c22_candidates` AS
SELECT LOWER(address) AS address, UPPER(TRIM(symbol)) AS base, name, SAFE_CAST(decimals AS INT64) AS decimals
FROM `bigquery-public-data.crypto_ethereum.tokens`
WHERE UPPER(TRIM(symbol)) IN (<the 928 bases of the Binance USDT perpetuals on disk>);

-- 2. Weekly activity and zero-address mint and burn per candidate, full history (715.5 GB scanned, one pass).
CREATE TABLE `tickforge.wiki.c22_weekly` AS
WITH t AS (
  SELECT tt.token_address AS address, DATE_TRUNC(DATE(tt.block_timestamp), WEEK(MONDAY)) AS wk,
         tt.from_address AS f, tt.to_address AS r, SAFE_CAST(tt.value AS FLOAT64) AS v
  FROM `bigquery-public-data.crypto_ethereum.token_transfers` tt
  JOIN `tickforge.wiki.c22_candidates` c ON tt.token_address = c.address
  WHERE tt.block_timestamp < TIMESTAMP('2026-12-01')
), per_addr AS (
  SELECT address, wk, s.a AS a,
    SUM(IF(s.side = 0 AND s.a = '0x0000000000000000000000000000000000000000', v, 0)) AS m,
    SUM(IF(s.side = 1 AND s.a = '0x0000000000000000000000000000000000000000', v, 0)) AS b,
    COUNTIF(s.side = 0) AS n
  FROM t, UNNEST([STRUCT(f AS a, 0 AS side), STRUCT(r AS a, 1 AS side)]) s
  GROUP BY 1, 2, 3
)
SELECT address, wk, COUNTIF(a != '0x0000000000000000000000000000000000000000') AS active,
  SUM(n) AS n_transfers, SUM(m) AS minted, SUM(b) AS burned
FROM per_addr GROUP BY address, wk;

-- 3. The contract of each base at each week: the most active over the 13 weeks ending that week, used only with
--    at least 2,600 and 3 times the second (plan, mapping rule 4).
CREATE TABLE `tickforge.wiki.c22_map` AS
WITH cand AS (
  SELECT address, base, name, decimals FROM `tickforge.wiki.c22_candidates`
  WHERE decimals IS NOT NULL AND NOT REGEXP_CONTAINS(LOWER(IFNULL(name, '')),
    r'wrapped|bridged|peg|wormhole|\(pos\)|portal|binance|heco|bsc|allbridge|multichain|anyswap|celer')
), grid AS (
  SELECT w.address, DATE_ADD(w.wk, INTERVAL 7 * k DAY) AS wk, SUM(w.active) AS sum13
  FROM `tickforge.wiki.c22_weekly` w JOIN cand USING (address), UNNEST(GENERATE_ARRAY(0, 12)) k
  WHERE w.wk >= '2019-09-01'
  GROUP BY 1, 2
), ranked AS (
  SELECT c.base, g.wk, g.address, g.sum13,
    ROW_NUMBER() OVER (PARTITION BY c.base, g.wk ORDER BY g.sum13 DESC, g.address) AS rk,
    LEAD(g.sum13) OVER (PARTITION BY c.base, g.wk ORDER BY g.sum13 DESC, g.address) AS second13
  FROM grid g JOIN cand c USING (address)
  WHERE g.wk BETWEEN '2020-01-06' AND '2026-11-24'
)
SELECT base, wk, address, sum13, IFNULL(second13, 0) AS second13,
  sum13 >= 2600 AND sum13 >= 3 * IFNULL(second13, 0) AS mapped
FROM ranked WHERE rk = 1;

-- 4. Active addresses of the mapped contract that week and its cumulative net mint to the week's end, in tokens.
CREATE TABLE `tickforge.wiki.c22_series` AS
WITH cum AS (
  SELECT address, wk, active,
    SUM(IFNULL(minted, 0) - IFNULL(burned, 0)) OVER (PARTITION BY address ORDER BY wk) AS net_raw
  FROM `tickforge.wiki.c22_weekly`
  WHERE address IN (SELECT DISTINCT address FROM `tickforge.wiki.c22_map` WHERE mapped)
), m AS (
  SELECT m.base, m.wk, m.address, c.decimals FROM `tickforge.wiki.c22_map` m
  JOIN `tickforge.wiki.c22_candidates` c USING (address) WHERE m.mapped
)
SELECT m.base, m.wk, m.address,
  IFNULL(MAX(IF(c.wk = m.wk, c.active, NULL)), 0) AS active,
  ARRAY_AGG(c.net_raw ORDER BY c.wk DESC LIMIT 1)[OFFSET(0)] / POW(10, m.decimals) AS supply
FROM m JOIN cum c ON c.address = m.address AND c.wk <= m.wk
GROUP BY m.base, m.wk, m.address, m.decimals;

-- 5. c22_life: each base's first and last day with a perpetual close on disk (a literal list built from the panel).
-- 6. The cached pull (amendment 1): weeks from 25 May 2020 within the perpetual's life, excluded bases dropped, and
--    contracts whose first transfer is after the perpetual's first day (or 1 January 2020) dropped.
CREATE TABLE `tickforge.wiki.c22_final` AS
WITH first_tx AS (SELECT address, MIN(wk) AS first_wk FROM `tickforge.wiki.c22_weekly` GROUP BY address),
s AS (
  SELECT s.base, s.address, s.wk, s.active, s.supply,
    LAG(s.supply) OVER (PARTITION BY s.base, s.address ORDER BY s.wk) AS prev
  FROM `tickforge.wiki.c22_series` s JOIN `tickforge.wiki.c22_life` l USING (base) JOIN first_tx f USING (address)
  WHERE s.wk >= '2020-05-25' AND s.wk >= DATE_SUB(l.first_day, INTERVAL 7 DAY) AND s.wk <= l.last_day
    AND f.first_wk <= GREATEST(l.first_day, DATE '2020-01-01')
    AND s.base NOT IN (<the excluded bases of amendment 1>)
)
SELECT base, SUBSTR(address, 35) AS addr8, COUNT(*) AS n,
  STRING_AGG(CONCAT(CAST(DIV(DATE_DIFF(wk, DATE '2020-01-06', DAY), 7) AS STRING), ':', CAST(active AS STRING),
    IF(prev IS NULL OR ABS(supply - prev) > 1e-6 * ABS(prev), CONCAT(':', FORMAT('%.6g', supply)), '')), ';'
    ORDER BY wk) AS ser
FROM s GROUP BY base, address;
-- Pulled as CONCAT(base, '|', addr8, '|', ser), 281 lines, into data/crypto/onchain_c22/series.txt.

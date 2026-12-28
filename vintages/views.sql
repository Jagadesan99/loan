-- mob 1 is the first monthly performance observation after origination.
CREATE VIEW IF NOT EXISTS panel AS
SELECT loan, cohort, month, month - cohort AS mob, dpd,
       CASE WHEN dpd >= 90 THEN '90+'
            WHEN dpd >= 60 THEN '60-89'
            WHEN dpd >= 30 THEN '30-59'
            ELSE '0-29' END AS bucket
FROM snapshots JOIN loans USING (loan);

-- Start from the entire booked population, including loans with no observations.
CREATE VIEW IF NOT EXISTS six_month AS
WITH observed AS (
    SELECT loan, cohort, count(mob) AS n, max(dpd) AS peak
    FROM loans LEFT JOIN panel USING (loan, cohort)
    WHERE mob BETWEEN 1 AND 6 OR mob IS NULL
    GROUP BY loan, cohort
)
SELECT l.cohort, count(*) AS booked,
       count(*) FILTER (WHERE n = 6) AS complete,
       count(*) FILTER (WHERE n = 6 AND peak >= 90) AS ever90,
       round(avg(CASE WHEN n = 6 THEN peak >= 90 END), 5) AS rate
FROM loans l LEFT JOIN observed USING (loan, cohort)
GROUP BY l.cohort;

-- A missing next observation is not a cure. Only adjacent pairs enter roll rates.
CREATE VIEW IF NOT EXISTS rolls AS
WITH counts AS (
    SELECT a.month, a.bucket AS origin, b.bucket AS destination, count(*) AS n
    FROM panel a JOIN panel b ON a.loan = b.loan AND b.month = a.month + 1
    GROUP BY a.month, a.bucket, b.bucket
)
SELECT *, 1.0 * n / sum(n) OVER (PARTITION BY month, origin) AS share
FROM counts;

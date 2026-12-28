-- One result per provider reference after netting signed ledger entries.
WITH books AS (
    SELECT ref, sum(paise) AS expected, count(*) AS entries
    FROM ledger GROUP BY ref
), cash AS (
    SELECT ref, sum(paise) AS paid, count(*) AS transfers
    FROM bank GROUP BY ref
)
SELECT coalesce(b.ref, c.ref) AS ref, b.entries, c.transfers,
       b.expected, c.paid, coalesce(c.paid,0) - coalesce(b.expected,0) AS delta,
       CASE WHEN b.ref IS NULL THEN 'bank_only'
            WHEN c.ref IS NULL AND b.expected = 0 THEN 'fully_reversed'
            WHEN c.ref IS NULL THEN 'ledger_only'
            WHEN c.transfers > 1 THEN 'multiple_transfers'
            WHEN b.expected <> c.paid THEN 'amount_mismatch'
            ELSE 'matched' END AS status
FROM books b FULL OUTER JOIN cash c ON b.ref = c.ref
ORDER BY ref

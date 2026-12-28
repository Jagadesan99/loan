# Six-month delinquency by origination cohort

A loan booked last month cannot have six months of performance. Counting it as current for the missing months would make the latest cohorts look artificially safe.

## Run

Python 3.12 with SQLite 3.39 or newer. No extra packages.

~~~sh
python -m unittest -v
python monitor.py
~~~

The demo creates a fresh in-memory database and exports six_month.csv and rolls.csv. To persist your own feed, call connect("panel.db"), insert one (loan, cohort) per account in loans and pass an iterable of (loan, month, dpd, revision) to ingest. Month is an integer index across years. DPD means days past due. Month 1 after origination is the first performance observation.

## Reading the output

- A seeded simulation books 500 loans each month for 18 months. Missed payments increase delinquency by 30 days. A payment cures all arrears. The assumed chance of missing is 7% when current and 60% otherwise. There are no early closures or charge-offs.
- Of 9,000 loans, 6,500 had complete six-month histories. Of those, 619 reached 90 days past due at least once (9.52%). A subsequent cure does not remove this event. The remaining 2,500 are excluded. Blank rates indicate insufficient observation.
- Within a month and starting bucket, each destination count is divided by loans observed again the very next month. A gap breaks the pair. These transitions measure movement, while the six-month report measures whether an event ever occurred.
- Reports use the latest corrected snapshot. The loader ranks revisions, rejects inconsistent ties against the batch or stored revision, and rolls back the whole batch if a row fails validation. Replaying the final 9,000 rows writes zero rows.

The simulated rate is a check on the pipeline. Real data would need closure states, payment allocation rules and an audit log of historical revisions. Compare booked and complete counts before interpreting any rate.

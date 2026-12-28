# Repayment reconciliation

A bank file can balance to the last paise and still contain two transfers for one reference. This batch job separates money differences from reference-level issues.

## Run the example

Use Python 3.12 with SQLite 3.39 or newer, in a fresh environment.

~~~sh
python -m pip install -r requirements.txt
python -m unittest -v
python reconcile.py
~~~

The script writes synthetic inputs, report.parquet and exceptions.parquet to demo/. To use a different closed settlement window, call reconcile(ledger_path, bank_path). Each Parquet file needs the columns event (string), ref (string), paise (signed int64), in that order. Event identifies a posting within a source. Ref identifies the repayment across both sources. Inputs represent INR only.

## Controls and findings

1. Check schema and nulls, remove identical retries and reject reused event IDs with different payloads.
2. Net signed ledger postings per reference and aggregate bank transfers separately. Joining raw rows would multiply amounts when either side has several postings.
3. A full outer join retains unmatched references. Check unique output keys, both source totals and the signed difference after the join.
4. Send one-sided, mismatched and multi-transfer references to the exceptions file. Leave fully reversed, unpaid references out of the queue.

| Seeded result | References |
|---|---:|
| Matched | 19,200 |
| Fully reversed | 200 |
| Ledger only | 200 |
| Bank only | 1 |
| Wrong amount | 200 |
| Multiple transfers | 200 |

The 20,001 references include 601 for review. All 200 split transfers balanced. A check based only on money differences would miss them. The bank total minus ledger total is -27,326,600 paise after removing 100 repeated events per input.

This in-memory job assumes one closed window, unique settlement references and no fees. Late settlements and cross-window reversals would need a carry-forward table before operational use.

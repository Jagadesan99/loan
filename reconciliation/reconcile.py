"""Reconcile a closed INR settlement window. All amounts are signed integer paise."""
from pathlib import Path
import sqlite3

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

FIELDS = ["event", "ref", "paise"]
SCHEMA = pa.schema([("event", pa.string()), ("ref", pa.string()), ("paise", pa.int64())])
SQL = Path(__file__).with_name("match.sql").read_text()


def read_feed(path):
    table = pq.read_table(path)
    if not table.schema.equals(SCHEMA):
        raise ValueError(f"Expected event, ref and integer paise in {path}")
    frame = table.to_pandas()
    if frame.isna().any().any() or any(frame[k].str.strip().eq("").any() for k in FIELDS[:2]):
        raise ValueError("Missing identifier or amount")
    clean = frame.drop_duplicates()
    if clean.event.duplicated().any():
        raise ValueError("Same event ID has conflicting payloads")
    return clean


def reconcile(ledger, bank):
    left, right = read_feed(ledger), read_feed(bank)
    db = sqlite3.connect(":memory:")
    try:
        for name, frame in [("ledger", left), ("bank", right)]:
            frame.to_sql(name, db, index=False)
        result = pd.read_sql_query(SQL, db, dtype_backend="numpy_nullable")
    finally:
        db.close()
    if len(result) != len(set(left.ref) | set(right.ref)) or not result.ref.is_unique:
        raise RuntimeError("Broken reference grain")
    if (result.expected.sum() != left.paise.sum() or result.paid.sum() != right.paise.sum()
            or result.delta.sum() != right.paise.sum() - left.paise.sum()):
        raise RuntimeError("Control totals did not reconcile")
    return result


def generate(folder, n=20000):
    """Plant reversals, split transfers, missing references and amount errors."""
    ledger, bank = [], []
    for i in range(n):
        ref, amount = f"p{i}", 12000 + (i * 773) % 250000
        ledger.append((f"book{i}", ref, amount))
        if i % 100 == 0:
            ledger.append((f"undo{i}", ref, -amount))
        elif i % 100 == 1:
            continue
        elif i % 100 == 2:
            bank.append((f"part{i}", ref, amount - 100))
            bank.append((f"rest{i}", ref, 100))
        else:
            bank.append((f"cash{i}", ref, amount - (50 if i % 100 == 3 else 0)))
    bank.append(("unlinked", "external", 8000))
    for name, rows in [("ledger", ledger), ("bank", bank)]:
        frame = pd.DataFrame(rows + rows[:100], columns=FIELDS)
        pq.write_table(pa.Table.from_pandas(frame, schema=SCHEMA, preserve_index=False),
                       folder / f"{name}.parquet")


if __name__ == "__main__":
    out = Path("demo")
    out.mkdir(exist_ok=True)
    generate(out)
    result = reconcile(out / "ledger.parquet", out / "bank.parquet")
    issues = result[~result.status.isin(["matched", "fully_reversed"])]
    issues.to_parquet(out / "exceptions.parquet", index=False)
    result.to_parquet(out / "report.parquet", index=False)
    print(result.groupby("status").agg(refs=("ref", "size"), net_paise=("delta", "sum")))
    print("Review", len(issues), "Net difference in paise", result.delta.sum())

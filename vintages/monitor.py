"""Revision-aware monthly snapshots and delinquency reporting in SQLite."""
from pathlib import Path
import csv
import random
import sqlite3


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS loans(loan INTEGER PRIMARY KEY, cohort INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS snapshots(
            loan INTEGER REFERENCES loans NOT NULL, month INTEGER NOT NULL,
            dpd INTEGER NOT NULL CHECK (dpd >= 0), revision INTEGER NOT NULL CHECK (revision > 0),
            PRIMARY KEY(loan, month)
        );
    """)
    db.executescript(Path(__file__).with_name("views.sql").read_text())
    return db


def ingest(db, rows):
    """One transaction per feed. Reject conflicting ties and pre-booking rows."""
    with db:
        db.execute("CREATE TEMP TABLE IF NOT EXISTS batch(loan, month, dpd, revision)")
        db.execute("DELETE FROM batch")
        db.executemany("INSERT INTO batch VALUES (?,?,?,?)", rows)
        invalid = db.execute("""
            SELECT 1 FROM batch b LEFT JOIN loans l USING (loan)
            WHERE l.loan IS NULL OR b.month <= l.cohort OR b.dpd < 0 OR b.revision < 1
               OR typeof(b.month) <> 'integer' OR typeof(b.dpd) <> 'integer'
               OR typeof(b.revision) <> 'integer' OR typeof(b.loan) <> 'integer'
            LIMIT 1
        """).fetchone()
        conflict = db.execute("""
            SELECT 1 FROM (
                SELECT * FROM batch
                UNION ALL
                SELECT s.* FROM snapshots s JOIN
                    (SELECT DISTINCT loan, month FROM batch) b USING (loan, month)
            ) GROUP BY loan, month, revision HAVING min(dpd) <> max(dpd) LIMIT 1
        """).fetchone()
        if invalid or conflict:
            raise ValueError("Invalid observation or conflicting revision")
        return db.execute("""
            INSERT INTO snapshots
            SELECT loan, month, dpd, revision FROM (
                SELECT *, row_number() OVER (
                    PARTITION BY loan, month ORDER BY revision DESC) AS rank
                FROM batch
            ) WHERE rank = 1
            ON CONFLICT(loan, month) DO UPDATE SET
                dpd=excluded.dpd, revision=excluded.revision
            WHERE excluded.revision > snapshots.revision
        """).rowcount


def simulate(db, months=18, size=500):
    rng = random.Random(124)
    with db:
        db.executemany("INSERT INTO loans VALUES (?,?)",
                       ((i, i // size) for i in range(months * size)))
    state = {}
    for month in range(1, months + 1):
        batch = []
        for loan in range(month * size):
            last = state.get(loan, 0)
            miss = .07 if last == 0 else .6
            dpd = last + 30 if rng.random() < miss else 0
            state[loan] = dpd
            batch.append((loan, month, dpd, 1))
        yield batch


def export(db, view, path):
    statements = {"six_month": "SELECT * FROM six_month ORDER BY cohort",
                  "rolls": "SELECT * FROM rolls ORDER BY month, origin, destination"}
    cursor = db.execute(statements[view])
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([c[0] for c in cursor.description])
        writer.writerows(cursor)


if __name__ == "__main__":
    db = connect()
    for batch in simulate(db):
        ingest(db, batch)
    print("Snapshot count", db.execute("SELECT count(*) FROM snapshots").fetchone()[0])
    print("Last batch replay writes", ingest(db, batch))
    for name in ("six_month", "rolls"):
        export(db, name, name + ".csv")
    print("Complete cohorts", db.execute("""
        SELECT sum(complete), sum(ever90), round(1.0*sum(ever90)/sum(complete),4)
        FROM six_month WHERE complete = booked
    """).fetchone())

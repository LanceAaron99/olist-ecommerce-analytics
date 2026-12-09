"""
Step 2 - Run every SQL file in /sql against the clean data.

Uses DuckDB (an in-process SQL database: no server, no setup) so anyone can
reproduce the results with `pip install duckdb`. The SQL itself is standard and
also runs in PostgreSQL (see sql/00_schema_postgres.sql).

Each query starts with a line `-- name: <query_name>`; its result is saved to
reports/sql_outputs/<query_name>.csv.

Run:  python src/run_sql.py
"""
from pathlib import Path
import re
import duckdb

ROOT = Path(__file__).resolve().parents[1]
CLEAN, SQL, OUT = ROOT / "data" / "clean", ROOT / "sql", ROOT / "reports" / "sql_outputs"
OUT.mkdir(parents=True, exist_ok=True)
DB = ROOT / "data" / "olist.duckdb"

TYPES = {  # explicit types so DuckDB matches the Postgres schema
    "customers": {"customer_zip_code_prefix": "VARCHAR"},
    "sellers": {"seller_zip_code_prefix": "VARCHAR"},
}


def connect():
    con = duckdb.connect(str(DB))
    for f in sorted(CLEAN.glob("*.csv")):
        types = TYPES.get(f.stem, {})
        con.execute(f"CREATE OR REPLACE TABLE {f.stem} AS "
                    f"SELECT * FROM read_csv_auto('{f.as_posix()}', header=true, types={types or {}})")
    return con


def split_named(sql_text):
    """Yield (name, statement) pairs using the `-- name:` markers."""
    parts = re.split(r"^--\s*name:\s*(.+)$", sql_text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        yield name.strip(), body.strip().rstrip(";")


if __name__ == "__main__":
    con = connect()
    for f in sorted(SQL.glob("[0-9][0-9]_*.sql")):
        if f.name.startswith("00_"):
            continue  # Postgres-only DDL
        print(f"\n=== {f.name}")
        for name, stmt in split_named(f.read_text()):
            if name.startswith("("):
                con.execute(stmt)
                print(f"  built {name}")
                continue
            df = con.execute(stmt).df()
            df.to_csv(OUT / f"{name}.csv", index=False)
            print(f"  {name}: {len(df)} rows")
    con.close()

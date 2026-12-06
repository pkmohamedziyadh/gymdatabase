"""Database helpers (PostgreSQL via psycopg 3)."""
import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from flask import g

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/gymdb"
)
SQL_DIR = Path(__file__).parent / "sql"
SETUP_FILES = ["01_schema.sql", "02_sample_data.sql", "04_views.sql"]


def get_conn():
    if "conn" not in g:
        g.conn = psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=True)
    return g.conn


def close_conn(_exc=None):
    conn = g.pop("conn", None)
    if conn is not None:
        conn.close()


def query(sql, params=None, one=False):
    """Run a SELECT and return a list of dict rows (or one row)."""
    with get_conn().cursor() as cur:
        cur.execute(sql, params or ())
        rows = cur.fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def query_table(sql, params=None):
    """Run a SELECT and return (column_names, rows) - used for generic report tables."""
    with get_conn().cursor() as cur:
        cur.execute(sql, params or ())
        cols = [d.name for d in cur.description]
        return cols, cur.fetchall()


def execute(sql, params=None):
    """Run INSERT / UPDATE / DELETE. Returns the first row if RETURNING is used."""
    with get_conn().cursor() as cur:
        cur.execute(sql, params or ())
        if cur.description:
            return cur.fetchone()
        return cur.rowcount


def run_setup(reset=False):
    """Create tables, load sample data and views.
    reset=False only initialises an empty database (safe on every start-up)."""
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        exists = conn.execute("SELECT to_regclass('public.member')").fetchone()[0]
        if exists and not reset:
            conn.execute((SQL_DIR / "04_views.sql").read_text())
            return False
        for name in SETUP_FILES:
            conn.execute((SQL_DIR / name).read_text())
        return True

"""HERMIT store — append-only SQLite. The database is the asset, not the code.

Rules: never UPDATE a historical row. A correction is a new row with a later ts and a note column.
"""
import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS klines (
  venue TEXT, symbol TEXT, interval TEXT, ts INTEGER, o REAL, h REAL, l REAL, c REAL, v REAL,
  PRIMARY KEY (venue, symbol, interval, ts)
);
CREATE TABLE IF NOT EXISTS funding (
  venue TEXT, symbol TEXT, ts INTEGER, rate_pct REAL,
  PRIMARY KEY (venue, symbol, ts)
);
CREATE TABLE IF NOT EXISTS open_interest (
  venue TEXT, symbol TEXT, ts INTEGER, oi_btc REAL, oi_usd REAL,
  PRIMARY KEY (venue, symbol, ts)
);
CREATE TABLE IF NOT EXISTS macro (
  series_id TEXT, ts INTEGER, value REAL,
  PRIMARY KEY (series_id, ts)
);
CREATE TABLE IF NOT EXISTS stablecoin (
  asset TEXT, ts INTEGER, supply_usd REAL,
  PRIMARY KEY (asset, ts)
);
CREATE TABLE IF NOT EXISTS onchain (
  metric TEXT, ts INTEGER, value REAL,
  PRIMARY KEY (metric, ts)
);
CREATE TABLE IF NOT EXISTS builds (
  ts INTEGER PRIMARY KEY, status TEXT, pack_bytes INTEGER, notes TEXT
);
"""


def connect(path=None):
    path = path or os.environ.get("HERMIT_DB", "hermit.db")
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con


def put_klines(con, venue, symbol, interval, rows):
    con.executemany("INSERT OR IGNORE INTO klines VALUES (?,?,?,?,?,?,?,?,?)",
                    [(venue, symbol, interval, *r) for r in rows])
    con.commit()
    return len(rows)


def put_funding(con, venue, symbol, ts, rate_pct):
    con.execute("INSERT OR IGNORE INTO funding VALUES (?,?,?,?)", (venue, symbol, ts, rate_pct))
    con.commit()


def put_oi(con, venue, symbol, ts, oi_btc, oi_usd):
    con.execute("INSERT OR IGNORE INTO open_interest VALUES (?,?,?,?,?)",
                (venue, symbol, ts, oi_btc, oi_usd))
    con.commit()


def put_macro(con, series_id, rows):
    con.executemany("INSERT OR IGNORE INTO macro VALUES (?,?,?)",
                    [(series_id, ts, v) for ts, v in rows])
    con.commit()
    return len(rows)


def put_stablecoin(con, asset, ts, supply_usd):
    con.execute("INSERT OR IGNORE INTO stablecoin VALUES (?,?,?)", (asset, ts, supply_usd))
    con.commit()


def put_onchain(con, metric, rows):
    con.executemany("INSERT OR IGNORE INTO onchain VALUES (?,?,?)",
                    [(metric, ts, v) for ts, v in rows])
    con.commit()
    return len(rows)


def record_build(con, ts, status, pack_bytes, notes=""):
    con.execute("INSERT OR REPLACE INTO builds VALUES (?,?,?,?)", (ts, status, pack_bytes, notes))
    con.commit()


def series(con, table, key_col, key_val, value_col, order="ASC", limit=None):
    """Rows as [(ts, value)] — the only read path, so every metric is sourced from the store."""
    q = f"SELECT ts, {value_col} FROM {table} WHERE {key_col}=? ORDER BY ts {order}"
    if limit:
        q += f" LIMIT {int(limit)}"
    return [(r[0], r[1]) for r in con.execute(q, (key_val,))]


def counts(con):
    tabs = ("klines", "funding", "open_interest", "macro", "stablecoin", "onchain")
    return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tabs}

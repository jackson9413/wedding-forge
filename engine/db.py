"""SQLite run log: every review is kept with its score and a self rating."""
from __future__ import annotations

import datetime
import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("WEDDING_FORGE_DB") or os.path.join(BASE_DIR, "data", "wedding-forge.db")


def connect():
    folder = os.path.dirname(DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS runs ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "created_at TEXT NOT NULL,"
        "brief TEXT NOT NULL,"
        "report TEXT NOT NULL,"
        "score REAL,"
        "verdict TEXT,"
        "rating INTEGER,"
        "notes TEXT)"
    )
    return conn


def save_run(brief, report, rating=None, notes=""):
    conn = connect()
    try:
        score = (report.get("score") or {}).get("overall")
        verdict = (report.get("score") or {}).get("verdict")
        stamp = report.get("generated_at") or datetime.datetime.now().replace(microsecond=0).isoformat()
        cur = conn.execute(
            "INSERT INTO runs (created_at, brief, report, score, verdict, rating, notes) VALUES (?,?,?,?,?,?,?)",
            (stamp, brief, json.dumps(report, default=str), score, verdict, rating, notes or ""),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def list_runs(limit=50):
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT id, created_at, score, verdict, rating, notes FROM runs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_run(run_id):
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        record = dict(row)
        try:
            record["report"] = json.loads(record["report"])
        except (TypeError, ValueError):
            record["report"] = {}
        return record
    finally:
        conn.close()


def set_rating(run_id, rating, notes=None):
    conn = connect()
    try:
        if notes is None:
            conn.execute("UPDATE runs SET rating = ? WHERE id = ?", (rating, run_id))
        else:
            conn.execute("UPDATE runs SET rating = ?, notes = ? WHERE id = ?", (rating, notes, run_id))
        conn.commit()
        row = conn.execute("SELECT id, rating, notes FROM runs WHERE id = ?", (run_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def delete_run(run_id):
    conn = connect()
    try:
        conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        conn.commit()
        return True
    finally:
        conn.close()

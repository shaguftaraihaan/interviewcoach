from __future__ import annotations
import json
import os
import re
import sqlite3
import time
from pathlib import Path

PATH = Path(os.environ.get("INTERVIEWCOACH_DB", Path(__file__).resolve().parent.parent / "data" / "coach.db"))
TOKEN = re.compile(r"^[a-f0-9]{32,64}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(token TEXT PRIMARY KEY, profile TEXT, created REAL);
CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT, role TEXT, jd TEXT, questions TEXT, created REAL, finished REAL);
CREATE TABLE IF NOT EXISTS answers(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id INTEGER, qid INTEGER, answer TEXT, result TEXT, overall INTEGER, created REAL,
  UNIQUE(session_id, qid));
"""


def conn():
    PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(PATH)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def save_profile(token: str, bank: dict):
    with conn() as c:
        c.execute("INSERT INTO users(token,profile,created) VALUES(?,?,?) ON CONFLICT(token) DO UPDATE SET profile=excluded.profile",
                  (token, json.dumps(bank), time.time()))


def get_profile(token: str) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT profile FROM users WHERE token=?", (token,)).fetchone()
    return json.loads(r["profile"]) if r and r["profile"] else None


def new_session(token: str, role: str, jd: str, questions: list[dict]) -> int:
    with conn() as c:
        cur = c.execute("INSERT INTO sessions(token,role,jd,questions,created) VALUES(?,?,?,?,?)",
                        (token, role, jd, json.dumps(questions), time.time()))
        return cur.lastrowid


def get_session(token: str, sid: int) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT * FROM sessions WHERE id=? AND token=?", (sid, token)).fetchone()
    return dict(r) if r else None


def save_answer(sid: int, qid: int, answer: str, result: dict):
    with conn() as c:
        c.execute("INSERT INTO answers(session_id,qid,answer,result,overall,created) VALUES(?,?,?,?,?,?) "
                  "ON CONFLICT(session_id,qid) DO UPDATE SET answer=excluded.answer,result=excluded.result,overall=excluded.overall",
                  (sid, qid, answer, json.dumps(result), result["overall"], time.time()))


def answers(sid: int) -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT qid,answer,result FROM answers WHERE session_id=? ORDER BY qid", (sid,)).fetchall()
    return [{"qid": r["qid"], "answer": r["answer"], **json.loads(r["result"])} for r in rows]


def finish(sid: int):
    with conn() as c:
        c.execute("UPDATE sessions SET finished=? WHERE id=?", (time.time(), sid))


def history(token: str) -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT s.id,s.role,s.created,s.finished,s.questions,"
                         "(SELECT COUNT(*) FROM answers a WHERE a.session_id=s.id) n,"
                         "(SELECT ROUND(AVG(overall)) FROM answers a WHERE a.session_id=s.id) avg "
                         "FROM sessions s WHERE s.token=? AND s.finished IS NOT NULL ORDER BY s.created", (token,)).fetchall()
    return [{"id": r["id"], "role": r["role"], "date": time.strftime("%Y-%m-%d", time.localtime(r["created"])),
             "answered": r["n"], "total": len(json.loads(r["questions"])), "overall": int(r["avg"] or 0)} for r in rows]


def delete_all(token: str):
    with conn() as c:
        ids = [r["id"] for r in c.execute("SELECT id FROM sessions WHERE token=?", (token,))]
        for i in ids:
            c.execute("DELETE FROM answers WHERE session_id=?", (i,))
        c.execute("DELETE FROM sessions WHERE token=?", (token,))
        c.execute("DELETE FROM users WHERE token=?", (token,))

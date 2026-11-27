"""FastAPI app: résumé -> tailored mock interview -> rubric feedback -> progress."""
from __future__ import annotations
import json
import random
import time
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import db, importer, llm, questions
from .analyze_jd import jd_skills
from .scoring import DIMS, score_answer, summarize

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="InterviewCoach", version="1.0.0")


def user(x_token: str | None) -> str:
    if not x_token or not db.TOKEN.match(x_token):
        raise HTTPException(401, "Missing or invalid client token")
    return x_token


class SessionIn(BaseModel):
    role: str = Field("Software Engineer Intern", max_length=80)
    jd: str = Field("", max_length=20000)
    n: int = Field(6, ge=3, le=10)


class AnswerIn(BaseModel):
    session_id: int
    qid: int = Field(ge=0, le=20)
    answer: str = Field(min_length=1, max_length=4000)


class FinishIn(BaseModel):
    session_id: int


@app.get("/api/status")
def status():
    return {"llm": llm.available(), "dims": DIMS}


@app.post("/api/resume")
async def upload(request: Request, filename: str = "resume.docx", x_token: str | None = Header(None)):
    t = user(x_token)
    data = await request.body()
    if not data or len(data) > 5_000_000:
        raise HTTPException(400, "Upload a file between 1 byte and 5 MB")
    try:
        r = importer.import_resume(data, filename)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception:
        raise HTTPException(400, "Could not read that file. Try a .docx or text-based PDF.")
    bank = r["bank"]
    if not (bank.get("projects") or bank.get("experience")):
        raise HTTPException(400, "No Projects or Experience section found. Add one with a heading like “Projects”.")
    db.save_profile(t, bank)
    return _profile_view(bank, r["warnings"])


def _profile_view(bank: dict, warnings=()):
    return {"name": (bank.get("profile") or {}).get("name", ""),
            "projects": [p.get("name") for p in bank.get("projects", [])],
            "experience": [e.get("org") or e.get("name") for e in bank.get("experience", [])],
            "skills": sorted(questions.profile_skills(bank)), "warnings": list(warnings)[:6]}


@app.get("/api/profile")
def profile(x_token: str | None = Header(None)):
    b = db.get_profile(user(x_token))
    return _profile_view(b) if b else {"empty": True}


@app.post("/api/session")
def start(req: SessionIn, x_token: str | None = Header(None)):
    t = user(x_token)
    bank = db.get_profile(t)
    if not bank:
        raise HTTPException(400, "Upload your résumé first")
    qs = questions.build(bank, req.role, req.jd, req.n, seed=random.randrange(1 << 30))
    sid = db.new_session(t, req.role, req.jd, qs)
    return {"session_id": sid, "questions": [{"id": q["id"], "kind": q["kind"], "text": q["text"]} for q in qs]}


@app.post("/api/answer")
def answer(req: AnswerIn, x_token: str | None = Header(None)):
    t = user(x_token)
    s = db.get_session(t, req.session_id)
    if not s:
        raise HTTPException(404, "Session not found")
    qs = json.loads(s["questions"])
    if req.qid >= len(qs):
        raise HTTPException(400, "No such question")
    q = qs[req.qid]
    bank = db.get_profile(t) or {}
    res = score_answer(q, req.answer, bank, jd_skills(s["jd"]) if s["jd"] else [])
    if llm.available():
        res["coach"] = llm.coach(q["text"], req.answer, questions.profile_text(bank), res["tips"])
    db.save_answer(req.session_id, req.qid, req.answer, res)
    return res


@app.post("/api/finish")
def finish(req: FinishIn, x_token: str | None = Header(None)):
    t = user(x_token)
    s = db.get_session(t, req.session_id)
    if not s:
        raise HTTPException(404, "Session not found")
    rows = db.answers(req.session_id)
    if not rows:
        raise HTTPException(400, "Answer at least one question first")
    db.finish(req.session_id)
    out = summarize(rows)
    qs = json.loads(s["questions"])
    out["per_question"] = [{"q": qs[r["qid"]]["text"], "overall": r["overall"]} for r in rows]
    out["answered"], out["total"] = len(rows), len(qs)
    return out


@app.get("/api/history")
def history(x_token: str | None = Header(None)):
    return {"sessions": db.history(user(x_token))}


@app.delete("/api/data")
def wipe(x_token: str | None = Header(None)):
    db.delete_all(user(x_token))
    return {"ok": True}


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")

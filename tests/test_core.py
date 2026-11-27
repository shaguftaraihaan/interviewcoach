import json, os, tempfile
os.environ["INTERVIEWCOACH_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ.pop("ANTHROPIC_API_KEY", None)
from fastapi.testclient import TestClient
from interviewcoach import llm, questions
from interviewcoach.app import app
from interviewcoach.scoring import score_answer, summarize

RESUME = b"""Alex Example
alex@example.com

Skills
Languages: Python, Java, SQL
Backend: FastAPI, PostgreSQL, Docker

Projects
Order Service API | github.com/example-user/order
Java 17, Spring Boot, PostgreSQL, Redis
- Built REST APIs for orders and cut p95 latency from 800ms to 240ms using Redis caching.
- Containerised the stack with Docker Compose.

Campus Bus Tracker
Python, FastAPI, WebSockets
- Pushed live bus positions to 300 students over WebSockets.
- Wrote integration tests with pytest.
"""
JD = "We need a backend intern with Java, Spring Boot, Kubernetes and REST APIs experience. Requirements: SQL, Docker."
TOK = "a1" * 16
H = {"X-Token": TOK}


def bank():
    from interviewcoach import importer
    return importer.import_resume(RESUME, "r.txt")["bank"]


def test_questions_grounded_in_resume():
    b = bank()
    qs = questions.build(b, "Backend Intern", JD, 8, seed=1)
    text = " ".join(q["text"] for q in qs)
    assert qs[0]["kind"] == "intro" and "Order Service API" in text
    assert any(q["kind"] == "gap" and "Kubernetes" in q["text"] for q in qs)  # JD skill not on résumé
    assert [q["id"] for q in qs] == list(range(len(qs)))


def test_scoring_rewards_good_answer():
    b = bank()
    q = {"kind": "project", "text": "x", "skills": ["Redis", "Java"], "project": "Order Service API"}
    bad = score_answer(q, "um we did it like basically with some stuff", b)
    good = score_answer(q, "In my Order Service API project at college, the goal was to cut slow responses. I profiled the endpoints, "
                           "I added Redis caching in Java with separate expiry for hot data, and I wrote load tests. As a result p95 latency "
                           "dropped from 800ms to 240ms, a 70% improvement, and I learned to measure before optimising.", b)
    assert good["overall"] > bad["overall"] + 30 and good["dims"]["structure"] == 100 and bad["tips"]


def test_consistency_flag_for_unlisted_skill():
    b = bank()
    q = {"kind": "project", "text": "x", "skills": [], "project": "Order Service API"}
    r = score_answer(q, "I used Kubernetes and Kafka for Order Service API deployment.", b)
    assert any("Kubernetes" in f for f in r["flags"])


def test_llm_off_by_default_and_never_crashes():
    assert not llm.available()
    os.environ["ANTHROPIC_API_KEY"] = "x"
    try:
        ok = llm.coach("q", "a", "facts", [], poster=lambda p: 'noise {"critique":"c","stronger_version":"s","follow_up":"f"} end')
        assert ok == {"critique": "c", "stronger_version": "s", "follow_up": "f"}
        def boom(p): raise RuntimeError
        assert llm.coach("q", "a", "facts", [], poster=boom) is None
    finally:
        del os.environ["ANTHROPIC_API_KEY"]


def test_full_api_flow_and_isolation():
    c = TestClient(app)
    assert c.get("/api/profile").status_code == 401
    r = c.post("/api/resume?filename=r.txt", content=RESUME, headers=H)
    assert r.status_code == 200 and "Order Service API" in r.json()["projects"]
    s = c.post("/api/session", json={"role": "Backend Intern", "jd": JD, "n": 4}, headers=H).json()
    for q in s["questions"]:
        a = c.post("/api/answer", json={"session_id": s["session_id"], "qid": q["id"],
                   "answer": "I built it in Java with Redis. I tested it. The result was 40% faster for 300 users because of caching."}, headers=H)
        assert a.status_code == 200 and 0 <= a.json()["overall"] <= 100
    f = c.post("/api/finish", json={"session_id": s["session_id"]}, headers=H).json()
    assert f["answered"] == 4 and f["weakest"]
    assert len(c.get("/api/history", headers=H).json()["sessions"]) == 1
    other = {"X-Token": "b2" * 16}
    assert c.post("/api/answer", json={"session_id": s["session_id"], "qid": 0, "answer": "x"}, headers=other).status_code == 404
    assert c.get("/api/history", headers=other).json()["sessions"] == []
    c.delete("/api/data", headers=H)
    assert c.get("/api/profile", headers=H).json().get("empty")
    assert c.post("/api/resume?filename=r.txt", content=b"hello world only", headers=H).status_code == 400


def test_summarize_picks_weakest():
    rows = [{"dims": {"a": 90, "b": 30}, "overall": 60, "tips": ["t"]}, {"dims": {"a": 70, "b": 50}, "overall": 60, "tips": ["t"]}]
    s = summarize(rows)
    assert s["weakest"] == "b" and s["dims"] == {"a": 80, "b": 40}

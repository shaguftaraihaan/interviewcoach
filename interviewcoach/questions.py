"""Build an interview from the candidate's own résumé (+ optional job description)."""
from __future__ import annotations
import random
import re

from .vocab import extract

BEHAVIORAL = [
    "Tell me about a time you disagreed with a teammate. What did you do and how did it end?",
    "Describe a time you failed or made a serious mistake. What did you learn?",
    "Tell me about a time you had to learn something new very quickly to finish a task.",
    "Describe a time you worked under a tight deadline. How did you prioritise?",
    "Tell me about a time you took the lead on something without being asked.",
]

CONCEPTS = {
    "Python": "What is the difference between a list, a tuple and a set in Python, and when would you pick each?",
    "Java": "Explain how HashMap works internally in Java and what happens on a hash collision.",
    "JavaScript": "Explain closures and the event loop in JavaScript with a small example.",
    "TypeScript": "What does TypeScript add over JavaScript, and when can its types still fail you at runtime?",
    "React": "Why does React re-render a component, and how would you stop unnecessary re-renders?",
    "Next.js": "When would you choose server-side rendering over static generation or client-side rendering in Next.js?",
    "Node.js": "How does Node.js handle many requests with a single thread?",
    "Express.js": "How do middleware functions work in Express, and where would you put authentication?",
    "SQL": "Explain the difference between INNER JOIN and LEFT JOIN, and when an index helps a query.",
    "PostgreSQL": "What is an index in PostgreSQL, and what is the cost of adding too many?",
    "MongoDB": "When would you choose MongoDB over a relational database, and what do you give up?",
    "REST APIs": "What makes an API RESTful? How would you design pagination and error responses?",
    "Docker": "What problem does Docker solve, and how is a container different from a virtual machine?",
    "Git": "Explain the difference between merge and rebase and when you would use each.",
    "JWT": "How does JWT authentication work, and where should the token be stored on the client?",
    "Authentication": "What is the difference between authentication and authorization? Give an example of each.",
    "Redis": "What would you cache in Redis, and how do you decide when a cached value expires?",
    "Caching": "What is cache invalidation and why is it considered hard?",
    "Microservices": "What are the trade-offs between a monolith and microservices?",
    "System Design": "How would you design a URL shortener? Cover storage, ID generation and scaling.",
    "Data Structures & Algorithms": "How do you decide between a hash map, a tree and an array for a problem? Give an example.",
    "OOP": "Explain encapsulation, inheritance and polymorphism with a real example from your own code.",
    "Machine Learning": "Explain overfitting and two ways to reduce it.",
    "Deep Learning": "What is a loss function and how does backpropagation use it?",
    "Computer Vision": "How would you tell whether a vision model is genuinely accurate or just memorising its training data?",
    "NLP": "How would you turn raw text into something a model can use?",
    "LLMs": "What are the main limitations of large language models, and how would you reduce hallucinations in an app?",
    "RAG": "Explain retrieval-augmented generation and how you would check that retrieved passages are actually relevant.",
    "PyTorch": "Walk me through one training loop in PyTorch.",
    "TensorFlow": "What is the difference between training and inference mode, and why does it matter?",
    "Pandas": "How would you find and handle missing or duplicate rows in a large DataFrame?",
    "Statistics": "Explain what a p-value means and what it does not mean.",
    "Testing": "What is the difference between a unit test and an integration test? What would you test first in a new feature?",
    "CI/CD": "What happens between a git push and the code running in production in a good CI/CD setup?",
    "Linux": "How would you find which process is using a port or filling the disk on a Linux server?",
    "Operating Systems": "Explain the difference between a process and a thread.",
    "Computer Networks": "What happens, step by step, when you type a URL into a browser?",
    "Spring Boot": "What does Spring Boot's auto-configuration do, and how does dependency injection help testing?",
    "FastAPI": "How does FastAPI validate request data, and how is async different from sync endpoints?",
    "Flask": "How is Flask different from Django, and when would you pick each?",
    "Django": "How does the Django ORM turn Python into SQL, and what is the N+1 query problem?",
    "WebSockets": "When would you use WebSockets instead of plain HTTP polling?",
    "GIS": "What is a coordinate reference system and what goes wrong if two layers use different ones?",
    "Embedded Systems": "How would you debug a microcontroller that works on the bench but fails in the field?",
}


def _snip(t: str, n: int = 110) -> str:
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


def profile_text(bank: dict) -> str:
    parts = []
    for v in (bank.get("skills") or {}).values():
        parts += v
    for e in (bank.get("projects") or []) + (bank.get("experience") or []):
        parts += [e.get("name", ""), e.get("org", ""), e.get("role", "")] + list(e.get("stack") or [])
        parts += [b.get("text", "") for b in e.get("bullets", [])]
    parts += bank.get("certifications") or []
    return "\n".join(str(p) for p in parts)


def profile_skills(bank: dict) -> set[str]:
    return set(extract(profile_text(bank)))


def build(bank: dict, role: str, jd: str, n: int, seed: int) -> list[dict]:
    rnd = random.Random(seed)
    qs: list[dict] = [{"kind": "intro", "text": f"Tell me about yourself and why you are applying for {role or 'this role'}.",
                       "skills": [], "project": None}]
    projects = sorted(bank.get("projects") or [], key=lambda p: -len(p.get("bullets", [])))[:3]
    for p in projects:
        name = p.get("name") or "your project"
        stack = [s for s in (p.get("stack") or []) if s]
        sk = list(extract(" ".join(stack) + " " + " ".join(b.get("text", "") for b in p.get("bullets", []))))[:4]
        pool = [f"Walk me through {name}. What problem did it solve and what exactly was your part?",
                f"What was the hardest bug or challenge in {name}, and how did you find and fix it?",
                f"If {name} suddenly had 100 times more users, what would break first and what would you change?"]
        if stack:
            pool.append(f"In {name}, why did you choose {stack[0]}? What alternatives did you consider?")
        for b in p.get("bullets", []):
            if re.search(r"\d", b.get("text", "")):
                pool.append(f"Your résumé says: “{_snip(b['text'])}”. How did you measure or verify that?")
                break
        qs.append({"kind": "project", "text": rnd.choice(pool), "skills": sk, "project": name})
    for e in (bank.get("experience") or [])[:1]:
        org = e.get("org") or e.get("name") or "your internship"
        qs.append({"kind": "project", "text": f"At {org}, describe something you owned from start to finish. What did you deliver and what was the impact?",
                   "skills": list(extract(" ".join(b.get("text", "") for b in e.get("bullets", []))))[:4], "project": org})
    mine = profile_skills(bank)
    jd_skills: list[str] = []
    if jd.strip():
        from .analyze_jd import jd_skills as _js
        jd_skills = _js(jd)
    tech_pool = [s for s in jd_skills if s in mine and s in CONCEPTS] or [s for s in mine if s in CONCEPTS]
    rnd.shuffle(tech_pool)
    for s in tech_pool[:3]:
        qs.append({"kind": "technical", "text": CONCEPTS[s], "skills": [s], "project": None})
    gaps = [s for s in jd_skills if s not in mine]
    if gaps:
        s = gaps[0]
        qs.append({"kind": "gap", "text": f"This role uses {s}, which is not on your résumé. How would you get productive with it in your first month?",
                   "skills": [s], "project": None})
    beh = BEHAVIORAL[:]
    rnd.shuffle(beh)
    qs += [{"kind": "behavioral", "text": t, "skills": [], "project": None} for t in beh[:2]]
    n = max(3, min(10, n))
    head, rest = qs[:1], qs[1:]
    # keep variety: interleave kinds, then trim
    by: dict[str, list] = {}
    for q in rest:
        by.setdefault(q["kind"], []).append(q)
    mixed = []
    while any(by.values()):
        for k in list(by):
            if by[k]:
                mixed.append(by[k].pop(0))
    out = head + mixed[: n - 1]
    for i, q in enumerate(out):
        q["id"] = i
    return out

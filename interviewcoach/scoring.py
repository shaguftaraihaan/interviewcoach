"""Transparent, offline rubric for interview answers. No model needed; every score is explainable."""
from __future__ import annotations
import re

from .questions import profile_skills
from .vocab import extract

SITUATION = r"\b(when|while|during|at|in my|in our|last|final year|internship|project|team|semester|we were|i was)\b"
TASK = r"\b(goal|needed to|had to|responsible|task|challenge|problem|objective|asked to|required|aim)\b"
ACTION = r"\bi (?:[a-z]{3,}ed|built|wrote|led|chose|set up|ran|made|taught|used|took|found|began|did|met|split|drove|got|reached out)\b"
RESULT = r"\b(result|outcome|as a result|reduced|improved|increased|decreased|saved|achieved|delivered|shipped|launched|finally|resolved|learned|learnt|passed|%|percent|faster|users)\b"
DEPTH = r"\b(for example|for instance|because|however|trade-?off|instead of|alternative|downside|when not|whereas|compared|in practice|depends)\b"
FILLER = re.compile(r"\b(um+|uh+|like|you know|basically|actually|kind of|sort of|i guess|maybe|stuff|things like that|whatever)\b", re.I)

DIMS = {
    "structure": "Clear structure",
    "specificity": "Specific details & numbers",
    "ownership": "Your own contribution",
    "length": "Right length",
    "clarity": "Clear wording",
    "grounding": "Backed by your résumé",
    "relevance": "Answers the question",
}


def _has(p: str, t: str) -> bool:
    return bool(re.search(p, t, re.I))


def score_answer(q: dict, answer: str, bank: dict, jd_skills: list[str] | None = None) -> dict:
    a = answer.strip()
    words = re.findall(r"[A-Za-z0-9'’%+#.\-]+", a)
    n = len(words)
    low = a.lower()
    mine = profile_skills(bank)
    said = set(extract(a))
    dims: dict[str, int] = {}
    tips: list[str] = []
    good: list[str] = []

    # structure
    if q["kind"] in ("technical",):
        hits = sum([_has(DEPTH, low), _has(r"\b(example|for instance|e\.g\.)\b", low), _has(r"\b(because|so that|which means|this lets)\b", low), n >= 40])
        dims["structure"] = min(100, 25 * hits)
        if hits < 3:
            tips.append("Use define → example → trade-off: say what it is, give a real example, then when you would NOT use it.")
    else:
        sit, task, act, res = (_has(SITUATION, low), _has(TASK, low), _has(ACTION, low), _has(RESULT, low))
        dims["structure"] = 25 * (sit + task + act + res)
        miss = [nm for nm, ok in (("situation", sit), ("task/goal", task), ("your action", act), ("result", res)) if not ok]
        if miss:
            tips.append("Your answer is missing: " + ", ".join(miss) + ". Walk through situation → task → action → result.")
        elif dims["structure"] == 100:
            good.append("Complete story: situation, task, action and result are all there.")

    # specificity
    nums = re.findall(r"\b\d[\d,.]*\s?(?:%|x|ms|s|users|requests|hours|days|weeks|months|mb|gb)?", a)
    spec = len(nums) + len(said)
    dims["specificity"] = {0: 10, 1: 40, 2: 60, 3: 80}.get(spec, 100)
    if spec < 2:
        tips.append("Add specifics: a number (users, %, time saved, size) and the exact tools you used.")
    elif spec >= 4:
        good.append("Good level of detail: concrete tools and numbers.")

    # ownership
    i_c = len(re.findall(r"\bI(?:'ve|'m|'d|’ve|’m|’d)?\b", a))
    we_c = len(re.findall(r"\b(we|our|us|the team)\b", low))
    if i_c + we_c == 0:
        dims["ownership"] = 40
    else:
        dims["ownership"] = int(30 + 70 * i_c / (i_c + we_c))
    if dims["ownership"] < 60:
        tips.append("Say what YOU did. In team work, interviewers want your part: “I built…”, not only “we built…”.")
    elif dims["ownership"] >= 85 and i_c >= 3:
        good.append("Clear personal ownership.")

    # length
    dims["length"] = 15 if n < 25 else 50 if n < 60 else 100 if n <= 220 else 75 if n <= 300 else 50
    if n < 60:
        tips.append(f"Too short ({n} words). Aim for about 80–200 words (roughly 1–2 minutes spoken).")
    elif n > 300:
        tips.append(f"Too long ({n} words). Cut to the main point, then the result.")

    # clarity
    fillers = len(FILLER.findall(a))
    per100 = 100 * fillers / max(n, 1)
    dims["clarity"] = int(max(0, min(100, 100 - 12 * per100)))
    if per100 > 3:
        tips.append(f"Cut filler words ({fillers} found, e.g. “like”, “basically”, “kind of”).")

    # grounding (only for résumé-based questions)
    if q["kind"] in ("project", "intro"):
        ps = set(q.get("skills") or [])
        name = (q.get("project") or "").lower()
        hit = len(said & (ps or mine)) + (1 if name and name[:12] in low else 0)
        dims["grounding"] = 20 if hit == 0 else 60 if hit == 1 else 100
        if hit < 2:
            tips.append("Tie the answer to your résumé: name the project and the technologies you used.")

    # relevance
    if q["kind"] in ("technical", "gap"):
        want = set(q.get("skills") or [])
        dims["relevance"] = 100 if want & said else 35
        if not (want & said):
            tips.append(f"Name the concept directly ({', '.join(sorted(want))}) in your answer.")

    # résumé consistency: claims the résumé does not support
    unsupported = sorted(s for s in said if s not in mine and q["kind"] != "gap")
    flags = [f"You mentioned {s}, which is not on your résumé. Be ready to prove it, or leave it out." for s in unsupported]
    jd_hit = sorted(said & set(jd_skills or []))
    if jd_hit:
        good.append("Uses keywords from the job description: " + ", ".join(jd_hit) + ".")

    w = {"structure": 3, "specificity": 2, "ownership": 2, "length": 1, "clarity": 1, "grounding": 2, "relevance": 3}
    overall = round(sum(dims[k] * w[k] for k in dims) / sum(w[k] for k in dims))
    return {"dims": dims, "overall": overall, "words": n, "tips": tips[:5], "good": good[:4], "flags": flags,
            "skeleton": skeleton(q)}


def skeleton(q: dict) -> list[str]:
    proj = q.get("project") or "your project"
    sk = ", ".join((q.get("skills") or [])[:3]) or "the tools you used"
    if q["kind"] == "technical":
        s = (q.get("skills") or ["it"])[0]
        return [f"Define {s} in one sentence.", "Give one real example from your own work.", "Name one trade-off or case where you would not use it."]
    if q["kind"] == "gap":
        return ["Be honest that you have not used it yet.", "Name the closest thing you have used and what carries over.", "Give a 30-day learning plan with one small project."]
    if q["kind"] == "intro":
        return ["Who you are now (degree, year, focus).", "Two projects or experiences that match the role.", "Why this role and what you want to learn."]
    return [f"Situation: where and why ({proj}).", "Task: the specific goal or problem you owned.",
            f"Action: what YOU did, step by step, with {sk}.", "Result: a number or outcome, and what you learned."]


def summarize(rows: list[dict]) -> dict:
    if not rows:
        return {"overall": 0, "dims": {}, "weakest": None, "focus": []}
    tot: dict[str, list[int]] = {}
    for r in rows:
        for k, v in r["dims"].items():
            tot.setdefault(k, []).append(v)
    dims = {k: round(sum(v) / len(v)) for k, v in tot.items()}
    weakest = min(dims, key=dims.get)
    overall = round(sum(r["overall"] for r in rows) / len(rows))
    focus = [t for r in rows for t in r["tips"][:1]]
    seen, uniq = set(), []
    for t in focus:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return {"overall": overall, "dims": dims, "weakest": weakest, "weakest_label": DIMS.get(weakest, weakest), "focus": uniq[:3]}

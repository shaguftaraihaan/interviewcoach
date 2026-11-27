"""Optional LLM layer. Off unless ANTHROPIC_API_KEY is set; the rubric always runs either way.

The model is only asked for a short written critique and one follow-up question, grounded
strictly in the résumé facts we pass in. It never changes the numeric scores.
"""
from __future__ import annotations
import json
import os
import urllib.request

URL = "https://api.anthropic.com/v1/messages"


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _post(payload: dict) -> str:
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), method="POST", headers={
        "content-type": "application/json", "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read())["content"][0]["text"]


def coach(question: str, answer: str, resume_facts: str, rubric_tips: list[str], poster=_post) -> dict | None:
    if not available():
        return None
    prompt = (
        "You are a strict but kind interview coach. Use ONLY the résumé facts given; never invent experience.\n"
        f"RÉSUMÉ FACTS:\n{resume_facts[:3000]}\n\nQUESTION: {question}\n\nCANDIDATE ANSWER: {answer[:3000]}\n\n"
        f"AUTOMATED RUBRIC NOTES: {rubric_tips}\n\n"
        'Reply with JSON only: {"critique": "<=60 words, specific", "stronger_version": "<=90 words rewrite using ONLY facts the candidate stated or the résumé facts", "follow_up": "one realistic follow-up question"}')
    try:
        text = poster({"model": os.environ.get("INTERVIEWCOACH_MODEL", "claude-sonnet-5-5"), "max_tokens": 600,
                       "messages": [{"role": "user", "content": prompt}]})
        s, e = text.find("{"), text.rfind("}")
        d = json.loads(text[s:e + 1])
        return {k: str(d.get(k, ""))[:900] for k in ("critique", "stronger_version", "follow_up")}
    except Exception:
        return None

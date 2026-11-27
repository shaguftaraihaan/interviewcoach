# InterviewCoach

Practice interviews with questions built from **your own résumé**, scored by a transparent rubric.

## What it does
1. Upload your résumé (.docx / text .pdf / .txt). Projects, experience and skills are parsed.
2. Pick a role and optionally paste a job description.
3. Get an interview: intro, project deep-dives that quote your own bullets, technical questions on skills you list, a **gap question** for JD skills you don't have, and behavioural (STAR) questions.
4. Answer by typing or speaking (browser speech recognition, Chrome/Edge).
5. Each answer is scored on structure, specificity, ownership, length, clarity, résumé grounding and relevance, with tips and a fill-in skeleton.
6. **Consistency check:** if you claim a skill that is not on your résumé, it warns you.
7. Progress tab charts your scores over time.

## Honest limits
- The rubric is rule-based: it checks structure and specificity, not whether your facts are correct or your technical answer is right.
- Optional AI coach: set `ANTHROPIC_API_KEY` for a written critique and a follow-up question. It never changes the scores. (Written against the public Messages API; check it with your own key.)
- Speech recognition depends on the browser; typing always works.

## Run locally
```
pip install -r requirements.txt
python run.py
```
Open http://127.0.0.1:8000. Tests: `pip install -r requirements-dev.txt && pytest`.

## Privacy
Data lives in SQLite (`data/coach.db`) under a random key stored in your browser. "Delete my data" removes everything. On Render's free plan the disk is wiped on redeploy.

## Deploy on Render
Push to GitHub, then New -> Blueprint -> select the repo (uses `render.yaml`).

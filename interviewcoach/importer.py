"""Import an existing resume (.docx / .pdf / .txt) into an evidence bank.

Best-effort heuristics: the result is a *draft* the user reviews in the form editor.
Nothing is stored; the file is parsed in memory.
"""
from __future__ import annotations
import io
import re

from .vocab import extract

BULLET = re.compile(r"^\s*[•●▪◦‣⁃·∙•▪◦●\-–—*]\s+")
DATE = re.compile(r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?(19|20)\d\d\s*[–\-—to]+\s*(((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?(19|20)\d\d|Present|Current|Ongoing)", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(\+?\d[\d\s\-()]{8,}\d)(?!\d)")
LINKEDIN = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-%]+", re.I)
GITHUB = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+(?:/[\w.\-]+)?", re.I)
URL = re.compile(r"(?:https?://)?(?:www\.)?[\w\-]+(?:\.[\w\-]+)*\.(?:com|io|dev|app|in|org|net|me|co)(?:/[\w\-./%?=&#]*)?", re.I)
STACK_KEY = re.compile(r"^(tech(?:nologies|\s*stack)?|stack|built with|tools|technologies used)\s*[:\-–]\s*", re.I)

SECTIONS = {
    "education": ("education", "academic", "academics", "academic background", "qualification", "qualifications"),
    "skills": ("skills", "technical skills", "skills & tools", "skills and tools", "technologies", "tech skills", "core skills", "key skills"),
    "experience": ("experience", "work experience", "internship", "internships", "professional experience", "employment", "work history", "internship experience"),
    "projects": ("projects", "academic projects", "personal projects", "key projects", "selected projects", "project work"),
    "certifications": ("certifications", "certificates", "certification", "licenses", "licenses & certifications", "courses", "certifications & courses"),
    "achievements": ("achievements", "awards", "honors", "honours", "accomplishments", "achievements & awards", "awards & achievements", "extracurricular", "extracurriculars"),
    "_ignore": ("summary", "objective", "profile", "career objective", "about me", "professional summary", "declaration", "references", "interests", "languages", "hobbies"),
}


def read_lines(data: bytes, filename: str) -> tuple[list[tuple[str, bool]], bool]:
    """Return ([(text, is_bullet)], wrapped) - wrapped=True when line breaks are visual (PDF/txt)."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "docx":
        from docx import Document
        from docx.table import Table
        from docx.text.paragraph import Paragraph
        doc = Document(io.BytesIO(data))
        out: list[tuple[str, bool]] = []

        def para(p):
            t = p.text.replace(" ", " ").strip()
            if not t:
                return
            style = (p.style.name if p.style is not None else "") or ""
            numbered = p._p.pPr is not None and p._p.pPr.numPr is not None
            is_b = "list" in style.lower() or numbered or bool(BULLET.match(t))
            out.append((BULLET.sub("", t).strip() if is_b else t, is_b))

        for child in doc.element.body.iterchildren():
            if child.tag.endswith("}p"):
                para(Paragraph(child, doc))
            elif child.tag.endswith("}tbl"):
                for row in Table(child, doc).rows:
                    seen = set()
                    for cell in row.cells:
                        if id(cell._tc) in seen:
                            continue
                        seen.add(id(cell._tc))
                        for p in cell.paragraphs:
                            para(p)
        return out, False
    if ext == "pdf":
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(data))
        text = "\n".join((pg.extract_text() or "") for pg in r.pages)
    elif ext in ("txt", "md", ""):
        text = data.decode("utf-8", errors="replace")
    else:
        raise ValueError("Please upload a .docx, .pdf or .txt file")
    out = []
    for ln in text.splitlines():
        ln = re.sub(r"[ \t]{2,}", "\t", ln.replace(" ", " ").strip())
        if not ln:
            continue
        b = bool(BULLET.match(ln))
        out.append((BULLET.sub("", ln).strip() if b else ln, b))
    return out, True


def _heading(text: str):
    t = re.sub(r"[^a-z&\s]", "", text.lower()).strip()
    if not t or len(t) > 40:
        return None
    for key, names in SECTIONS.items():
        if t in names:
            return key
    return None


def _split_items(s: str) -> list[str]:
    return [x.strip(" .") for x in re.split(r"[,;|•]", s) if x.strip(" .")]


def _looks_header(t: str) -> bool:
    if t.endswith("."):
        return False
    words = t.split()
    if len(t) <= 90 and (DATE.search(t) or URL.search(t) or "\t" in t or "|" in t or " — " in t or " – " in t):
        return True
    return len(words) <= 10 and sum(w[:1].isupper() for w in words) >= 0.6 * len(words)


def _is_cont(prev: str, t: str) -> bool:
    return t[:1].islower() or (not re.search(r"[.!?)]$", prev) and not _looks_header(t))


def _link(s: str) -> str:
    m = GITHUB.search(s) or URL.search(s)
    return m.group(0).replace("https://", "").replace("http://", "").rstrip("/") if m else ""


def _parse_entries(lines, wrapped, kind):
    entries, cur = [], None
    for text, is_b in lines:
        if is_b:
            if cur is None:
                cur = {"name" if kind == "projects" else "org": "Imported entry", "bullets": [], "stack": []}
                entries.append(cur)
            cur["bullets"].append({"text": text})
            cur["_b"] = True
            continue
        if cur and cur["bullets"] and wrapped and _is_cont(cur["bullets"][-1]["text"], text):
            cur["bullets"][-1]["text"] += " " + text
            continue
        m = STACK_KEY.match(text)
        if m and cur is not None:
            cur["stack"] = _split_items(text[m.end():])
            continue
        if (cur and kind == "projects" and not cur["bullets"] and not cur["stack"] and "," in text
                and len(text) < 140 and len(extract(text)) >= 2):  # bare "Java, Spring Boot, Redis" line under a project name
            cur["stack"] = _split_items(text)
            continue
        if cur and not cur["bullets"] and kind == "experience" and (DATE.search(text) and not cur.get("dates")):
            cur["dates"] = DATE.search(text).group(0)
            continue
        cur = _new_entry(text, kind)
        entries.append(cur)
    for e in entries:
        e.pop("_b", None)
    return entries


def _new_entry(text: str, kind: str) -> dict:
    parts = [p.strip() for p in text.split("\t") if p.strip()]
    left = parts[0]
    right = " ".join(parts[1:])
    dates = (DATE.search(text).group(0) if DATE.search(text) else "")
    link = ""
    lm = GITHUB.search(text) or (URL.search(right) if right else None)
    if lm and kind == "projects":
        link = lm.group(0).replace("https://", "").replace("http://", "").rstrip("/")
        left = left.replace(lm.group(0), "").strip(" ,|-–—")
    if dates:
        left = left.replace(dates, "").strip(" ,|-–—")
    stack: list[str] = []
    m = re.match(r"^(.*?)\s+[|—–-]\s+(.+)$", left)
    if kind == "projects":
        if m and ("," in m.group(2) or len(extract(m.group(2))) >= 2):
            left, stack = m.group(1), _split_items(m.group(2))
        return {"name": left, "link": link, "stack": stack, "bullets": []}
    role, org = left, ""
    if m:
        role, org = m.group(1), m.group(2)
    elif "," in left:
        role, org = [x.strip() for x in left.split(",", 1)]
    return {"role": role, "org": org, "dates": dates, "location": "", "stack": [], "bullets": []}


def import_resume(data: bytes, filename: str) -> dict:
    lines, wrapped = read_lines(data, filename)
    if len(lines) < 5:
        raise ValueError("Could not read text from this file (scanned PDF?). Try a .docx or paste into the forms.")
    sections: dict[str, list] = {}
    head: list[tuple[str, bool]] = []
    cur = None
    for text, is_b in lines:
        h = None if is_b else _heading(text)
        if h:
            cur = h
            sections.setdefault(h, [])
        elif cur is None:
            head.append((text, is_b))
        elif cur != "_ignore":
            sections[cur].append((text, is_b))

    warnings: list[str] = []
    htext = "\n".join(t for t, _ in head[:8])
    prof = {"name": "", "email": "", "phone": "", "location": "", "linkedin": "", "github": "", "portfolio": ""}
    for t, _ in head:
        if t and not EMAIL.search(t) and not re.search(r"\d{5,}", t) and not URL.search(t) and "|" not in t:
            prof["name"] = t.title() if t.isupper() else t
            break
    if (m := EMAIL.search(htext)): prof["email"] = m.group(0)
    if (m := PHONE.search(EMAIL.sub("", htext))): prof["phone"] = m.group(1).strip()
    if (m := LINKEDIN.search(htext)): prof["linkedin"] = re.sub(r"^https?://(www\.)?", "", m.group(0))
    for m in GITHUB.finditer(htext):
        prof["github"] = "github.com/" + m.group(0).split("github.com/")[1].split("/")[0]; break
    for m in URL.finditer(EMAIL.sub("", htext)):
        u = m.group(0)
        if not re.search(r"linkedin|github\.com|gmail|yahoo|outlook", u, re.I) and not prof["portfolio"]:
            prof["portfolio"] = re.sub(r"^https?://(www\.)?", "", u)
    for seg in re.split(r"[|•·\n]", htext):
        s = seg.strip()
        if s and s != prof["name"] and not (EMAIL.search(s) or PHONE.search(s) or URL.search(s)) and "," in s and len(s) < 60:
            prof["location"] = s; break
    if not prof["name"]:
        warnings.append("Could not detect your name. Please fill it in.")

    edu: list[dict] = []
    for t, is_b in sections.get("education", []):
        if not edu or (re.search(r"University|Institute|College|School|Academy|IIT|NIT", t) and edu[-1]["degree"]):
            parts = [p.strip() for p in t.split("\t") if p.strip()]
            e = {"school": parts[0], "dates": (DATE.search(t).group(0) if DATE.search(t) else (parts[1] if len(parts) > 1 else "")), "degree": "", "score": ""}
            e["school"] = e["school"].replace(e["dates"], "").strip(" ,|-–—")
            edu.append(e)
            continue
        if edu:
            e = edu[-1]
            sc = re.search(r"(CGPA|GPA|Percentage|Marks)\s*[:\-]?\s*[\d.]+(?:\s*/\s*\d+)?|\b\d{1,2}(?:\.\d+)?\s*(?:CGPA|GPA)\b|\b\d{2}(?:\.\d+)?\s*%", t, re.I)
            if sc and not e["score"]:
                e["score"] = sc.group(0)
            deg = re.sub(r",?\s*" + re.escape(sc.group(0)) + r".*$", "", t) if sc else t
            if not e["degree"] and deg.strip(" ,"):
                e["degree"] = deg.strip(" ,")
            if DATE.search(t) and not e["dates"]:
                e["dates"] = DATE.search(t).group(0)
    skills: dict[str, list[str]] = {}
    last = None
    for t, _ in sections.get("skills", []):
        if ":" in t:
            cat, items = t.split(":", 1)
            last = cat.strip()
            skills.setdefault(last, []).extend(_split_items(items))
        elif last and wrapped:
            skills[last].extend(_split_items(t))
        else:
            last = "Skills"
            skills.setdefault(last, []).extend(_split_items(t))

    def simple(key):
        out: list[str] = []
        for t, is_b in sections.get(key, []):
            if out and wrapped and not is_b and _is_cont(out[-1], t):
                out[-1] += " " + t
            else:
                out.append(t)
        return out

    exp = _parse_entries(sections.get("experience", []), wrapped, "experience")
    proj = _parse_entries(sections.get("projects", []), wrapped, "projects")
    for key, label, got in (("education", "Education", edu), ("skills", "Skills", skills), ("projects", "Projects", proj)):
        if not got:
            warnings.append(f"No {label} section found. Add it in the forms.")
    for e in exp + proj:
        if not e["bullets"]:
            warnings.append(f"“{e.get('name') or e.get('org')}” has no bullets. Add some or delete it.")
    bank = {"profile": prof, "education": edu, "skills": skills, "experience": exp, "projects": proj,
            "certifications": simple("certifications"), "achievements": simple("achievements")}
    return {"bank": bank, "warnings": warnings,
            "stats": {"projects": len(proj), "experience": len(exp), "skills": sum(len(v) for v in skills.values()),
                      "bullets": sum(len(e["bullets"]) for e in exp + proj)}}

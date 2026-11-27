from .vocab import extract


def jd_skills(jd: str) -> list[str]:
    ex = extract(jd)
    return sorted(ex, key=lambda s: -len(ex[s]))

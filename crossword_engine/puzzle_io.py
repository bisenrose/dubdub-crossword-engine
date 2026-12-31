"""Write puzzle files in dubdub's format and check them before saving."""
import json

from . import grid as G
from .config import N_WORDS, PERSONAS, SIZE

TOPICS_OK = {"sports", "entertainment", "current_affairs", "other"}


def public(puzzle, plays):
    """The submitted file: drops internal fields (type), adds plays."""
    words = [{k: w[k] for k in ("id", "direction", "row", "col", "answer", "clue", "topic", "source")}
             for w in puzzle["words"]]
    return {"puzzle_id": puzzle["puzzle_id"], "news_date": puzzle["news_date"],
            "grid": puzzle["grid"], "words": words, "plays": plays}


def check(p) -> list[str]:
    errs = []
    rows = p.get("grid", [])
    if len(rows) != SIZE or any(len(r) != SIZE for r in rows):
        errs.append("grid must be 9 rows of 9 characters")
        return errs
    if any(ch != "#" and not ("A" <= ch <= "Z") for r in rows for ch in r):
        errs.append("grid may contain only A-Z and #")
    words = p.get("words", [])
    if len(words) != N_WORDS:
        errs.append(f"need exactly {N_WORDS} words, found {len(words)}")
    g = G.from_rows(rows)
    placements = []
    for w in words:
        ans = w.get("answer", "")
        if not ans.isalpha() or not ans.isupper() or len(ans) < 3:
            errs.append(f"{w.get('id')}: answer must be A-Z, 3+ letters")
        if w.get("topic") not in TOPICS_OK:
            errs.append(f"{w.get('id')}: bad topic")
        if w.get("source", {}).get("published_date") != p.get("news_date"):
            errs.append(f"{w.get('id')}: published_date must match news_date")
        d = "A" if w.get("direction") == "across" else "D"
        dr, dc = G.DIRS[d]
        r, c = w["row"] - 1, w["col"] - 1
        if any(not (0 <= r + dr * i < SIZE and 0 <= c + dc * i < SIZE) or
               rows[r + dr * i][c + dc * i] != ch for i, ch in enumerate(ans)):
            errs.append(f"{w.get('id')}: answer does not match the grid")
        placements.append({"r": r, "c": c, "d": d, "answer": ans})
    if not errs and not G.valid(g, placements):
        errs.append("grid letters must form exactly these words, all connected")
    if not errs:
        expect = {q["id"]: q for q in G.number([dict(x) for x in placements])}
        for w, q in zip(words, placements):
            num = next(k for k, v in expect.items() if (v["r"], v["c"], v["d"]) == (q["r"], q["c"], q["d"]))
            if w["id"] != num:
                errs.append(f"{w['id']}: numbering should be {num}")
    ids = {w["id"] for w in words}
    for play in p.get("plays", []):
        if play.get("persona") not in PERSONAS:
            errs.append(f"unknown persona {play.get('persona')}")
        if any(a["word"] not in ids for a in play.get("attempts", [])):
            errs.append(f"{play.get('persona')}: attempt for unknown word")
        solved = sum(a["guess"] == next(w["answer"] for w in words if w["id"] == a["word"])
                     for a in play.get("attempts", []))
        if solved != play.get("words_solved"):
            errs.append(f"{play.get('persona')}: words_solved should be {solved}")
    return errs


def save(path, data):
    errs = check(data)
    try:                                  # dubdub's own checker, if it's in the repo root
        import check_puzzle
        errs += check_puzzle.check(data)
    except ImportError:
        pass
    if errs:
        raise ValueError(f"{path}: " + "; ".join(errs))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1))

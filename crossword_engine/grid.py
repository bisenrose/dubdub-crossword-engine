"""Fit candidate words into a 9x9 crossword: exactly N connected words, standard rules.

LLMs are unreliable at grid geometry, so placement is a deterministic randomised search.
Rules: words read left-to-right (A) or top-to-bottom (D); every letter run of 2+ cells is a
placed word; words touch only where they cross; all words connect.
"""
import random
import time

from .config import N_WORDS, SIZE

DIRS = {"A": (0, 1), "D": (1, 0)}


def empty():
    return [[None] * SIZE for _ in range(SIZE)]


def _inside(r, c):
    return 0 <= r < SIZE and 0 <= c < SIZE


def can_place(grid, used, word, r, c, d):
    """Return the number of crossings if `word` fits at (r, c) going d, else -1."""
    dr, dc = DIRS[d]
    end_r, end_c = r + dr * (len(word) - 1), c + dc * (len(word) - 1)
    if not (_inside(r, c) and _inside(end_r, end_c)):
        return -1
    br, bc, ar, ac = r - dr, c - dc, end_r + dr, end_c + dc
    if (_inside(br, bc) and grid[br][bc]) or (_inside(ar, ac) and grid[ar][ac]):
        return -1
    crosses = 0
    for i, ch in enumerate(word):
        rr, cc = r + dr * i, c + dc * i
        cell = grid[rr][cc]
        if cell:
            if cell != ch or d in used.get((rr, cc), set()):
                return -1
            crosses += 1
        else:
            # perpendicular neighbours must be empty, or we'd create unintended words
            pr, pc = dc, dr
            for s in (1, -1):
                nr, nc = rr + pr * s, cc + pc * s
                if _inside(nr, nc) and grid[nr][nc]:
                    return -1
    if crosses == len(word):
        return -1
    return crosses


def place(grid, used, word, r, c, d):
    dr, dc = DIRS[d]
    for i, ch in enumerate(word):
        rr, cc = r + dr * i, c + dc * i
        grid[rr][cc] = ch
        used.setdefault((rr, cc), set()).add(d)


def runs(grid):
    """All maximal letter runs of length >= 2 as (row, col, dir, text)."""
    out = []
    for d, (dr, dc) in DIRS.items():
        for r in range(SIZE):
            for c in range(SIZE):
                if not grid[r][c]:
                    continue
                pr, pc = r - dr, c - dc
                if _inside(pr, pc) and grid[pr][pc]:
                    continue
                text, rr, cc = "", r, c
                while _inside(rr, cc) and grid[rr][cc]:
                    text += grid[rr][cc]
                    rr, cc = rr + dr, cc + dc
                if len(text) >= 2:
                    out.append((r, c, d, text))
    return out


def valid(grid, placements) -> bool:
    if {(p["r"], p["c"], p["d"], p["answer"]) for p in placements} != set(runs(grid)):
        return False
    # connectivity over letter cells
    cells = {(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c]}
    start = next(iter(cells))
    seen, stack = {start}, [start]
    while stack:
        r, c = stack.pop()
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if (nr, nc) in cells and (nr, nc) not in seen:
                seen.add((nr, nc))
                stack.append((nr, nc))
    return seen == cells


def build(cands, need=None, seed=0, tries=4000, n=N_WORDS, time_limit=40.0):
    """Pick and place n words from `cands` (dicts with 'answer', 'type', 'priority').

    `need` maps word type -> count. Returns (grid, placements, mismatch) or None.
    Placements keep the candidate's fields plus r, c, d (0-based).
    """
    rng = random.Random(seed)
    best = None
    t0 = time.time()
    for t in range(tries):
        elapsed = time.time() - t0
        if elapsed > time_limit:
            break
        # keep to the wanted mix for most of the search, then relax it
        strict = need is not None and t < tries * 3 // 4 and elapsed < time_limit * 0.75
        left = dict(need) if strict else None
        order = sorted(cands, key=lambda x: -(x.get("priority", 1.0) + rng.random()))
        grid, used, placed, answers = empty(), {}, [], set()

        def wanted(cnd):
            return cnd["answer"] not in answers and (left is None or left.get(cnd["type"], 0) > 0)

        first = next((x for x in order if wanted(x) and len(x["answer"]) >= 5), None)
        if not first:
            continue
        w = first["answer"]
        r = rng.randrange(SIZE)
        c = rng.randrange(SIZE - len(w) + 1)
        place(grid, used, w, r, c, "A")
        placed.append({**first, "r": r, "c": c, "d": "A"})
        answers.add(w)
        if left is not None:
            left[first["type"]] -= 1
        progress = True
        while len(placed) < n and progress:
            progress = False
            for cnd in order:
                if not wanted(cnd):
                    continue
                w = cnd["answer"]
                spots = []
                for d in DIRS:
                    for rr in range(SIZE):
                        for cc in range(SIZE):
                            k = can_place(grid, used, w, rr, cc, d)
                            if k > 0:
                                spots.append((k, rr, cc, d))
                if not spots:
                    continue
                top = max(s[0] for s in spots)
                _, rr, cc, d = rng.choice([s for s in spots if s[0] == top])
                place(grid, used, w, rr, cc, d)
                placed.append({**cnd, "r": rr, "c": cc, "d": d})
                answers.add(w)
                if left is not None:
                    left[cnd["type"]] -= 1
                progress = True
                break
        if len(placed) == n and valid(grid, placed):
            mismatch = 0
            if need:
                have = {}
                for p in placed:
                    have[p["type"]] = have.get(p["type"], 0) + 1
                mismatch = sum(max(0, v - have.get(k, 0)) for k, v in need.items())
            if mismatch == 0:
                return grid, placed, 0
            if best is None or mismatch < best[2]:
                best = (grid, placed, mismatch)
    return best


def number(placements):
    """Standard crossword numbering; adds 'id', 'row', 'col' (1-based) to each placement."""
    starts = sorted({(p["r"], p["c"]) for p in placements})
    num = {cell: i + 1 for i, cell in enumerate(starts)}
    for p in placements:
        p["id"] = f"{num[(p['r'], p['c'])]}{p['d']}"
        p["row"], p["col"] = p["r"] + 1, p["c"] + 1
    return sorted(placements, key=lambda p: (int(p["id"][:-1]), p["d"]))


def to_rows(grid):
    return ["".join(ch or "#" for ch in row) for row in grid]


def from_rows(rows):
    return [[ch if ch != "#" else None for ch in row] for row in rows]

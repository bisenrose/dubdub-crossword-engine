"""The creator agent: turns one day's news into a 9x9 crossword, and updates itself.

State (state/creator_state.json) is the only thing that changes between rounds:
  - model:       solve-rate estimates learned from plays (learner.py)
  - guidelines:  clue-writing rules the creator rewrites after reading the plays
  - history:     what it changed each round
Round 1 has no learned state: the creator picks words freely (the baseline).
"""
import json
import re
import time

from . import grid as G
from . import learner
from .config import MAX_LEN, MIN_LEN, N_WORDS, PERSONAS, TARGET, TOPICS
from .player import BODY_CHARS as PLAYER_BODY_CHARS

START_GUIDELINES = [
    "Every clue must state a fact from the article it comes from, in your own words.",
    "Never put the answer, or an obvious form of it, in the clue.",
]


MAX_EXTRA = 4      # guidelines the creator may write on top of the fixed START_GUIDELINES
MAX_CHANGES = 2    # at most this many guideline edits per round, so a change can be judged


def new_state():
    return {"round": 0, "model": learner.new_model(), "guidelines": list(START_GUIDELINES),
            "has_data": False, "history": []}


def _in_text(word, text):
    return re.search(rf"\b{word}\b", text, re.I) is not None


def _gives_away(answer, clue):
    """dubdub's rule: the answer may not appear anywhere in the clue's letters, even inside a word."""
    return answer.lower() in re.sub(r"[^a-z]", "", clue.lower())


def candidates(llm, articles, guidelines, per_topic=12, exclude=(), short=False):
    """Ask the LLM for answer/clue pairs, then keep only ones the news really supports.

    short=True asks for 4-7 letter words: used when a day's words won't fit the grid.
    """
    out, seen = [], set(exclude)
    headlines = " ".join(a["title"] for a in articles)   # every persona reads every headline
    rules = "\n".join(f"- {g}" for g in guidelines)
    for topic in TOPICS:
        arts = [a for a in articles if a["topic"] == topic][:8]
        if not arts:
            continue
        text = "\n\n".join(f"[{a['id']}] HEADLINE: {a['title']}\n{a['body'][:2500]}" for a in arts)
        prompt = f"""TASK: CANDIDATES
You write clues for a daily news crossword. Below are today's {topic.replace('_', ' ')} articles.
Propose {per_topic} crossword entries. Each answer must be ONE word that appears verbatim in its
article (a name, place, team, title or key term), {MIN_LEN}-{MAX_LEN} letters, letters only.
Include a mix: some answers taken from headlines and some found only in the article text.
{"Prefer SHORT answers of 4-7 letters with common letters (E, A, R, S, T, N, O, I): they fit the grid." if short else ""}{" Do not repeat these answers: " + ", ".join(sorted(exclude)) + "." if exclude else ""}

Clue-writing guidelines (follow them):
{rules}

ARTICLES:
{text}

Return JSON: {{"entries": [{{"article": "<id>", "answer": "<WORD>", "clue": "<clue>"}}]}}"""
        res = llm.json(prompt, temperature=0.8)
        by_id = {a["id"]: a for a in arts}
        for e in res.get("entries", []):
            a = by_id.get(str(e.get("article", "")).strip())
            ans = str(e.get("answer", "")).strip().upper()
            clue = str(e.get("clue", "")).strip()
            if not a or not re.fullmatch(rf"[A-Z]{{{MIN_LEN},{MAX_LEN}}}", ans) or ans in seen:
                continue
            if not clue or _gives_away(ans, clue) or not _in_text(ans, a["title"] + " " + a["body"]):
                continue          # answer must come from that day's article; clue mustn't give it away
            tier = "headline" if _in_text(ans, headlines) else "body"
            seen.add(ans)
            out.append({"answer": ans, "clue": clue, "topic": topic, "tier": tier,
                        "type": f"{tier}:{topic}", "article": a, "priority": 1.0})
    return out


def probe(llm, cands, articles):
    """The creator test-solves its own clues, blind (clue and letter count only, no crossings).

    probe_in:  seeing the full articles of the word's own topic plus all headlines
               (what a fan of that topic sees);
    probe_out: seeing only the day's headlines (what everyone else sees).
    The learner then learns how far each result predicts a real persona's solve."""
    heads = "\n".join(f"- {a['title']}" for a in articles)

    def ask(context, group):
        if not group:
            return {}
        clues = "\n".join(f"k{i}: {c['clue']} ({len(c['answer'])} letters)" for i, c in enumerate(group))
        prompt = f"""TASK: PROBE
You are test-solving crossword clues. Use only what is written below and ordinary general
knowledge. For each clue give a one-word answer of exactly that many letters, or "" if you
have no real idea. Don't guess wildly.

WHAT YOU READ:
{context}

CLUES:
{clues}

Return JSON: {{"answers": {{"k0": "<WORD or empty>", "k1": "..."}}}}"""
        got = llm.json(prompt, temperature=0.0).get("answers", {}) or {}
        return {i: str(got.get(f"k{i}", "")).strip().upper() for i in range(len(group))}

    todo = [c for c in cands if "probe_out" not in c]
    for i, guess in ask(f"HEADLINES:\n{heads}", todo).items():
        todo[i]["probe_out"] = guess == todo[i]["answer"]
    for topic in TOPICS:
        group = [c for c in todo if c["topic"] == topic]
        full = "\n\n".join(f"## {a['title']}\n{a['body'][:PLAYER_BODY_CHARS]}"
                            for a in articles if a["topic"] == topic)
        for i, guess in ask(f"FULL ARTICLES:\n{full}\n\nHEADLINES:\n{heads}", group).items():
            group[i]["probe_in"] = guess == group[i]["answer"]
    return cands


def grid_options(cands, seed, want=40, budget=45.0):
    """Many different valid grids from the same candidates."""
    t0, seen, out = time.time(), set(), []
    for k in range(want * 3):
        if len(out) >= want or time.time() - t0 > budget:
            break
        built = G.build(cands, need=None, seed=seed * 1000 + k, tries=300, time_limit=4.0)
        if built is None:
            continue
        g, placed, _ = built
        key = frozenset(p["answer"] for p in placed)
        if key not in seen:
            seen.add(key)
            out.append((g, placed))
    return out


def steer(model, cands, options, seed, rounds=4, keep=5):
    """Search for the grid most likely to put every persona on 5-6.

    Grids are built greedily in priority order, so the search steers by priority: after each
    batch, words that appear in the best grids get a higher priority in the next batch
    (a small cross-entropy search). Returns the best grid found and how many were compared."""
    def scored(opts):
        return sorted(((learner.score(learner.predict(model, pl)), k) for k, (_, pl) in enumerate(opts)),
                      reverse=True)
    pool = list(options)
    weight = {c["answer"]: 1.0 for c in cands}
    for r in range(rounds):
        ranked = scored(pool)
        top = [pool[k][1] for _, k in ranked[:keep]]
        for c in cands:
            share = sum(any(p["answer"] == c["answer"] for p in pl) for pl in top) / len(top)
            weight[c["answer"]] = 0.5 * weight[c["answer"]] + 0.5 * 2.0 * share
            c["priority"] = weight[c["answer"]]
        pool += grid_options(cands, seed * 7 + r + 1, want=20, budget=12.0)
    best = scored(pool)[0][1]
    for c in cands:
        c["priority"] = 1.0
    return pool[best], len(pool)


def make_puzzle(llm, state, articles, date, puzzle_id, seed=0):
    cands = probe(llm, candidates(llm, articles, state["guidelines"]), articles)
    options = grid_options(cands, seed)
    for attempt in range(1, 3):          # a day's words may not interlock: get shorter ones, retry
        if options:
            break
        lens = sorted(len(c["answer"]) for c in cands)
        print(f"  {date}: {len(cands)} words (lengths {lens}) did not fit; asking for shorter ones")
        cands += candidates(llm, articles, state["guidelines"], per_topic=15,
                            exclude={c["answer"] for c in cands}, short=True)
        cands = probe(llm, cands, articles)
        options = grid_options(cands, seed + attempt, budget=60.0)
    if not options:
        raise RuntimeError(f"Could not fit {N_WORDS} words into the grid for {date} "
                           f"({len(cands)} candidate words)")
    compared = len(options)
    if state["has_data"]:                # choose the grid most likely to put everyone on 5-6
        (g, placed), compared = steer(state["model"], cands, options, seed)
        pred = learner.predict(state["model"], placed)
    else:                                # round 1 baseline: the first grid that fits
        g, placed = options[0]
        pred = {}
    placed = G.number(placed)
    words = [{
        "id": p["id"], "direction": "across" if p["d"] == "A" else "down",
        "row": p["row"], "col": p["col"], "answer": p["answer"], "clue": p["clue"],
        "topic": p["topic"],
        "source": {"title": p["article"]["title"], "url": p["article"]["url"],
                   "published_date": p["article"]["published_date"]},
        "type": p["type"], "probe_in": bool(p.get("probe_in")), "probe_out": bool(p.get("probe_out")),
    } for p in placed]
    mix = {}
    for w in words:
        mix[w["type"]] = mix.get(w["type"], 0) + 1
    test_solved = {pp: sum(learner.cell_for(pp, w).endswith("yes") for w in words) for pp in PERSONAS}
    plan = {"grids_compared": compared if state["has_data"] else 1,
            "mix": mix, "test_solved": test_solved,
            "predicted_solves": {k: round(v["mean"], 1) for k, v in pred.items()},
            "chance_on_target": {k: round(v["p_target"], 2) for k, v in pred.items()},
            "candidates": len(cands)}
    return {"puzzle_id": puzzle_id, "news_date": date, "grid": G.to_rows(g), "words": words}, plan


def _verdict(n):
    lo, hi = TARGET
    return "too easy" if n > hi else "too hard" if n < lo else "on target"


def reflect(llm, state, puzzle, plays):
    """Read how each persona played and edit the clue guidelines (small, judged changes)."""
    lines = []
    for w in puzzle["words"]:
        res = []
        for p in plays:
            att = next((a for a in p["attempts"] if a["word"] == w["id"]), None)
            res.append(f"{p['persona']}: " + ("not tried (gave up)" if att is None else
                       ("solved" if att["guess"] == w["answer"] else f"missed ('{att['guess'] or '-'}')")))
        lines.append(f"{w['id']} {w['answer']} [{w['type']}] clue: \"{w['clue']}\" -> " + "; ".join(res))
    scores = ", ".join(f"{p['persona']} {p['words_solved']}/8 = {_verdict(p['words_solved'])}"
                       + (" (gave up)" if p["gave_up"] else "") for p in plays)
    past = [f"round {h['round']}: changed \"{h['change_summary']}\"; next round: {h.get('next_scores', '?')}"
            for h in state["history"][-3:]]
    extra = [g for g in state["guidelines"] if g not in START_GUIDELINES]
    prompt = f"""TASK: REFLECT
You are improving a news crossword creator. Target: each persona solves 5 or 6 of 8 words.
Personas read full articles only on their own topic and just headlines for everything else.
"headline" words have answers that appear in a headline; "body" words only in article text.

This round: {scores}
Per word:
{chr(10).join(lines)}

Your earlier changes and what happened after them:
{chr(10).join(past) or "(none yet)"}

Fixed rules (always kept, do not repeat them):
{chr(10).join('- ' + g for g in START_GUIDELINES)}
Your extra guidelines now:
{chr(10).join('- ' + g for g in extra) or "(none)"}

Diagnose which clues were too easy or too hard, and for whom. Then return your extra guidelines
(at most {MAX_EXTRA}), changing at most {MAX_CHANGES} of them, so the effect can be judged next round.
Push in the direction the scores say: if personas were too easy, make clues for the words
they solved less direct; if too hard, more direct. Don't undo a change that worked.
Don't change the word mix: that is handled separately. Return JSON:
{{"diagnosis": "<2-3 sentences>", "guidelines": ["..."], "change_summary": "<one line>"}}"""
    out = llm.json(prompt, temperature=0.4)
    new = [str(g).strip() for g in out.get("guidelines", []) if str(g).strip()]
    new = [g for g in new if g not in START_GUIDELINES][:MAX_EXTRA]
    if not out.get("guidelines"):
        new = extra
    added = [g for g in new if g not in extra]
    if len(added) > MAX_CHANGES:                 # enforce the limit, don't just ask for it
        keep = set(added[:MAX_CHANGES])
        new = [g for g in new if g in extra or g in keep]
    return START_GUIDELINES + new, str(out.get("diagnosis", "")), str(out.get("change_summary", ""))


def learn(llm, state, puzzle, plays, plan):
    """One self-improvement step: update the solve model and the guidelines."""
    before = learner.rates(state["model"])
    if state["history"]:                          # how the last change played out
        state["history"][-1]["next_scores"] = ", ".join(
            f"{p['persona']} {p['words_solved']}/8" for p in plays)
    learner.update(state["model"], puzzle["words"], plays, plan.get("predicted_solves"))
    state["has_data"] = True
    guidelines, diagnosis, summary = reflect(llm, state, puzzle, plays)
    old = state["guidelines"]
    state["guidelines"] = guidelines
    entry = {"round": state["round"], "solve_rates": learner.rates(state["model"]),
             "rates_before": before,
             "guidelines_added": [g for g in guidelines if g not in old],
             "guidelines_dropped": [g for g in old if g not in guidelines],
             "diagnosis": diagnosis, "change_summary": summary}
    state["history"].append(entry)
    return entry

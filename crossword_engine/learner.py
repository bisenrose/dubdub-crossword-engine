"""What the creator learns from the plays.

The creator test-solves every candidate clue itself before building a puzzle (creator.probe):
once seeing only the day's headlines, and once also seeing the full articles of the word's own
topic. Those are the two views a persona can have of a word: a fan of that topic reads the
article; everyone else sees just the headlines.

1. A solve model. For each (relation, test-solve result), where relation says whether the word's
   topic is the persona's own and the test-solve result is the creator's own blind attempt from
   that persona's view, it keeps a Beta posterior over the chance a persona solves the word.
   It learns, for example, "when I solve a clue from headlines alone, an out-of-topic persona
   solves it 9 times in 10; when I can't, 2 in 10". Counts are kept pooled and per persona
   (shrunk toward pooled), older rounds are discounted, and each persona gets a correction
   learned from how far its predictions were off (the test-solve sees no crossing letters,
   the persona does).
2. A choice of puzzle. The creator builds many valid grids from the day's candidates, simulates
   each persona on each (easiest first, miss streaks, give-up limits) and publishes the grid
   with the highest chance that every persona lands on 5-6.

Separately, an LLM reflection edits a short list of clue-writing guidelines (creator.py).
"""
import random

from .config import N_WORDS, PERSONAS, TARGET

CELLS = [f"{rel}|{hit}" for rel in ("in", "out") for hit in ("yes", "no")]

DECAY = 0.7      # older rounds count less: the clue guidelines change, so old evidence goes stale
SHRINK = 4.0     # a persona's own rate is pulled toward the pooled rate by this many pseudo-words
BIAS_STEP = 0.25  # how fast the per-persona correction follows (actual - simulated); one puzzle
                  # is noisy (about +-1.3 words), so it moves a quarter of the way each round


def new_model():
    return {"pooled": {c: {"a": 1.0, "b": 1.0} for c in CELLS},
            "persona": {p: {c: {"a": 0.0, "b": 0.0} for c in CELLS} for p in PERSONAS},
            "bias": {p: 0.0 for p in PERSONAS}}


def relation(persona, topic):
    return "in" if topic in PERSONAS[persona]["domains"] else "out"


def cell_for(persona, word):
    """Which cell a word falls in for a persona: their view of it, and whether the creator's
    own test-solve from that view got it."""
    rel = relation(persona, word["topic"])
    hit = word.get("probe_in") if rel == "in" else word.get("probe_out")
    return f"{rel}|{'yes' if hit else 'no'}"


def pooled_rate(model, cell):
    c = model["pooled"][cell]
    return c["a"] / (c["a"] + c["b"])


def rate(model, persona, cell):
    own = model["persona"][persona][cell]
    return (own["a"] + SHRINK * pooled_rate(model, cell)) / (own["a"] + own["b"] + SHRINK)


def p_solve(model, persona, word):
    return rate(model, persona, cell_for(persona, word))


def rates(model):
    """Readable summary for the log."""
    return {"pooled": {c: round(pooled_rate(model, c), 2) for c in CELLS},
            "per_persona": {p: {c: round(rate(model, p, c), 2) for c in CELLS} for p in PERSONAS},
            "bias": {p: round(v, 2) for p, v in model["bias"].items()}}


def update(model, words, plays, predicted=None):
    """Add one puzzle's outcomes. Words never attempted (persona gave up) are not counted.

    Old evidence is discounted first (DECAY). If the puzzle had predictions, each persona's
    correction moves toward (actual - simulated)."""
    for c in model["pooled"].values():
        c["a"] = 1.0 + DECAY * (c["a"] - 1.0)
        c["b"] = 1.0 + DECAY * (c["b"] - 1.0)
    for cells in model["persona"].values():
        for c in cells.values():
            c["a"] *= DECAY
            c["b"] *= DECAY
    by_id = {w["id"]: w for w in words}
    for play in plays:
        who = play["persona"]
        for att in play["attempts"]:
            w = by_id[att["word"]]
            cell = cell_for(who, w)
            hit = att["guess"] == w["answer"]
            for c in (model["pooled"][cell], model["persona"][who][cell]):
                c["a" if hit else "b"] += 1
        if predicted and who in predicted:
            simulated = predicted[who] - model["bias"][who]
            err = play["words_solved"] - simulated
            model["bias"][who] += BIAS_STEP * (err - model["bias"][who])
    return model


def simulate(probs, give_up, sims=800, rng=None):
    """Distribution of words solved by a persona who tries easiest first and quits on a miss
    streak. Returns a list of counts, one per simulated play."""
    rng = rng or random.Random(0)
    order = sorted(probs, reverse=True)
    out = []
    for _ in range(sims):
        solved = streak = 0
        for p in order:
            if rng.random() < p:
                solved += 1
                streak = 0
            else:
                streak += 1
                if streak >= give_up:
                    break
        out.append(solved)
    return out


def band_distance(x):
    lo, hi = TARGET
    return 0.0 if lo <= x <= hi else min(abs(x - lo), abs(x - hi))


def predict(model, words):
    """Per persona: expected words solved and the chance of landing on 5-6."""
    lo, hi = TARGET
    out = {}
    for p, cfg in PERSONAS.items():
        b = model["bias"][p]
        counts = [min(N_WORDS, max(0.0, x + b)) for x in
                  simulate([p_solve(model, p, w) for w in words], cfg["give_up"])]
        out[p] = {"mean": sum(counts) / len(counts),
                  "p_target": sum(lo - 0.5 <= x <= hi + 0.5 for x in counts) / len(counts)}
    return out


def score(pred):
    """Higher is better: chance every persona is on target, then closeness to the middle."""
    mid = sum(TARGET) / 2
    return (round(sum(v["p_target"] for v in pred.values()), 3),
            -round(sum((v["mean"] - mid) ** 2 for v in pred.values()), 3))

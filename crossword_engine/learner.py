"""What the creator learns from the plays.

Two kinds of learning, both written to the creator's state and nothing else:

1. A solve model (pooled and per persona, older rounds discounted, plus a per-persona
   correction learned from how far its own predictions were off). Every word has a type: its topic and its tier ("headline" if the answer
   appears in any of the day's headlines, which every persona reads, or "body" if only in the full
   text, which only that topic's fan reads). For each (relation, tier), where relation says
   whether the word's topic is the persona's own, the creator keeps a Beta posterior over the
   chance of a solve, counting only words the persona actually attempted.
2. A choice of mix. Before each puzzle it simulates every persona (easiest words first,
   miss streaks, give-up limits) for every possible mix of word types, and picks the mix
   whose expected solves land closest to the 5-6 target for all three personas.

Separately, an LLM reflection rewrites a short list of clue-writing guidelines (creator.py).
"""
import itertools
import random

from .config import N_WORDS, PERSONAS, TARGET, TOPICS

TIERS = ("headline", "body")
TYPES = [f"{tier}:{t}" for tier in TIERS for t in TOPICS]
CELLS = [f"{rel}|{tier}" for rel in ("in", "out") for tier in TIERS]

DECAY = 0.7      # older rounds count less: the clue guidelines change, so old difficulty goes stale
SHRINK = 4.0     # a persona's own rate is pulled toward the pooled rate by this many pseudo-words
BIAS_STEP = 0.5  # how fast the per-persona correction follows (actual - predicted)


def new_model():
    """pooled: one Beta per (relation, tier), shared by all personas.
    persona: the same cells per persona (their own habits, e.g. one knows more general news).
    bias: per persona, a learned correction for what the simulation leaves out (crossing
    letters from accepted answers make later words easier; clue quality varies)."""
    return {"pooled": {c: {"a": 1.0, "b": 1.0} for c in CELLS},
            "persona": {p: {c: {"a": 0.0, "b": 0.0} for c in CELLS} for p in PERSONAS},
            "bias": {p: 0.0 for p in PERSONAS}}


def relation(persona: str, topic: str) -> str:
    return "in" if topic in PERSONAS[persona]["domains"] else "out"


def _cell(wtype, persona):
    tier, topic = wtype.split(":")
    return f"{relation(persona, topic)}|{tier}"


def pooled_rate(model, cell):
    c = model["pooled"][cell]
    return c["a"] / (c["a"] + c["b"])


def p_solve(model, persona, wtype):
    cell = _cell(wtype, persona)
    own = model["persona"][persona][cell]
    return (own["a"] + SHRINK * pooled_rate(model, cell)) / (own["a"] + own["b"] + SHRINK)


def rates(model):
    """Readable summary for the log."""
    out = {c: round(pooled_rate(model, c), 2) for c in CELLS}
    for p in PERSONAS:
        out[p] = {c: round(p_solve(model, p, f"{c.split('|')[1]}:"
                                     f"{next(iter(PERSONAS[p]['domains'])) if c.startswith('in') else _other(p)}"), 2)
                  for c in CELLS}
    out["bias"] = {p: round(v, 2) for p, v in model["bias"].items()}
    return out


def _other(persona):
    return next(t for t in TOPICS if t not in PERSONAS[persona]["domains"])


def update(model, words, plays, predicted=None):
    """Add one puzzle's outcomes. Words never attempted (persona gave up) are not counted.

    Old evidence is discounted first (DECAY). If the puzzle had predictions, the per-persona
    bias moves toward (actual - predicted)."""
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
            cell = _cell(w["type"], who)
            hit = att["guess"] == w["answer"]
            for c in (model["pooled"][cell], model["persona"][who][cell]):
                c["a" if hit else "b"] += 1
        if predicted and who in predicted:
            raw = predicted[who] - model["bias"][who]          # what the simulation alone said
            err = play["words_solved"] - raw
            model["bias"][who] += BIAS_STEP * (err - model["bias"][who])
    return model


def simulate(probs, give_up, sims=600, rng=None):
    """Expected words solved by a persona who tries easiest first and quits on a miss streak."""
    rng = rng or random.Random(0)
    order = sorted(probs, reverse=True)
    total = 0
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
        total += solved
    return total / sims


def band_distance(x):
    lo, hi = TARGET
    return 0.0 if lo <= x <= hi else min(abs(x - lo), abs(x - hi))


def predict(model, mix):
    words = [t for t, k in mix.items() for _ in range(k)]
    return {p: min(N_WORDS, max(0.0, simulate([p_solve(model, p, t) for t in words], cfg["give_up"])
                                + model["bias"][p]))
            for p, cfg in PERSONAS.items()}


def choose_mix(model, available):
    """Best composition of N_WORDS word types given what today's candidates allow."""
    best = None
    for combo in itertools.combinations_with_replacement(TYPES, N_WORDS):
        mix = {t: combo.count(t) for t in TYPES if combo.count(t)}
        if any(available.get(t, 0) < k for t, k in mix.items()):
            continue
        pred = predict(model, mix)
        miss = sum(band_distance(v) for v in pred.values())
        centre = sum((v - sum(TARGET) / 2) ** 2 for v in pred.values())
        spread = max(mix.values())              # prefer variety among equally good mixes
        score = (round(miss, 2), round(centre, 2), spread)
        if best is None or score < best[0]:
            best = (score, mix, pred)
    if best is None:
        return None, {}
    return best[1], best[2]

"""What the creator learns from the plays.

Two kinds of learning, both written to the creator's state and nothing else:

1. A solve model. Every word has a type: its topic and its tier ("headline" if the answer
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


def new_model():
    return {f"{rel}|{tier}": {"a": 1.0, "b": 1.0} for rel in ("in", "out") for tier in TIERS}


def relation(persona: str, topic: str) -> str:
    return "in" if topic in PERSONAS[persona]["domains"] else "out"


def p_solve(model, persona, wtype):
    tier, topic = wtype.split(":")
    cell = model[f"{relation(persona, topic)}|{tier}"]
    return cell["a"] / (cell["a"] + cell["b"])


def update(model, words, plays):
    """Add one puzzle's outcomes. Words never attempted (persona gave up) are not counted."""
    by_id = {w["id"]: w for w in words}
    for play in plays:
        for att in play["attempts"]:
            w = by_id[att["word"]]
            tier, topic = w["type"].split(":")
            cell = model[f"{relation(play['persona'], topic)}|{tier}"]
            if att["guess"] == w["answer"]:
                cell["a"] += 1
            else:
                cell["b"] += 1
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
    return {p: simulate([p_solve(model, p, t) for t in words], cfg["give_up"])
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

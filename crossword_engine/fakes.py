"""Offline stand-ins for the Guardian and Gemini, used by tests and `--fake` dry runs.

The fake player can only answer a clue if the answer appears in what that persona read
(full text for its own topic, headlines otherwise), which is the same information limit
the real player has. Fake clues carry the answer reversed so the fake can "solve" them.
"""
import random
import re

from .config import TOPICS

WORDS = ["KESTREL", "MARIGOLD", "TUNDRA", "QUARTZ", "NEBULA", "CANYON", "LANTERN", "ORCHID",
         "GRANITE", "HARBOR", "VELVET", "SUMMIT", "MEADOW", "CRYSTAL", "FALCON", "PEPPER",
         "BRONZE", "CASTLE", "DESERT", "EMBER", "FOREST", "GLACIER", "HAMLET", "ISLAND",
         "JASMINE", "KETTLE", "LAGOON", "MANTLE", "NECTAR", "OYSTER", "PILLAR", "QUIVER",
         "RIBBON", "SADDLE", "TIMBER", "UMBRA", "VALLEY", "WALNUT", "YONDER", "ZEPHYR",
         "ANCHOR", "BEACON", "CIPHER", "DAGGER", "ENIGMA", "FATHOM", "GOBLET", "HELMET",
         "IVORY", "JIGSAW", "KNIGHT", "LOCKET", "MIRROR", "NOMAD", "ORBIT", "PIRATE"]


SYL = ["KA", "LO", "MI", "NU", "RE", "SA", "TO", "VI", "ZE", "BO", "DU", "FE"]


def _pool(rng, n=100):
    words = set(WORDS)
    while len(words) < n:
        words.add("".join(rng.choice(SYL) for _ in range(rng.randint(2, 4))))
    return sorted(words)


def fake_news(date, seed=0):
    rng = random.Random(f"{date}-{seed}")
    pool = _pool(rng)
    rng.shuffle(pool)
    arts, i = [], 0
    for topic in TOPICS:
        for k in range(6):
            head = pool[i % len(pool)]
            body_words = [pool[(i + j) % len(pool)] for j in range(1, 5)]
            i += 5
            arts.append({"id": f"{topic[:2]}{k + 1}", "topic": topic,
                         "title": f"{head.title()} story makes news in {topic.replace('_', ' ')}",
                         "standfirst": "", "url": f"https://example.com/{date}/{topic}/{k}",
                         "published_date": date,
                         "body": " ".join(f"The {w.title()} report said more today." for w in body_words)})
    return arts


class FakeLLM:
    calls = 0

    def json(self, prompt, temperature=0.7):
        self.calls += 1
        task = re.search(r"TASK: (\w+)", prompt).group(1)
        return getattr(self, task.lower())(prompt)

    def candidates(self, prompt):
        entries = []
        for block in prompt.split("\n\n["):
            m = re.match(r"\[?(\w+)\] HEADLINE: (.*)", block)
            if not m:
                continue
            for w in sorted(set(re.findall(r"\b[A-Z][a-z]{2,8}\b", block)) - {"The", "Story", "Makes", "News", "Report", "Current"}):
                up = w.upper()
                if len(up) >= 4:
                    entries.append({"article": m.group(1), "answer": up,
                                    "clue": f"Code word {up[::-1]}"})
        return {"entries": entries}

    def play(self, prompt):
        read = prompt.split("CLUES STILL OPEN")[0].upper()
        clues = re.findall(r"^(\d+[AD]): Code word ([A-Z]+)", prompt, re.M)
        for wid, rev in clues:
            if re.search(rf"\b{rev[::-1]}\b", read):
                return {"word": wid, "guess": rev[::-1]}
        return {"word": clues[0][0] if clues else "", "guess": ""}

    def probe(self, prompt):
        read = prompt.split("CLUES:")[0].upper()
        clues = re.findall(r"^(k\d+): Code word ([A-Z]+)", prompt, re.M)
        return {"answers": {k: (rev[::-1] if re.search(rf"\b{rev[::-1]}\b", read) else "")
                            for k, rev in clues}}

    def reflect(self, prompt):
        return {"diagnosis": "Body words outside a persona's topic were rarely solved.",
                "guidelines": ["Every clue must state a fact from the article.",
                               "For body-only answers, name the event in the clue."],
                "change_summary": "Added a rule for body-only answers."}

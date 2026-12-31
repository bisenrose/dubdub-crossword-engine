"""The player agent. Fixed prompt, fixed temperature, no memory between puzzles.

It never sees the answers. Like a crossword app with auto-check, it is only told whether
each guess was accepted, and accepted letters appear in the grid for later clues. It picks
which clue to try next, and the referee stops it after its persona's miss limit.
"""
from .config import PERSONAS

BODY_CHARS = 1800


def reading_pack(persona, articles):
    domains = PERSONAS[persona]["domains"]
    full, heads = [], []
    for a in articles:
        if a["topic"] in domains:
            full.append(f"## {a['title']}\n{a['body'][:BODY_CHARS]}")
        else:
            heads.append(f"- {a['title']}")
    return "\n\n".join(full), "\n".join(heads)


def pattern(word, letters):
    dr, dc = (0, 1) if word["direction"] == "across" else (1, 0)
    r, c = word["row"] - 1, word["col"] - 1
    return "".join(letters.get((r + dr * i, c + dc * i), "_") for i in range(len(word["answer"])))


def play(llm, persona, puzzle, articles):
    cfg = PERSONAS[persona]
    full, heads = reading_pack(persona, articles)
    words = {w["id"]: w for w in puzzle["words"]}
    letters, attempts, streak, gave_up = {}, [], 0, False
    while len(attempts) < len(words):
        tried = {a["word"] for a in attempts}
        todo = [w for wid, w in words.items() if wid not in tried]
        clues = "\n".join(f"{w['id']}: {w['clue']} ({len(w['answer'])} letters) pattern {pattern(w, letters)}"
                          for w in todo)
        history = "\n".join(f"{a['word']}: {a['guess'] or '(no answer)'} -> "
                            f"{'accepted' if a['guess'] == words[a['word']]['answer'] else 'not accepted'}"
                            for a in attempts) or "(none yet)"
        prompt = f"""TASK: PLAY
You are {cfg['about']}. You are solving today's news crossword.
What you read today: full articles about your interests, and only the headlines of everything else.

FULL ARTICLES YOU READ:
{full or '(none)'}

HEADLINES YOU SAW:
{heads or '(none)'}

CLUES STILL OPEN (letters you already have are shown in the pattern, _ is unknown):
{clues}

YOUR ATTEMPTS SO FAR:
{history}

Pick the open clue you feel most sure about and answer it, using only what you read and what
you'd genuinely know. If you have no real idea, give an empty guess rather than inventing one.
Return JSON: {{"word": "<clue id>", "guess": "<answer in capital letters, or empty>"}}"""
        out = llm.json(prompt, temperature=0.2)
        wid = str(out.get("word", "")).strip().upper()
        if wid not in words or wid in tried:
            wid = todo[0]["id"]
        guess = "".join(ch for ch in str(out.get("guess", "")).upper() if "A" <= ch <= "Z")
        attempts.append({"word": wid, "guess": guess})
        w = words[wid]
        if guess == w["answer"]:
            streak = 0
            dr, dc = (0, 1) if w["direction"] == "across" else (1, 0)
            for i, ch in enumerate(guess):
                letters[(w["row"] - 1 + dr * i, w["col"] - 1 + dc * i)] = ch
        else:
            streak += 1
            if streak >= cfg["give_up"]:
                gave_up = True
                break
    solved = sum(a["guess"] == words[a["word"]]["answer"] for a in attempts)
    return {"persona": persona, "attempts": attempts, "gave_up": gave_up, "words_solved": solved}

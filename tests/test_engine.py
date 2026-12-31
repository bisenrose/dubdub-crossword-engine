import json
import random

from crossword_engine import grid as G
from crossword_engine import learner, player, puzzle_io
from crossword_engine.fakes import FakeLLM, fake_news

SAMPLE = ["T#####W##", "R#####I##", "ALBUM#C##", "I#U#E#K#M", "L#D#D#E#E",
          "E#G#ACTOR", "R#E#L###G", "##T#####E", "###SINGER"]
SAMPLE_WORDS = [("1D", 1, 1, "TRAILER"), ("2D", 1, 7, "WICKET"), ("3A", 3, 1, "ALBUM"),
                ("4D", 3, 3, "BUDGET"), ("5D", 3, 5, "MEDAL"), ("6D", 4, 9, "MERGER"),
                ("7A", 6, 5, "ACTOR"), ("8A", 9, 4, "SINGER")]


def test_numbering_matches_dubdub_sample():
    pl = [{"r": r - 1, "c": c - 1, "d": i[-1], "answer": a} for i, r, c, a in SAMPLE_WORDS]
    assert G.valid(G.from_rows(SAMPLE), pl)
    got = {p["id"] for p in G.number(pl)}
    assert got == {i for i, *_ in SAMPLE_WORDS}


def test_builder_makes_valid_8_word_grids():
    rng = random.Random(1)
    words = ["CRICKET", "WICKET", "ALBUM", "SINGER", "BUDGET", "MEDAL", "ACTOR", "TRAILER",
             "SENATE", "TARIFF", "STRIKER", "GOAL", "OSCAR", "TOUR", "VOTE", "MARKET"]
    cands = [{"answer": w, "type": rng.choice(learner.TYPES), "priority": 1.0} for w in words]
    for seed in range(5):
        g, placed, _ = G.build(cands, seed=seed)
        assert len(placed) == 8 and G.valid(g, placed)


def test_player_gives_up_after_miss_limit():
    class Blank:
        def json(self, prompt, temperature=0):
            return {"word": "", "guess": ""}
    puzzle = {"words": [{"id": i, "direction": "across" if i.endswith("A") else "down",
                         "row": r, "col": c, "answer": a, "clue": "x"} for i, r, c, a in SAMPLE_WORDS]}
    out = player.play(Blank(), "sports_fan", puzzle, [])
    assert out["gave_up"] and len(out["attempts"]) == 3 and out["words_solved"] == 0
    out = player.play(Blank(), "current_affairs_fan", puzzle, [])
    assert len(out["attempts"]) == 6


def test_learner_counts_only_attempted_words():
    m = learner.new_model()
    words = [{"id": "1A", "answer": "GOAL", "type": "body:sports"},
             {"id": "2D", "answer": "VOTE", "type": "body:current_affairs"}]
    plays = [{"persona": "sports_fan", "attempts": [{"word": "1A", "guess": "GOAL"}]}]
    learner.update(m, words, plays)
    assert m["pooled"]["in|body"] == {"a": 2.0, "b": 1.0} and m["pooled"]["out|body"] == {"a": 1.0, "b": 1.0}
    assert m["persona"]["sports_fan"]["in|body"]["a"] == 1.0
    assert m["persona"]["current_affairs_fan"]["in|body"]["a"] == 0.0


def test_bias_learns_from_overshoot():
    m = learner.new_model()
    words = [{"id": "1A", "answer": "GOAL", "type": "headline:sports"}]
    for _ in range(4):        # predicted 5.5, actually 7 every time
        learner.update(m, words, [{"persona": "current_affairs_fan", "attempts": [],
                                   "words_solved": 7}], {"current_affairs_fan": 5.5 + m["bias"]["current_affairs_fan"]})
    assert 1.0 < m["bias"]["current_affairs_fan"] <= 1.5


def test_full_fake_round_writes_valid_files(tmp_path):
    from crossword_engine import creator
    llm, state = FakeLLM(), creator.new_state()
    arts = fake_news("2026-12-20")
    puzzle, plan = creator.make_puzzle(llm, state, arts, "2026-12-20", "final-1")
    plays = [player.play(llm, p, puzzle, arts) for p in ("sports_fan", "entertainment_fan",
                                                       "current_affairs_fan")]
    data = puzzle_io.public(puzzle, plays)
    assert puzzle_io.check(data) == []
    puzzle_io.save(tmp_path / "p.json", data)
    assert json.loads((tmp_path / "p.json").read_text())["puzzle_id"] == "final-1"


def test_dubdub_checker_passes_sample_and_our_files(tmp_path):
    import check_puzzle
    from pathlib import Path
    sample = json.loads((Path(__file__).parent / "sample_puzzle.json").read_text())
    assert check_puzzle.check(sample) == []
    assert puzzle_io.check(sample) == []          # our checker agrees with theirs
    from crossword_engine import creator
    llm, state = FakeLLM(), creator.new_state()
    for i, date in enumerate(["2026-12-20", "2026-12-21", "2026-12-22"]):
        arts = fake_news(date)
        puzzle, _ = creator.make_puzzle(llm, state, arts, date, f"final-{i+1}", seed=i)
        plays = [player.play(llm, p, puzzle, arts) for p in ("sports_fan", "entertainment_fan",
                                                           "current_affairs_fan")]
        assert check_puzzle.check(puzzle_io.public(puzzle, plays)) == []


def test_clue_rule_matches_dubdub():
    from crossword_engine.creator import _gives_away
    assert _gives_away("ART", "A fresh start for the club")   # hidden inside a word
    assert not _gives_away("WICKET", "It fell on the last ball")


def test_retries_with_shorter_words_when_grid_fails():
    from crossword_engine import creator
    calls = []

    class LongThenShort(FakeLLM):
        def json(self, prompt, temperature=0.0):
            if "TASK: CANDIDATES" in prompt:
                calls.append("short" if "Prefer SHORT" in prompt else "normal")
                if calls[-1] == "normal":
                    return {"entries": []}       # first pass: nothing usable
            return super().json(prompt, temperature)

    arts = fake_news("2026-12-18")
    puzzle, _ = creator.make_puzzle(LongThenShort(), creator.new_state(), arts, "2026-12-18", "r", seed=0)
    assert "short" in calls and len(puzzle["words"]) == 8

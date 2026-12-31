"""One command for the whole assignment.

  python run.py train --dates 2026-12-15 2026-12-16 2026-12-17 2026-12-18 2026-12-19
  python run.py final --dates 2026-12-30 2026-12-31 2027-01-02
  add --fake to run offline with stand-in news and LLM (for testing)

train: 5 rounds; after each, the creator reads the plays and updates its own state.
final: the trained creator, frozen, on unseen days -> the 3 puzzles to submit.
"""
import argparse
import json
import shutil

from crossword_engine import creator, player, puzzle_io
from crossword_engine.config import OUT, PERSONAS, STATE, TARGET
from crossword_engine.learner import band_distance


def tools(fake):
    if fake:
        from crossword_engine.fakes import FakeLLM, fake_news
        return FakeLLM(), FakeLLM(), fake_news
    from crossword_engine.llm import GeminiLLM
    from crossword_engine.news import fetch_day
    # separate clients: the player never shares anything with the creator
    return GeminiLLM(), GeminiLLM(), fetch_day


def play_all(player_llm, puzzle, articles):
    return [player.play(player_llm, p, puzzle, articles) for p in PERSONAS]


def summary(plays):
    solved = {p["persona"]: p["words_solved"] for p in plays}
    return {"solved": solved,
            "gave_up": {p["persona"]: p["gave_up"] for p in plays},
            "in_target": sum(TARGET[0] <= v <= TARGET[1] for v in solved.values()),
            "distance_from_target": round(sum(band_distance(v) for v in solved.values()), 2)}


def write_log(entries, path_md, title):
    lines = [f"# {title}", "",
             f"Target: each persona solves {TARGET[0]}-{TARGET[1]} of 8. "
             "Distance = words outside the target band, summed over the three personas.", "",
             "| Round | News date | Sports | Entertainment | Current affairs | In target | Distance |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for e in entries:
        s = e["result"]["solved"]
        lines.append(f"| {e['label']} | {e['date']} | {s['sports_fan']} | {s['entertainment_fan']} | "
                     f"{s['current_affairs_fan']} | {e['result']['in_target']}/3 | {e['result']['distance_from_target']} |")
    for e in entries:
        pl = e["plan"]
        lines += ["", f"## {e['label']} ({e['date']})", "",
                  f"- Puzzle chosen: " + (f"best of {pl['grids_compared']} valid grids" if pl["predicted_solves"]
                                          else "first grid that fits (no learned state yet: baseline)"),
                  f"- Word mix: {pl['mix']}",
                  f"- Words the creator's own test-solve got, from each persona's view: {pl['test_solved']}",
                  f"- Predicted solves: {pl['predicted_solves'] or '-'}; chance of 5-6: {pl['chance_on_target'] or '-'}",
                  f"- Actual solves: {e['result']['solved']}; gave up: {e['result']['gave_up']}"]
        ch = e.get("changes")
        if ch:
            lines += [f"- What the creator changed after this round: {ch['change_summary']}",
                      f"  - Diagnosis: {ch['diagnosis']}",
                      f"  - Learned solve rates (view|test-solve got it): {ch['rates_before']['pooled']} -> {ch['solve_rates']['pooled']}",
                      f"  - Per-persona correction (actual minus simulated): {ch['solve_rates']['bias']}",
                      f"  - Guidelines added: {ch['guidelines_added'] or 'none'}",
                      f"  - Guidelines dropped: {ch['guidelines_dropped'] or 'none'}"]
    path_md.parent.mkdir(parents=True, exist_ok=True)
    path_md.write_text("\n".join(lines) + "\n")


def train(args):
    creator_llm, player_llm, news = tools(args.fake)
    state = creator.new_state()
    log = []
    STATE.mkdir(exist_ok=True)
    for i, date in enumerate(args.dates, start=1):
        state["round"] = i
        articles = news(date)
        puzzle, plan = creator.make_puzzle(creator_llm, state, articles, date, f"round-{i}", seed=i)
        plays = play_all(player_llm, puzzle, articles)
        puzzle_io.save(OUT / "train" / f"round-{i}.json", puzzle_io.public(puzzle, plays))
        changes = creator.learn(creator_llm, state, puzzle, plays, plan)
        log.append({"label": f"Round {i}", "date": date, "plan": plan,
                    "result": summary(plays), "changes": changes})
        (STATE / f"creator_state_after_round_{i}.json").write_text(json.dumps(state, indent=1))
        print(f"round {i} {date}: {summary(plays)['solved']}")
    (STATE / "creator_state.json").write_text(json.dumps(state, indent=1))
    (OUT / "improvement_log.json").write_text(json.dumps(log, indent=1))
    write_log(log, OUT / "improvement_log.md", "Improvement log (training, 5 rounds)")


def final(args):
    creator_llm, player_llm, news = tools(args.fake)
    state = json.loads((STATE / "creator_state.json").read_text())   # frozen: no learning
    log = []
    for i, date in enumerate(args.dates, start=1):
        articles = news(date)
        puzzle, plan = creator.make_puzzle(creator_llm, state, articles, date, f"final-{i}", seed=100 + i)
        plays = play_all(player_llm, puzzle, articles)
        puzzle_io.save(OUT / "final" / f"final-{i}.json", puzzle_io.public(puzzle, plays))
        log.append({"label": f"Final {i}", "date": date, "plan": plan, "result": summary(plays)})
        print(f"final {i} {date}: {summary(plays)['solved']}")
    (OUT / "final_log.json").write_text(json.dumps(log, indent=1))
    write_log(log, OUT / "final_log.md", "Final run (frozen creator, unseen days)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["train", "final"])
    ap.add_argument("--dates", nargs="+", required=True)
    ap.add_argument("--fake", action="store_true", help="offline stand-ins for testing")
    a = ap.parse_args()
    if a.mode == "train" and len(a.dates) != 5:
        ap.error("train needs 5 dates")
    if a.mode == "final" and len(a.dates) != 3:
        ap.error("final needs 3 dates")
    if a.mode == "train" and OUT.exists():
        shutil.rmtree(OUT)
    train(a) if a.mode == "train" else final(a)

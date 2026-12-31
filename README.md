# News crossword engine that learns

Two agents: a **creator** that turns one day's Guardian news into a 9×9 crossword of 8
connected words, and a fixed **player** that solves it as three personas. After each round
the creator reads how each persona played and updates itself, with no human step in between.

## How it works

**Creator** (`crossword_engine/creator.py`)
1. Reads the day's articles (sport, entertainment, current affairs) from the Guardian API.
2. Asks Gemini for answer/clue pairs, then keeps only answers that appear verbatim in that
   day's article, with clues that don't contain the answer.
3. Tags each word with a type: its topic, and its tier: `headline` (the answer is in one of
   the day's headlines, which every persona reads) or `body` (only in full text, which only
   that topic's fan reads).
4. Picks how many words of each type to use (from round 2, using what it has learned), then
   fits exactly 8 connected words into the grid with a deterministic search (`grid.py`).
   LLMs are unreliable at grid geometry, so the grid is never left to the model.

**Player** (`crossword_engine/player.py`): fixed prompt, temperature 0.2, no memory between
puzzles, never sees answers. Each persona reads full articles on its own topic and only
headlines for the rest. It picks which clue to try next, one at a time. Like a crossword app
with auto-check, it is told whether a guess was accepted, and accepted letters show in the
grid. The referee stops it after 3 / 4 / 6 misses in a row.

**Self-improvement** (`learner.py`, `creator.learn`): two parts.
- *Solve model:* Beta estimates of the chance a persona solves a word, by whether the word is
  on its own topic and by tier, counting only words it actually attempted.
- *Mix choice:* before each puzzle it simulates every persona (easiest first, miss streaks,
  give-up limits) for every possible mix of word types and picks the mix whose expected solves
  land in 5–6 for all three.
- *Clue guidelines:* Gemini reads the per-word results and rewrites up to 6 clue-writing rules.

Everything the creator learns lives in `state/creator_state.json`. Round 1 starts with no
learned state (free word choice), which is the baseline the log compares against.

## Run it (GitHub Actions)

1. Add repository secrets: `GEMINI_API_KEY` and `GUARDIAN_API_KEY`
   (free key from open-platform.theguardian.com).
2. Actions → **crossword** → Run workflow:
   - mode `train`, dates: 5 different days, e.g. `2026-12-15 2026-12-16 2026-12-17 2026-12-18 2026-12-19`
   - then mode `final`, dates: 3 unseen days including the day before you submit,
     e.g. `2026-12-30 2026-12-31 2027-01-02`
3. Results are committed to the repo: `outputs/` and `state/`.

## Run it locally

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...  GUARDIAN_API_KEY=...
python run.py train --dates 2026-12-15 2026-12-16 2026-12-17 2026-12-18 2026-12-19
python run.py final --dates 2026-12-30 2026-12-31 2027-01-02
python run.py train --fake --dates 2026-12-15 2026-12-16 2026-12-17 2026-12-18 2026-12-19  # offline test
python -m pytest -q tests
```

## Outputs

| File | What it is |
| --- | --- |
| `outputs/final/final-1.json` … `final-3.json` | The 3 submitted puzzles, with how each persona played |
| `outputs/improvement_log.md` (+ `.json`) | Written by the code: per round, words solved by each persona and what the creator changed |
| `outputs/final_log.md` | Results of the frozen creator on unseen days |
| `outputs/train/round-*.json` | The 5 training puzzles |
| `state/creator_state_after_round_*.json` | The creator's state after each round |

Every puzzle file is checked before it is saved, by our own checker and by dubdub's
`check_puzzle.py` (in the repo root). The workflow runs `check_puzzle.py` on every file again.

Article text is cached in `data/` during a run but not committed, since it is Guardian content.

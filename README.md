# News crossword engine that learns

Two agents: a **creator** that turns one day's Guardian news into a 9×9 crossword of 8
connected words, and a fixed **player** that solves it as three personas. After each round
the creator reads how each persona played and updates itself, with no human step in between.

## How it works

**Creator** (`crossword_engine/creator.py`)
1. Reads the day's articles (sport, entertainment, current affairs) from the Guardian API.
2. Asks Gemini for answer/clue pairs, then keeps only answers that appear verbatim in that
   day's article, with clues that don't contain the answer.
3. **Test-solves its own clues**, blind (clue and letter count only): once seeing only the
   day's headlines, and once also seeing the full articles of the word's topic. Those are the
   two views a persona can have of a word: a fan of that topic reads the article, everyone else
   sees just the headlines.
4. Fits exactly 8 connected words into the grid with a deterministic search (`grid.py`).
   LLMs are unreliable at grid geometry, so the grid is never left to the model. From round 2
   it builds about 120 valid grids, steering the search toward promising words, and publishes
   the one most likely to put every persona on 5–6.

**Player** (`crossword_engine/player.py`): fixed prompt, temperature 0.2, no memory between
puzzles, never sees answers. Each persona reads full articles on its own topic and only
headlines for the rest. It picks which clue to try next, one at a time. Like a crossword app
with auto-check, it is told whether a guess was accepted, and accepted letters show in the
grid. The referee stops it after 3 / 4 / 6 misses in a row.

**Self-improvement** (`learner.py`, `creator.learn`): three parts.
- *Solve model:* for each persona view (own topic or not) and test-solve result (the creator
  got it or not), a Beta estimate of the chance a persona solves the word, counting only words
  it actually attempted. Kept pooled and per persona, with older rounds discounted (×0.7).
- *Correction:* per persona, a learned offset for how far predictions were off on average
  (the test-solve sees no crossing letters; the persona does).
- *Clue guidelines:* Gemini reads the per-word results and edits the clue-writing rules (two
  fixed rules plus up to 4 of its own, at most 2 changes per round so each can be judged).

Why the test-solve: a first version predicted from word type only (topic, and whether the
answer is in a headline). Within one type some clues are easy and some impossible, so every
prediction sat near 50–90% and even the best mix of types gave each persona only about a 63%
chance of 5–6. The test-solve sorts words into "probably solved" and "probably not" for each
view, which makes the predictions sharper.

Everything the creator learns lives in `state/creator_state.json`. Round 1 starts with no
learned state (it takes the first grid that fits), which is the baseline the log compares against.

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

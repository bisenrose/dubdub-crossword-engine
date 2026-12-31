# Improvement log (training, 5 rounds)

Target: each persona solves 5-6 of 8. Distance = words outside the target band, summed over the three personas.

| Round | News date | Sports | Entertainment | Current affairs | In target | Distance |
| --- | --- | --- | --- | --- | --- | --- |
| Round 1 | 2026-12-15 | 3 | 3 | 6 | 1/3 | 4.0 |
| Round 2 | 2026-12-16 | 4 | 7 | 5 | 1/3 | 2.0 |
| Round 3 | 2026-12-17 | 5 | 7 | 6 | 2/3 | 1.0 |
| Round 4 | 2026-12-18 | 5 | 3 | 5 | 2/3 | 2.0 |
| Round 5 | 2026-12-19 | 4 | 4 | 5 | 1/3 | 2.0 |

## Round 1 (2026-12-15)

- Puzzle chosen: first grid that fits (no learned state yet: baseline)
- Word mix: {'body:current_affairs': 5, 'headline:entertainment': 1, 'body:entertainment': 2}
- Words the creator's own test-solve got, from each persona's view: {'sports_fan': 3, 'entertainment_fan': 4, 'current_affairs_fan': 5}
- Predicted solves: -; chance of 5-6: -
- Actual solves: {'sports_fan': 3, 'entertainment_fan': 3, 'current_affairs_fan': 6}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Added a guideline to make entertainment and body-text clues more direct.
  - Diagnosis: The sports_fan and entertainment_fan personas struggled, scoring only 3/8 each, while current_affairs_fan scored 6/8 and was on target. Entertainment and body-text clues like MAHMOOD, ACAS, PALIN, and SPARROW proved too difficult because they required reading full articles that these personas skipped, or featured overly obscure phrasing.
  - Learned solve rates (view|test-solve got it): {'in|yes': 0.5, 'in|no': 0.5, 'out|yes': 0.5, 'out|no': 0.5} -> {'in|yes': 0.88, 'in|no': 0.25, 'out|yes': 0.75, 'out|no': 0.17}
  - Per-persona correction (actual minus simulated): {'sports_fan': 0.0, 'entertainment_fan': 0.0, 'current_affairs_fan': 0.0}
  - Guidelines added: ['Make entertainment and body-text clues more direct to help personas solve words outside their primary reading topics.']
  - Guidelines dropped: none

## Round 2 (2026-12-16)

- Puzzle chosen: best of 120 valid grids
- Word mix: {'headline:entertainment': 1, 'headline:sports': 1, 'body:entertainment': 3, 'headline:current_affairs': 1, 'body:current_affairs': 2}
- Words the creator's own test-solve got, from each persona's view: {'sports_fan': 6, 'entertainment_fan': 6, 'current_affairs_fan': 5}
- Predicted solves: {'sports_fan': 5.3, 'entertainment_fan': 5.2, 'current_affairs_fan': 5.0}; chance of 5-6: {'sports_fan': 0.76, 'entertainment_fan': 0.73, 'current_affairs_fan': 0.63}
- Actual solves: {'sports_fan': 4, 'entertainment_fan': 7, 'current_affairs_fan': 5}; gave up: {'sports_fan': True, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Added a guideline to slightly obfuscate body-text and entertainment clues to balance the entertainment_fan's high score.
  - Diagnosis: The entertainment_fan found the puzzle too easy (7/8) because body clues were too straightforward, while the sports_fan struggled (4/8) and gave up before trying the final word. Current affairs remained on target at 5/8.
  - Learned solve rates (view|test-solve got it): {'in|yes': 0.88, 'in|no': 0.25, 'out|yes': 0.75, 'out|no': 0.17} -> {'in|yes': 0.92, 'in|no': 0.23, 'out|yes': 0.71, 'out|no': 0.26}
  - Per-persona correction (actual minus simulated): {'sports_fan': -0.32, 'entertainment_fan': 0.45, 'current_affairs_fan': 0.0}
  - Guidelines added: ['Add slight obfuscation or metaphor to body-text and entertainment clues to prevent them from being too easily solved by non-target personas.']
  - Guidelines dropped: none

## Round 3 (2026-12-17)

- Puzzle chosen: best of 120 valid grids
- Word mix: {'body:sports': 2, 'body:entertainment': 3, 'body:current_affairs': 1, 'headline:current_affairs': 1, 'headline:sports': 1}
- Words the creator's own test-solve got, from each persona's view: {'sports_fan': 6, 'entertainment_fan': 6, 'current_affairs_fan': 6}
- Predicted solves: {'sports_fan': 4.9, 'entertainment_fan': 6.1, 'current_affairs_fan': 5.5}; chance of 5-6: {'sports_fan': 0.71, 'entertainment_fan': 0.7, 'current_affairs_fan': 0.6}
- Actual solves: {'sports_fan': 5, 'entertainment_fan': 7, 'current_affairs_fan': 6}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Strengthened the obfuscation guideline for entertainment and body-text clues to target the entertainment_fan's high score.
  - Diagnosis: The entertainment_fan scored too high at 7/8, largely because entertainment and body clues remain too accessible. Specifically, MARLEY and GIUFFRE were solved or missed due to clarity issues, but entertainment clues overall need more obfuscation to lower the entertainment_fan's score back down to the 5-6 target range.
  - Learned solve rates (view|test-solve got it): {'in|yes': 0.92, 'in|no': 0.23, 'out|yes': 0.71, 'out|no': 0.26} -> {'in|yes': 0.94, 'in|no': 0.27, 'out|yes': 0.7, 'out|no': 0.36}
  - Per-persona correction (actual minus simulated): {'sports_fan': -0.3, 'entertainment_fan': 0.68, 'current_affairs_fan': 0.12}
  - Guidelines added: ["Add stronger obfuscation and remove direct biographical identifiers to entertainment and body-text clues to reduce the entertainment_fan's score."]
  - Guidelines dropped: ['Add slight obfuscation or metaphor to body-text and entertainment clues to prevent them from being too easily solved by non-target personas.']

## Round 4 (2026-12-18)

- Puzzle chosen: best of 120 valid grids
- Word mix: {'headline:sports': 1, 'body:sports': 3, 'headline:current_affairs': 1, 'body:current_affairs': 2, 'headline:entertainment': 1}
- Words the creator's own test-solve got, from each persona's view: {'sports_fan': 6, 'entertainment_fan': 4, 'current_affairs_fan': 6}
- Predicted solves: {'sports_fan': 5.3, 'entertainment_fan': 5.5, 'current_affairs_fan': 6.0}; chance of 5-6: {'sports_fan': 0.76, 'entertainment_fan': 0.57, 'current_affairs_fan': 0.59}
- Actual solves: {'sports_fan': 5, 'entertainment_fan': 3, 'current_affairs_fan': 5}; gave up: {'sports_fan': True, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Softened the obfuscation guideline for body-text and entertainment clues to help the entertainment_fan recover from the previous round's overly difficult drop.
  - Diagnosis: The entertainment_fan dropped to 3/8 because body-text and entertainment clues were made too obscure, failing to bridge the gap for non-readers. Meanwhile, sports_fan and current_affairs_fan hit the 5/8 target, showing that headline and specific contextual clues worked well.
  - Learned solve rates (view|test-solve got it): {'in|yes': 0.94, 'in|no': 0.27, 'out|yes': 0.7, 'out|no': 0.36} -> {'in|yes': 0.95, 'in|no': 0.31, 'out|yes': 0.67, 'out|no': 0.22}
  - Per-persona correction (actual minus simulated): {'sports_fan': -0.38, 'entertainment_fan': 0.05, 'current_affairs_fan': -0.12}
  - Guidelines added: ['Add moderate contextual hints to body-text clues to prevent them from becoming overly obscure while maintaining a balanced difficulty.']
  - Guidelines dropped: ["Add stronger obfuscation and remove direct biographical identifiers to entertainment and body-text clues to reduce the entertainment_fan's score."]

## Round 5 (2026-12-19)

- Puzzle chosen: best of 120 valid grids
- Word mix: {'body:entertainment': 1, 'headline:current_affairs': 1, 'body:current_affairs': 2, 'headline:sports': 4}
- Words the creator's own test-solve got, from each persona's view: {'sports_fan': 6, 'entertainment_fan': 6, 'current_affairs_fan': 7}
- Predicted solves: {'sports_fan': 5.0, 'entertainment_fan': 5.2, 'current_affairs_fan': 5.2}; chance of 5-6: {'sports_fan': 0.8, 'entertainment_fan': 0.62, 'current_affairs_fan': 0.6}
- Actual solves: {'sports_fan': 4, 'entertainment_fan': 4, 'current_affairs_fan': 5}; gave up: {'sports_fan': True, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Refined the body-text clue guideline to add clearer contextual anchors without increasing obscurity, aiming to help struggling personas.
  - Diagnosis: Sports_fan and entertainment_fan struggled, both scoring 4/8, while current_affairs_fan hit the target with 5/8. Several body and headline clues (like CHARLES, CHIMNEY, and ARTEX) proved too obscure for non-topic readers, causing incorrect guesses or give-ups.
  - Learned solve rates (view|test-solve got it): {'in|yes': 0.95, 'in|no': 0.31, 'out|yes': 0.67, 'out|no': 0.22} -> {'in|yes': 0.96, 'in|no': 0.26, 'out|yes': 0.6, 'out|no': 0.19}
  - Per-persona correction (actual minus simulated): {'sports_fan': -0.62, 'entertainment_fan': -0.25, 'current_affairs_fan': -0.18}
  - Guidelines added: ['Provide clearer contextual anchors and more recognizable framing for current affairs and body-text clues to reduce excessive give-ups.']
  - Guidelines dropped: ['Add moderate contextual hints to body-text clues to prevent them from becoming overly obscure while maintaining a balanced difficulty.']

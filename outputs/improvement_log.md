# Improvement log (training, 5 rounds)

Target: each persona solves 5-6 of 8. Distance = words outside the target band, summed over the three personas.

| Round | News date | Sports | Entertainment | Current affairs | In target | Distance |
| --- | --- | --- | --- | --- | --- | --- |
| Round 1 | 2026-12-15 | 5 | 5 | 6 | 3/3 | 0.0 |
| Round 2 | 2026-12-16 | 4 | 6 | 7 | 1/3 | 2.0 |
| Round 3 | 2026-12-17 | 8 | 5 | 5 | 2/3 | 2.0 |
| Round 4 | 2026-12-18 | 6 | 5 | 5 | 3/3 | 0.0 |
| Round 5 | 2026-12-19 | 4 | 3 | 4 | 0/3 | 4 |

## Round 1 (2026-12-15)

- Mix used: none (no learned state yet: free choice)
- Predicted solves: -
- Actual solves: {'sports_fan': 5, 'entertainment_fan': 5, 'current_affairs_fan': 6}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: No guideline changes needed as all personas successfully met the target score range.
  - Diagnosis: The personas performed well, all hitting the target range of 5-6 solved words. FALCONS and SHARD were solved by sports and entertainment fans respectively via body text access, while ASLEF and LOWELL were correctly restricted to the current affairs fan because they appeared only in the body of a current affairs article.
  - Pooled solve rates: {'in|headline': 0.5, 'in|body': 0.5, 'out|headline': 0.5, 'out|body': 0.5} -> {'in|headline': 0.8, 'in|body': 0.86, 'out|headline': 0.75, 'out|body': 0.33}
  - Per-persona correction (actual minus simulated): {'sports_fan': 0.0, 'entertainment_fan': 0.0, 'current_affairs_fan': 0.0}
  - Guidelines added: none
  - Guidelines dropped: none

## Round 2 (2026-12-16)

- Mix used: {'headline:sports': 4, 'body:sports': 1, 'body:entertainment': 2, 'body:current_affairs': 1}
- Predicted solves: {'sports_fan': 5.6, 'entertainment_fan': 5.5, 'current_affairs_fan': 5.3}
- Actual solves: {'sports_fan': 4, 'entertainment_fan': 6, 'current_affairs_fan': 7}; gave up: {'sports_fan': True, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Added a guideline to make current affairs body clues more subtle to lower the current affairs fan's score.
  - Diagnosis: Current affairs fan scored 7/8 (too easy), largely because body-text clues like MISSION were easily guessable. Meanwhile, sports fan struggled at 4/8, partially due to obscure body clues like INFANTINO and misdirections on MYSHKIN which failed across all personas.
  - Pooled solve rates: {'in|headline': 0.8, 'in|body': 0.86, 'out|headline': 0.75, 'out|body': 0.33} -> {'in|headline': 0.88, 'in|body': 0.68, 'out|headline': 0.88, 'out|body': 0.36}
  - Per-persona correction (actual minus simulated): {'sports_fan': -0.8, 'entertainment_fan': 0.25, 'current_affairs_fan': 0.85}
  - Guidelines added: ['Make body-text clues for current affairs more subtle and context-dependent to reduce easy solves.', 'Keep sports headline clues direct and clear so the sports fan can reliably hit the target score.']
  - Guidelines dropped: none

## Round 3 (2026-12-17)

- Mix used: {'headline:sports': 3, 'headline:current_affairs': 1, 'body:sports': 4}
- Predicted solves: {'sports_fan': 5.1, 'entertainment_fan': 5.2, 'current_affairs_fan': 6.4}
- Actual solves: {'sports_fan': 8, 'entertainment_fan': 5, 'current_affairs_fan': 5}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Added a guideline to make sports body-text clues slightly more obscure to lower the sports fan's score back down to the target range.
  - Diagnosis: The sports_fan scored 8/8, which is above the 5-6 target, driven by too many easy sports body and headline clues. Meanwhile, entertainment_fan and current_affairs_fan both hit the target cleanly at 5/8, showing that the current affairs adjustment from last round worked well.
  - Pooled solve rates: {'in|headline': 0.88, 'in|body': 0.68, 'out|headline': 0.88, 'out|body': 0.36} -> {'in|headline': 0.9, 'in|body': 0.79, 'out|headline': 0.92, 'out|body': 0.32}
  - Per-persona correction (actual minus simulated): {'sports_fan': 0.65, 'entertainment_fan': 0.15, 'current_affairs_fan': 0.15}
  - Guidelines added: ["Make sports body-text clues slightly more obscure and less direct to reduce the sports fan's overall score."]
  - Guidelines dropped: none

## Round 4 (2026-12-18)

- Mix used: {'headline:sports': 1, 'headline:entertainment': 1, 'headline:current_affairs': 1, 'body:sports': 2, 'body:entertainment': 2, 'body:current_affairs': 1}
- Predicted solves: {'sports_fan': 5.7, 'entertainment_fan': 5.3, 'current_affairs_fan': 5.2}
- Actual solves: {'sports_fan': 6, 'entertainment_fan': 5, 'current_affairs_fan': 5}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Maintained the current set of guidelines as all personas achieved the target scores.
  - Diagnosis: The current guidelines successfully kept all three personas within the target range of 5 or 6 correct solves. Sports fan scored 6, while both entertainment and current affairs fans scored 5.
  - Pooled solve rates: {'in|headline': 0.9, 'in|body': 0.79, 'out|headline': 0.92, 'out|body': 0.32} -> {'in|headline': 0.91, 'in|body': 0.85, 'out|headline': 0.83, 'out|body': 0.36}
  - Per-persona correction (actual minus simulated): {'sports_fan': 0.8, 'entertainment_fan': -0.0, 'current_affairs_fan': 0.05}
  - Guidelines added: none
  - Guidelines dropped: none

## Round 5 (2026-12-19)

- Mix used: {'headline:current_affairs': 3, 'body:sports': 1, 'body:entertainment': 3, 'body:current_affairs': 1} (missed by 1 words)
- Predicted solves: {'sports_fan': 5.3, 'entertainment_fan': 5.7, 'current_affairs_fan': 5.3}
- Actual solves: {'sports_fan': 4, 'entertainment_fan': 3, 'current_affairs_fan': 4}; gave up: {'sports_fan': True, 'entertainment_fan': True, 'current_affairs_fan': False}
- What the creator changed after this round: Added a guideline to make entertainment and current affairs body-text clues slightly more accessible to help raise the struggling personas back into the target score range.
  - Diagnosis: All three personas struggled this round, falling below the target range with scores of 4, 3, and 4 due to overly obscure body-text clues. While current affairs headline clues (GLASGOW, BURNHAM) and the sports headline/solved clues worked well, body clues like TINASHE, DETOUR, and NEVIS were too difficult for their respective fans to deduce.
  - Pooled solve rates: {'in|headline': 0.91, 'in|body': 0.85, 'out|headline': 0.83, 'out|body': 0.36} -> {'in|headline': 0.9, 'in|body': 0.65, 'out|headline': 0.86, 'out|body': 0.33}
  - Per-persona correction (actual minus simulated): {'sports_fan': 0.15, 'entertainment_fan': -1.35, 'current_affairs_fan': -0.6}
  - Guidelines added: ['Make entertainment and current affairs body-text clues slightly more accessible and direct to help personas reach the target solve rate.']
  - Guidelines dropped: none

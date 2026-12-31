# Improvement log (training, 5 rounds)

Target: each persona solves 5-6 of 8. Distance = words outside the target band, summed over the three personas.

| Round | News date | Sports | Entertainment | Current affairs | In target | Distance |
| --- | --- | --- | --- | --- | --- | --- |
| Round 1 | 2026-12-15 | 3 | 3 | 7 | 0/3 | 5 |
| Round 2 | 2026-12-16 | 6 | 6 | 6 | 3/3 | 0.0 |
| Round 3 | 2026-12-17 | 8 | 5 | 5 | 2/3 | 2.0 |
| Round 4 | 2026-12-18 | 7 | 6 | 7 | 1/3 | 2.0 |
| Round 5 | 2026-12-19 | 6 | 6 | 8 | 2/3 | 2.0 |

## Round 1 (2026-12-15)

- Mix used: none (no learned state yet: free choice)
- Predicted solves: -
- Actual solves: {'sports_fan': 3, 'entertainment_fan': 3, 'current_affairs_fan': 7}; gave up: {'sports_fan': False, 'entertainment_fan': True, 'current_affairs_fan': False}
- What the creator changed after this round: Refined guidelines to ensure body clues are distinct and headline clues reliably map to actual headline text to help non-target personas guess correctly.
  - Diagnosis: Current_affairs_fan performed well (7/8), while sports_fan and entertainment_fan struggled (3/8 each) because the body clues for current affairs and entertainment required too much niche inference outside their chosen full-read domains. When limited to headlines, personas missed body-only words entirely or guessed incorrectly due to vague paraphrasing.
  - Solve-rate estimates: {'in|headline': 0.5, 'in|body': 0.5, 'out|headline': 0.5, 'out|body': 0.5} -> {'in|headline': 0.67, 'in|body': 0.89, 'out|headline': 0.75, 'out|body': 0.27}
  - Guidelines added: ['For headline words, ensure the headline explicitly contains or strongly implies the answer term.', 'For body words, make the factual detail distinct enough to point uniquely to the answer without requiring obscure background knowledge.', 'Avoid overly vague synonyms that lead non-expert personas to guess common false positives.']
  - Guidelines dropped: none

## Round 2 (2026-12-16)

- Mix used: {'headline:entertainment': 6, 'headline:current_affairs': 1, 'body:entertainment': 1} (missed by 3 words)
- Predicted solves: {'sports_fan': 5.4, 'entertainment_fan': 5.6, 'current_affairs_fan': 5.4}
- Actual solves: {'sports_fan': 6, 'entertainment_fan': 6, 'current_affairs_fan': 6}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Strengthened body word clues with more prominent contextual anchors to help non-expert personas identify them correctly.
  - Diagnosis: The body words WADE and DERRICK were missed by almost all personas because they relied on body text details that lacked prominent contextual anchors for non-experts. Conversely, headline words were easily solved across all personas due to clear headline visibility.
  - Solve-rate estimates: {'in|headline': 0.67, 'in|body': 0.89, 'out|headline': 0.75, 'out|body': 0.27} -> {'in|headline': 0.89, 'in|body': 0.73, 'out|headline': 0.94, 'out|body': 0.21}
  - Guidelines added: ['Every clue must state a specific, unique fact from the source article.', 'Never put the answer, or a direct form of it, in the clue text.', 'For headline words, ensure the headline explicitly contains the answer term.', 'For body words, include a strong contextual anchor (such as a unique organization name or specific event) to prevent false positives.', 'Avoid overly vague synonyms that lead non-expert personas to guess common words.']
  - Guidelines dropped: ['Every clue must state a fact from the article it comes from, in your own words.', 'Never put the answer, or an obvious form of it, in the clue.', 'For headline words, ensure the headline explicitly contains or strongly implies the answer term.', 'For body words, make the factual detail distinct enough to point uniquely to the answer without requiring obscure background knowledge.', 'Avoid overly vague synonyms that lead non-expert personas to guess common false positives.']

## Round 3 (2026-12-17)

- Mix used: {'headline:sports': 1, 'headline:entertainment': 2, 'headline:current_affairs': 2, 'body:sports': 1, 'body:entertainment': 1, 'body:current_affairs': 1}
- Predicted solves: {'sports_fan': 5.8, 'entertainment_fan': 5.7, 'current_affairs_fan': 5.7}
- Actual solves: {'sports_fan': 8, 'entertainment_fan': 5, 'current_affairs_fan': 5}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Added a guideline to ensure body clues incorporate broader contextual framing to help non-expert personas.
  - Diagnosis: The sports_fan solved all words because they read sports full articles and correctly guessed or knew the rest, while the entertainment_fan and current_affairs_fan struggled on body words and specific headline clues due to lack of contextual anchors or overly obscure facts outside their reading scope.
  - Solve-rate estimates: {'in|headline': 0.89, 'in|body': 0.73, 'out|headline': 0.94, 'out|body': 0.21} -> {'in|headline': 0.93, 'in|body': 0.79, 'out|headline': 0.85, 'out|body': 0.28}
  - Guidelines added: ['For body words, include a strong contextual anchor such as a unique organization name or specific event.', 'Ensure non-headline clues incorporate broader contextual framing so non-expert personas can deduce answers from general knowledge if they only read headlines.']
  - Guidelines dropped: ['For body words, include a strong contextual anchor (such as a unique organization name or specific event) to prevent false positives.']

## Round 4 (2026-12-18)

- Mix used: {'headline:sports': 2, 'headline:entertainment': 2, 'headline:current_affairs': 1, 'body:sports': 1, 'body:entertainment': 1, 'body:current_affairs': 1}
- Predicted solves: {'sports_fan': 5.7, 'entertainment_fan': 5.7, 'current_affairs_fan': 5.6}
- Actual solves: {'sports_fan': 7, 'entertainment_fan': 6, 'current_affairs_fan': 7}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Refined body and headline clue balance to prevent accidental cross-persona solves and ensure fairer difficulty.
  - Diagnosis: The puzzle was generally too easy for sports_fan and current_affairs_fan because body clues lacked sufficient ambiguity or relied on accessible general knowledge. Meanwhile, entertainment_fan missed LAST because the contextual anchor was insufficiently prominent in headline-only scanning, and current_affairs_fan missed YUJA because the headline-only constraint blocked the surname context.
  - Solve-rate estimates: {'in|headline': 0.93, 'in|body': 0.79, 'out|headline': 0.85, 'out|body': 0.28} -> {'in|headline': 0.95, 'in|body': 0.76, 'out|headline': 0.86, 'out|body': 0.35}
  - Guidelines added: ['Avoid overly obscure cultural references in body clues so non-expert personas skimming headlines can still deduce answers.', 'Ensure headline-only personas have enough semantic overlap in body clues to bridge the gap without reading the full text.']
  - Guidelines dropped: ['Avoid overly vague synonyms that lead non-expert personas to guess common words.', 'Ensure non-headline clues incorporate broader contextual framing so non-expert personas can deduce answers from general knowledge if they only read headlines.']

## Round 5 (2026-12-19)

- Mix used: {'headline:sports': 2, 'headline:entertainment': 2, 'body:sports': 1, 'body:entertainment': 1, 'body:current_affairs': 2}
- Predicted solves: {'sports_fan': 5.4, 'entertainment_fan': 5.4, 'current_affairs_fan': 5.6}
- Actual solves: {'sports_fan': 6, 'entertainment_fan': 6, 'current_affairs_fan': 8}; gave up: {'sports_fan': False, 'entertainment_fan': False, 'current_affairs_fan': False}
- What the creator changed after this round: Adjusted body clue difficulty to prevent over-solving by non-target personas while preserving semantic bridges.
  - Diagnosis: Current_affairs_fan solved all 8 words because body words like ARTEX and ALLEN were too easy to deduce from context alone, exceeding the target of 5-6 solves per persona. Conversely, sports_fan and entertainment_fan performed well at 6/8 each, but some body clues lacked sufficient semantic bridges for headline-only readers.
  - Solve-rate estimates: {'in|headline': 0.95, 'in|body': 0.76, 'out|headline': 0.86, 'out|body': 0.35} -> {'in|headline': 0.96, 'in|body': 0.81, 'out|headline': 0.89, 'out|body': 0.38}
  - Guidelines added: ['Make body clues slightly more abstract to prevent non-target personas from guessing them too easily while maintaining semantic bridges.']
  - Guidelines dropped: ['Avoid overly obscure cultural references in body clues so non-expert personas skimming headlines can still deduce answers.']

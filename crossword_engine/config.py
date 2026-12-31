"""Fixed settings from the brief. Nothing here is changed by the learning loop."""
from pathlib import Path

SIZE = 9            # 9x9 grid
N_WORDS = 8         # exactly 8 connected words
MIN_LEN, MAX_LEN = 3, 9
TARGET = (5, 6)     # each persona should solve 5 or 6 of the 8 words

TOPICS = ("sports", "entertainment", "current_affairs")

# Player personas: which topics they read in full (headlines only for everything else),
# and how many misses in a row make them give up.
PERSONAS = {
    "sports_fan": {"domains": {"sports"}, "give_up": 3,
                   "about": "a sports fan who follows cricket, football and other sports"},
    "entertainment_fan": {"domains": {"entertainment"}, "give_up": 4,
                          "about": "an entertainment fan who follows films, music and celebrities"},
    "current_affairs_fan": {"domains": {"current_affairs"}, "give_up": 6,
                            "about": "a current affairs fan who follows politics, business and tech"},
}

# Guardian sections that feed each topic.
SECTIONS = {
    "sports": ["sport", "football"],
    "entertainment": ["film", "music", "culture", "tv-and-radio", "stage", "books"],
    "current_affairs": ["politics", "world", "business", "technology", "uk-news", "us-news",
                        "environment", "global-development"],
}

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"          # cached news, so creator and player see the same day's pool
OUT = ROOT / "outputs"        # puzzles and the improvement log
STATE = ROOT / "state"        # the creator's learned state (the only thing that changes)

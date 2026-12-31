"""Gemini wrapper that returns JSON, with retries and a simple rate limit."""
import json
import os
import re
import time


class GeminiLLM:
    def __init__(self, model: str | None = None):
        from google import genai
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        self.min_interval = float(os.getenv("GEMINI_MIN_INTERVAL", "4.5"))  # free tier ~15/min
        self._last = 0.0
        self.calls = 0

    def json(self, prompt: str, temperature: float = 0.7) -> dict:
        from google.genai import types
        cfg = types.GenerateContentConfig(temperature=temperature,
                                          response_mime_type="application/json")
        err = None
        for attempt in range(6):
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            try:
                resp = self.client.models.generate_content(model=self.model, contents=prompt,
                                                           config=cfg)
                self.calls += 1
                return parse_json(resp.text)
            except Exception as e:  # rate limits, overload (503), bad JSON
                err = e
                time.sleep(min(60, 5 * 2 ** attempt))
        raise RuntimeError(f"Gemini failed after retries: {err}")


def parse_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"\{.*\}|\[.*\]", text, re.S)
    data = json.loads(m.group(0) if m else text)
    return data if isinstance(data, dict) else {"items": data}

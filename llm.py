"""Small wrapper around the Groq API (OpenAI-compatible).

Handles: reading the API key from .env, JSON parsing, retrying when the model
returns broken JSON, and waiting when the free-tier rate limit is hit.
It also counts calls/tokens/failures so the report can quote real numbers.
"""
import json
import os
import re
import time
from pathlib import Path

import config


def load_env(path=".env"):
    """Minimal .env reader (avoids installing an extra package)."""
    p = Path(__file__).parent / path
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def extract_json(text):
    """Parse JSON even if the model wrapped it in ```json fences or added text around it."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


class LLM:
    def __init__(self, client=None, model=None):
        self.model = model or config.MODEL
        if client is None:
            load_env()
            key = os.environ.get("GROQ_API_KEY")
            if not key:
                raise SystemExit("GROQ_API_KEY missing. Copy .env.example to .env and paste your key.")
            from openai import OpenAI
            client = OpenAI(api_key=key, base_url=config.GROQ_BASE_URL)
        self.client = client
        self.stats = {"calls": 0, "json_retries": 0, "rate_limit_waits": 0, "tokens": 0}

    def _call(self, messages, json_mode):
        kwargs = {"model": self.model, "messages": messages, "temperature": 0.3}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        for attempt in range(6):
            try:
                resp = self.client.chat.completions.create(**kwargs)
                self.stats["calls"] += 1
                if getattr(resp, "usage", None):
                    self.stats["tokens"] += resp.usage.total_tokens or 0
                return resp.choices[0].message.content or ""
            except Exception as e:  # rate limit -> wait and retry
                status = getattr(e, "status_code", None)
                if status == 429 and attempt < 5:
                    wait = 20 * (attempt + 1)
                    retry_after = getattr(getattr(e, "response", None), "headers", {}).get("retry-after")
                    if retry_after:
                        try:
                            wait = float(retry_after) + 1
                        except ValueError:
                            pass
                    self.stats["rate_limit_waits"] += 1
                    print(f"    rate limit reached, waiting {wait:.0f}s...")
                    time.sleep(wait)
                    continue
                raise

    def json(self, system, user, retries=2):
        """Ask for JSON; if the answer doesn't parse, tell the model and retry."""
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        last_err = None
        for _ in range(retries + 1):
            raw = self._call(messages, json_mode=True)
            try:
                return extract_json(raw)
            except (json.JSONDecodeError, ValueError) as e:
                last_err = e
                self.stats["json_retries"] += 1
                messages += [
                    {"role": "assistant", "content": raw},
                    {"role": "user", "content": "That was not valid JSON. Return ONLY the JSON object, nothing else."},
                ]
        raise ValueError(f"Model did not return valid JSON: {last_err}")

    def text(self, user):
        """Plain free-text call (used only for the naive baseline)."""
        return self._call([{"role": "user", "content": user}], json_mode=False)

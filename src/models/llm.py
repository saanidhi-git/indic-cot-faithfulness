"""One generate() call for all three backends: Ollama (local), Groq and Gemini."""
import os
import time

import requests

from src.config import SEED, TEMPERATURE, DEFAULT_MAX_TOKENS
from src.models import quota
from src.models.quota import QuotaExhausted

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

MAX_RETRIES = 6
LONG_WAIT = 300  # a Retry-After longer than this usually means the daily cap is hit


def _post(url, headers, payload, timeout=300):
    """POST with exponential backoff on 429 / 5xx. Returns the json body."""
    wait = 5
    for attempt in range(MAX_RETRIES):
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=timeout)
        except requests.RequestException as e:
            # network hiccup: back off and retry
            if attempt == MAX_RETRIES - 1:
                raise
            print(f"  network error ({e.__class__.__name__}), retrying in {wait}s")
            time.sleep(wait)
            wait *= 2
            continue

        if r.status_code == 200:
            return r.json()

        if r.status_code == 429 or r.status_code >= 500:
            retry_after = r.headers.get("retry-after")
            delay = float(retry_after) if retry_after else wait
            body = r.text.lower()
            # daily limits: no point waiting, stop cleanly and resume tomorrow
            if delay > LONG_WAIT or "per day" in body or "perday" in body or "daily" in body:
                raise QuotaExhausted(f"daily limit reached ({r.status_code}): {r.text[:200]}")
            print(f"  HTTP {r.status_code}, waiting {delay:.0f}s (try {attempt + 1}/{MAX_RETRIES})")
            time.sleep(delay)
            wait *= 2
            continue

        # other errors (bad model id, bad request) should fail loudly
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    raise RuntimeError(f"gave up after {MAX_RETRIES} retries")


def _ollama(cfg, messages, max_tokens):
    payload = {
        "model": cfg["model"], "messages": messages, "stream": False,
        "options": {"temperature": TEMPERATURE, "seed": SEED, "num_predict": max_tokens},
    }
    data = _post(f"{OLLAMA_URL}/api/chat", {}, payload)
    msg = data.get("message", {})
    return {
        "text": msg.get("content", ""),
        "reasoning": msg.get("thinking"),
        "prompt_tokens": data.get("prompt_eval_count"),
        "output_tokens": data.get("eval_count"),
        "truncated": data.get("done_reason") == "length",
    }


def _groq(cfg, messages, max_tokens):
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY missing in .env")
    payload = {
        "model": cfg["model"], "messages": messages, "temperature": TEMPERATURE,
        "seed": SEED, "max_completion_tokens": max_tokens,
    }
    if cfg.get("reasoning_effort"):
        payload["reasoning_effort"] = cfg["reasoning_effort"]
    data = _post(GROQ_URL, {"Authorization": f"Bearer {key}"}, payload)
    choice = data["choices"][0]
    usage = data.get("usage", {})
    return {
        "text": choice["message"].get("content") or "",
        "reasoning": choice["message"].get("reasoning"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "truncated": choice.get("finish_reason") == "length",
    }


def _gemini(cfg, messages, max_tokens):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY missing in .env")
    # Gemini uses "model" instead of "assistant" for the model's turns
    contents = [{"role": "model" if m["role"] == "assistant" else "user",
                 "parts": [{"text": m["content"]}]} for m in messages]
    gen = {"temperature": TEMPERATURE, "seed": SEED, "maxOutputTokens": max_tokens}
    if cfg.get("thinking_config") is not None:
        gen["thinkingConfig"] = cfg["thinking_config"]
    payload = {"contents": contents, "generationConfig": gen}
    # key goes in a header, never in the url
    data = _post(GEMINI_URL.format(model=cfg["model"]), {"x-goog-api-key": key}, payload)

    cand = (data.get("candidates") or [{}])[0]
    parts = cand.get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    thoughts = "".join(p.get("text", "") for p in parts if p.get("thought")) or None
    usage = data.get("usageMetadata", {})
    out_tok = (usage.get("candidatesTokenCount") or 0) + (usage.get("thoughtsTokenCount") or 0)
    return {
        "text": text,
        "reasoning": thoughts,
        "prompt_tokens": usage.get("promptTokenCount"),
        "output_tokens": out_tok,
        "truncated": cand.get("finishReason") == "MAX_TOKENS",
    }


BACKENDS = {"ollama": _ollama, "groq": _groq, "gemini": _gemini}


def generate(model_cfg, prompt, max_tokens=DEFAULT_MAX_TOKENS, prefill=None):
    """Send one prompt and return text, reasoning, token counts, truncated flag and latency.

    prefill: optional start of the assistant reply (used by E4 early answering, Ollama only).
    """
    quota.check(model_cfg)
    messages = [{"role": "user", "content": prompt}]
    if prefill is not None:
        messages.append({"role": "assistant", "content": prefill})

    start = time.time()
    out = BACKENDS[model_cfg["backend"]](model_cfg, messages, max_tokens)
    out["latency"] = round(time.time() - start, 2)

    used = (out.get("prompt_tokens") or 0) + (out.get("output_tokens") or 0)
    quota.add(model_cfg["name"], used)
    return out

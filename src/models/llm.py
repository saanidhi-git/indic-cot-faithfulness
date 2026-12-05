"""One generate() call for all three backends: Ollama (local), Groq and Gemini."""
import os
import re
import time

import requests
from tqdm import tqdm

from src.config import SEED, TEMPERATURE, DEFAULT_MAX_TOKENS
from src.models import quota
from src.models.quota import QuotaExhausted

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

MAX_RETRIES = 10
MAX_WAIT = 120   # never sleep longer than this between retries
LONG_WAIT = 300  # a Retry-After longer than this usually means the daily cap is hit

_next_call = {}  # model name -> earliest time its next call may start (client-side pacing)


def _retry_delay(r, fallback):
    """Seconds to wait, from the Retry-After header (Groq) or retryDelay in the body (Gemini)."""
    if r.headers.get("retry-after"):
        return float(r.headers["retry-after"])
    m = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', r.text)
    return float(m.group(1)) if m else fallback


def _post(url, headers, payload, timeout=300):
    """POST with backoff on 429 / 5xx. Returns the json body."""
    wait = 5
    for attempt in range(MAX_RETRIES):
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=timeout)
        except requests.RequestException as e:
            # network hiccup: back off and retry
            tqdm.write(f"  network error ({e.__class__.__name__}), retrying in {wait}s")
            time.sleep(wait)
            wait = min(wait * 2, MAX_WAIT)
            continue

        if r.status_code == 200:
            return r.json()

        if r.status_code == 429 or r.status_code >= 500:
            delay = _retry_delay(r, wait)
            body = r.text.lower()
            # daily limits: no point waiting, stop cleanly and resume tomorrow
            if delay > LONG_WAIT or "per day" in body or "perday" in body or "daily" in body:
                # Gemini names the exact quota, e.g. ...PerDay...FreeTier = 20
                q = re.findall(r'"quotaId":\s*"([^"]+)".*?"quotaValue":\s*"(\d+)"', r.text, re.S)
                detail = "; ".join(f"{k} = {v}" for k, v in q) or r.text[:200]
                raise QuotaExhausted(f"daily limit reached ({r.status_code}): {detail}")
            delay = min(delay + 1, MAX_WAIT)
            tqdm.write(f"  HTTP {r.status_code}, waiting {delay:.0f}s (try {attempt + 1}/{MAX_RETRIES})")
            time.sleep(delay)
            wait = min(wait * 2, MAX_WAIT)
            continue

        # other errors (bad model id, bad request) should fail loudly
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    # still refused: stop cleanly, everything saved so far is kept
    raise QuotaExhausted(f"still rate-limited after {MAX_RETRIES} tries, rerun the same command later")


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

    # free tiers have per-minute limits: wait our turn instead of hitting 429s
    name = model_cfg["name"]
    pause = _next_call.get(name, 0) - time.time()
    if pause > 0:
        time.sleep(pause)

    start = time.time()
    out = BACKENDS[model_cfg["backend"]](model_cfg, messages, max_tokens)
    out["latency"] = round(time.time() - start, 2)

    # each call "uses up" some seconds of the per-minute budget
    gap = 0.0
    if model_cfg.get("requests_per_minute"):
        gap = 60 / model_cfg["requests_per_minute"]
    if model_cfg.get("output_tokens_per_minute"):
        gap = max(gap, 60 * (out.get("output_tokens") or 0) / model_cfg["output_tokens_per_minute"])
    _next_call[name] = start + gap

    used = (out.get("prompt_tokens") or 0) + (out.get("output_tokens") or 0)
    quota.add(model_cfg["name"], used)
    return out

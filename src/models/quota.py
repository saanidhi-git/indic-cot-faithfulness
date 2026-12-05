"""Per-model daily request/token counter, so free-tier runs can stop and resume tomorrow."""
import json
from datetime import date

from src.config import QUOTA_FILE


class QuotaExhausted(Exception):
    """Raised when a model has used up its daily budget."""


def _load():
    if QUOTA_FILE.exists():
        return json.loads(QUOTA_FILE.read_text(encoding="utf-8"))
    return {}


def _save(data):
    QUOTA_FILE.parent.mkdir(parents=True, exist_ok=True)
    QUOTA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def usage_today(model_name):
    """Return {'requests': int, 'tokens': int} used today."""
    day = _load().get(str(date.today()), {})
    return day.get(model_name, {"requests": 0, "tokens": 0})


def check(model_cfg):
    """Stop before a call if today's limit is already reached."""
    used = usage_today(model_cfg["name"])
    max_req, max_tok = model_cfg.get("daily_requests"), model_cfg.get("daily_tokens")
    if max_req and used["requests"] >= max_req:
        raise QuotaExhausted(f"{model_cfg['name']}: {used['requests']} requests used today")
    if max_tok and used["tokens"] >= max_tok:
        raise QuotaExhausted(f"{model_cfg['name']}: {used['tokens']} tokens used today")


def add(model_name, tokens):
    """Record one finished request."""
    data = _load()
    today = data.setdefault(str(date.today()), {})
    used = today.setdefault(model_name, {"requests": 0, "tokens": 0})
    used["requests"] += 1
    used["tokens"] += int(tokens or 0)
    _save(data)

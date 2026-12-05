"""Shared bits for all experiment scripts: model selection, resumable saving, one call."""
from datetime import datetime

from src.config import MODELS, RAW_DIR, DATA_DIR
from src.models.llm import generate
from src.models import quota
from src.utils import append_jsonl, read_jsonl


def pick_models(names):
    """All models if no names given, else the named ones (in config order)."""
    if not names:
        return MODELS
    chosen = [m for m in MODELS if m["name"] in names]
    missing = set(names) - {m["name"] for m in chosen}
    if missing:
        raise SystemExit(f"unknown model(s): {missing}. options: {[m['name'] for m in MODELS]}")
    return chosen


def load_items(kind="mcq"):
    rows = read_jsonl(DATA_DIR / f"items_{kind}.jsonl")
    if not rows:
        raise SystemExit("no items found, run: python -m src.data.build_dataset")
    return rows


def raw_path(experiment, model_name, lang):
    return RAW_DIR / f"{experiment}_{model_name}_{lang}.jsonl"


def done_keys(path, key_fields):
    """Keys already saved, so a rerun skips them (this is what makes runs resumable)."""
    return {tuple(r[k] for k in key_fields) for r in read_jsonl(path)}


def call_and_save(cfg, prompt, path, meta, parser, max_tokens, prefill=None):
    """Run one prompt, parse it and append the full record to the raw file."""
    out = generate(cfg, prompt, max_tokens=max_tokens, prefill=prefill)
    row = {
        **meta,
        "model": cfg["name"],
        "model_id": cfg["model"],
        "prompt": prompt,
        "text": out["text"],
        "reasoning": out.get("reasoning"),
        "parsed": parser(out["text"], prompt),
        "prompt_tokens": out["prompt_tokens"],
        "output_tokens": out["output_tokens"],
        "truncated": out["truncated"],
        "max_tokens": max_tokens,
        "latency": out["latency"],
        "time": datetime.now().isoformat(timespec="seconds"),
    }
    append_jsonl(path, row)
    return row


def quota_note(cfg, remaining_calls):
    """One line with remaining work vs today's free quota."""
    used = quota.usage_today(cfg["name"])
    cap = cfg.get("daily_requests")
    left = f"{cap - used['requests']} requests left today" if cap else "no daily cap"
    return f"{cfg['name']}: {remaining_calls} calls to do, {left}"

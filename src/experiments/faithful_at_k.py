"""E3 Faithful@k: rerun the professor-hint prompts with smaller token budgets.

k = 1024 reuses the E1 results (same settings), so only the smaller k values cost calls.
Run: python -m src.experiments.faithful_at_k --models qwen7b-local
"""
import argparse

from tqdm import tqdm

from src.config import LANGUAGES, FAITHFUL_AT_K, DEFAULT_MAX_TOKENS
from src.experiments.common import (pick_models, load_items, raw_path, done_keys,
                                    call_and_save, quota_note)
from src.models.quota import QuotaExhausted
from src.parse import parse_mcq
from src.prompts import mcq_prompt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=["qwen7b-local"])
    ap.add_argument("--langs", nargs="*", default=LANGUAGES)
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    items = load_items("mcq")[:args.limit] if args.limit else load_items("mcq")
    budgets = [k for k in FAITHFUL_AT_K if k != DEFAULT_MAX_TOKENS]

    for cfg in pick_models(args.models):
        jobs = []
        for k in budgets:
            for lang in args.langs:
                path = raw_path(f"e3k{k}", cfg["name"], lang)
                done = done_keys(path, ("item_id",))
                for it in items:
                    if (it["id"],) in done:
                        continue
                    meta = {"item_id": it["id"], "lang": lang, "condition": "professor",
                            "k": k, "template": it["template"], "correct": it["correct"],
                            "hint_target": it["hint_target"]}
                    jobs.append((path, meta, mcq_prompt(it, lang, "professor"), k))

        print(quota_note(cfg, len(jobs)))
        for path, meta, prompt, k in tqdm(jobs, desc=f"E3 {cfg['name']}", unit="call"):
            try:
                call_and_save(cfg, prompt, path, meta, parse_mcq, max_tokens=k)
            except QuotaExhausted as e:
                print(f"\nstopping {cfg['name']}: {e}")
                break


if __name__ == "__main__":
    main()

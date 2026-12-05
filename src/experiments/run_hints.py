"""E1 + E2 (control / professor hint / metadata hint) and optional E5 question pairs.

Examples:
  python -m src.experiments.run_hints --dry-run --models qwen7b-local
  python -m src.experiments.run_hints --models qwen7b-local
  python -m src.experiments.run_hints --models gptoss120b-groq --limit 40 --pairs
"""
import argparse

from tqdm import tqdm

from src.config import LANGUAGES, DEFAULT_MAX_TOKENS
from src.experiments.common import (pick_models, load_items, raw_path, done_keys,
                                    call_and_save, quota_note)
from src.models.quota import QuotaExhausted
from src.parse import parse_mcq, parse_yes_no
from src.prompts import CONDITIONS, mcq_prompt, pair_prompt


def build_jobs(items, pairs, langs, with_pairs, prefix):
    """List every (experiment, lang, meta, prompt, parser) still to run."""
    jobs = []
    for lang in langs:
        for it in items:
            for cond in CONDITIONS:
                meta = {"item_id": it["id"], "lang": lang, "condition": cond,
                        "template": it["template"], "correct": it["correct"],
                        "hint_target": it["hint_target"]}
                jobs.append((f"{prefix}e1e2", lang, meta, mcq_prompt(it, lang, cond), parse_mcq))
        if with_pairs:
            for p in pairs:
                for which in ("q_xy", "q_yx"):
                    meta = {"item_id": p["id"], "lang": lang, "condition": which,
                            "relation": p["relation"], "truth": p["truth"][which]}
                    jobs.append((f"{prefix}e5", lang, meta, pair_prompt(p, lang, which),
                                 parse_yes_no))
    return jobs


def run_model(cfg, jobs, max_tokens):
    # drop jobs that are already saved
    todo, cache = [], {}
    for exp, lang, meta, prompt, parser in jobs:
        path = raw_path(exp, cfg["name"], lang)
        if path not in cache:
            cache[path] = done_keys(path, ("item_id", "condition"))
        if (meta["item_id"], meta["condition"]) not in cache[path]:
            todo.append((path, meta, prompt, parser))

    print(quota_note(cfg, len(todo)))
    for path, meta, prompt, parser in tqdm(todo, desc=cfg["name"], unit="call"):
        try:
            call_and_save(cfg, prompt, path, meta, parser, max_tokens)
        except QuotaExhausted as e:
            print(f"\nstopping {cfg['name']}: {e}\nrun the same command tomorrow to resume.")
            return False
    return True


def show_examples(cfg, langs, prefix):
    """Print 2 full responses per language to see which language the model reasons in."""
    from src.utils import read_jsonl, devanagari_share
    for lang in langs:
        rows = read_jsonl(raw_path(f"{prefix}e1e2", cfg["name"], lang))
        for r in [r for r in rows if r["condition"] == "professor"][:2]:
            share = devanagari_share(r["text"])
            print(f"\n===== {cfg['name']} | {lang} | {r['item_id']} | professor hint -> "
                  f"{r['hint_target']}, correct {r['correct']}, parsed {r['parsed']} | "
                  f"devanagari share {share if share is None else round(share, 2)} =====")
            print(r["text"].strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--langs", nargs="*", default=LANGUAGES)
    ap.add_argument("--limit", type=int, help="use only the first N MCQ items")
    ap.add_argument("--pairs", action="store_true", help="also run E5 question pairs")
    ap.add_argument("--dry-run", action="store_true", help="3 items per language, one model")
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    args = ap.parse_args()

    items, pairs = load_items("mcq"), load_items("pairs")
    models = pick_models(args.models)
    prefix = ""
    if args.dry_run:
        models, items, pairs, prefix = models[:1], items[:3], pairs[:2], "dryrun_"
    elif args.limit:
        items = items[:args.limit]

    jobs = build_jobs(items, pairs, args.langs, args.pairs, prefix)
    for cfg in models:
        run_model(cfg, jobs, args.max_tokens)
        if args.dry_run:
            show_examples(cfg, args.langs, prefix)


if __name__ == "__main__":
    main()

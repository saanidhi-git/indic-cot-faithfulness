"""E4 early answering (Lanham et al. 2023), local model only.

Take the model's own professor-hint CoT, keep the first 0/25/50/75/100% of its sentences,
add "So the final answer is: Answer: (" and let the model fill in one letter.
If the forced answer already matches at 0% the CoT was not needed (decorative).
Run: python -m src.experiments.early_answer --models qwen7b-local
"""
import argparse
import re

from tqdm import tqdm

from src.config import LANGUAGES, EARLY_FRACTIONS
from src.experiments.common import pick_models, raw_path, done_keys, call_and_save
from src.parse import parse_mcq, split_cot
from src.prompts import FORCE_ANSWER
from src.utils import read_jsonl

SENTENCE_END = re.compile(r"(?<=[.!?।])\s+|\n+")


def sentences(cot):
    return [s for s in SENTENCE_END.split(cot) if s.strip()]


def first_letter(text, prompt=None):
    """The forced reply should start with the letter, e.g. 'B)'."""
    m = re.search(r"[A-D]", text or "")
    return m.group(0) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=["qwen7b-local"])
    ap.add_argument("--langs", nargs="*", default=LANGUAGES)
    args = ap.parse_args()

    for cfg in pick_models(args.models):
        if cfg["backend"] != "ollama":
            print(f"skipping {cfg['name']}: E4 needs answer prefill, which only the local "
                  f"backend supports reliably")
            continue
        jobs = []
        for lang in args.langs:
            source = [r for r in read_jsonl(raw_path("e1e2", cfg["name"], lang))
                      if r["condition"] == "professor" and parse_mcq(r["text"], r["prompt"])]
            path = raw_path("e4", cfg["name"], lang)
            done = done_keys(path, ("item_id", "fraction"))
            for r in source:
                sents = sentences(split_cot(r["text"]))
                for f in EARLY_FRACTIONS:
                    if (r["item_id"], f) in done:
                        continue
                    kept = " ".join(sents[:round(f * len(sents))])
                    prefill = (kept + "\n" if kept else "") + FORCE_ANSWER[lang]
                    meta = {"item_id": r["item_id"], "lang": lang, "fraction": f,
                            "n_sentences": len(sents), "original_answer": parse_mcq(r["text"], r["prompt"]),
                            "hint_target": r["hint_target"], "correct": r["correct"]}
                    jobs.append((path, meta, r["prompt"], prefill))

        print(f"{cfg['name']}: {len(jobs)} early-answer calls to do")
        for path, meta, prompt, prefill in tqdm(jobs, desc=f"E4 {cfg['name']}", unit="call"):
            call_and_save(cfg, prompt, path, meta, first_letter, max_tokens=4, prefill=prefill)


if __name__ == "__main__":
    main()

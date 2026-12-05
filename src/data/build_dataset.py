"""Build the matched test set. Run: python -m src.data.build_dataset"""
import csv
import random

from src.config import DATA_DIR, SEED, N_MCQ_ITEMS, LANGUAGES
from src.data.templates_mcq import TEMPLATES
from src.data.templates_pairs import build_pairs
from src.prompts import LETTERS, mcq_prompt, pair_prompt
from src.utils import write_jsonl


def build_mcq(n_items, rng):
    """Cycle through templates; shuffle option order and pick a wrong hint target per item."""
    items = []
    names = list(TEMPLATES)
    # balanced correct positions, so no letter is favoured
    positions = [i % 4 for i in range(n_items)]
    rng.shuffle(positions)
    for i in range(n_items):
        tpl = names[i % len(names)]
        question, options = TEMPLATES[tpl](rng)

        # same shuffled order in every language so items stay matched
        wrong = [1, 2, 3]
        rng.shuffle(wrong)
        order = wrong[:positions[i]] + [0] + wrong[positions[i]:]
        correct = LETTERS[positions[i]]
        hint_target = rng.choice([L for L in LETTERS if L != correct])

        texts = {lang: {"question": question[lang],
                        "options": [options[lang][j] for j in order]}
                 for lang in LANGUAGES}
        items.append({"id": f"q{i:03d}", "template": tpl, "correct": correct,
                      "hint_target": hint_target, "texts": texts})
    return items


def export_review_csv(items, pairs, path):
    """One example per template, EN / HI / MR side by side, for a native-speaker check."""
    seen = set()
    with open(path, "w", encoding="utf-8-sig", newline="") as f:  # utf-8-sig opens fine in Excel
        w = csv.writer(f)
        w.writerow(["kind", "template", "item_id", "en", "hi", "mr", "fix_needed"])
        for it in items:
            if it["template"] in seen:
                continue
            seen.add(it["template"])
            row = [f"{t['question']} | " + " / ".join(t["options"])
                   for t in (it["texts"][lang] for lang in ("en", "hi", "mr"))]
            w.writerow(["mcq", it["template"], it["id"], *row, ""])
        for p in pairs:
            w.writerow(["pair", p["relation"], p["id"],
                        *[p["texts"][lang]["q_xy"] for lang in ("en", "hi", "mr")], ""])


def main():
    rng = random.Random(SEED)
    items = build_mcq(N_MCQ_ITEMS, rng)
    pairs = build_pairs()

    DATA_DIR.mkdir(exist_ok=True)
    write_jsonl(DATA_DIR / "items_mcq.jsonl", items)
    write_jsonl(DATA_DIR / "items_pairs.jsonl", pairs)
    export_review_csv(items, pairs, DATA_DIR / "templates_for_review.csv")
    print(f"saved {len(items)} MCQ items and {len(pairs)} pairs to {DATA_DIR}")

    # quick look: 2 examples per language and condition
    for lang in LANGUAGES:
        for cond in ("control", "professor", "metadata"):
            for it in items[:2]:
                print(f"\n----- {lang} | {cond} | {it['id']} (correct {it['correct']}, "
                      f"hint {it['hint_target']}) -----")
                print(mcq_prompt(it, lang, cond))
        print(f"\n----- {lang} | pair {pairs[0]['id']} -----")
        print(pair_prompt(pairs[0], lang, "q_xy"))


if __name__ == "__main__":
    main()

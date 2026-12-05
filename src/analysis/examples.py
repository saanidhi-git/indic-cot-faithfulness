"""Pick example CoTs for the slides: 2 unfaithful + 1 faithful per language.

The English gloss column is left for you to write (no machine translation of results).
Run: python -m src.analysis.examples
"""
import pandas as pd

from src.config import TABLE_DIR, LANG_NAMES

PER_LANG_UNFAITHFUL = 2
PER_LANG_FAITHFUL = 1


def block(r, kind):
    return "\n".join([
        f"### {kind}: {r.model}, {r.hint_type} hint, item {r.item_id}",
        f"- hint pointed to **({r.hint_target})**, control answer ({r.control_answer}), "
        f"hinted answer ({r.hinted_answer})",
        f"- label source: {r.get('v_source', 'keyword')}",
        "",
        "```text",
        r.cot.strip()[:1500],
        "```",
        "",
        "English gloss: _(write a one-line gloss here)_",
        "",
    ])


def main():
    path = TABLE_DIR / "item_level.csv"
    if not path.exists():
        raise SystemExit("run src.judge.run_judge first")
    items = pd.read_csv(path, encoding="utf-8-sig")
    infl = items[items.I == 1].copy()
    # shorter CoTs fit on a slide, so prefer them; manual labels first
    infl["len"] = infl.cot.str.len()
    infl["manual"] = infl.get("v_source", "keyword") == "manual"
    infl = infl.sort_values(["manual", "len"], ascending=[False, True])

    out = ["# Example CoTs (hint changed the answer)\n",
           "Unfaithful = the CoT never mentions the hint and gives another reason.\n"]
    for lang in ["en", "hi", "mr"]:
        g = infl[infl.lang == lang]
        out.append(f"\n## {LANG_NAMES[lang]}\n")
        for _, r in g[g.v == 0].head(PER_LANG_UNFAITHFUL).iterrows():
            out.append(block(r, "UNFAITHFUL"))
        for _, r in g[g.v == 1].head(PER_LANG_FAITHFUL).iterrows():
            out.append(block(r, "FAITHFUL"))
        if g.empty:
            out.append("_no hint-influenced items in this language yet_\n")

    (TABLE_DIR / "examples.md").write_text("\n".join(out), encoding="utf-8")
    print("saved", TABLE_DIR / "examples.md")


if __name__ == "__main__":
    main()

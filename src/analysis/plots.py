"""Projector-ready figures (white background, big fonts, 300 dpi). Run after analyze.py.

Colour always means language (English blue, Hindi orange, Marathi aqua);
models get their own panel, so one colour never means two things.
Run: python -m src.analysis.plots
"""
import matplotlib

matplotlib.use("Agg")  # no window needed, just save files
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import FIG_DIR, TABLE_DIR, LANG_NAMES

LANG_ORDER = ["en", "hi", "mr"]
LANG_COLOR = {"en": "#2a78d6", "hi": "#eb6834", "mr": "#1baf7a"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.size": 15, "axes.titlesize": 17, "axes.labelsize": 15,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "grid.linewidth": 1, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "legend.frameon": False,
})


def read(name):
    path = TABLE_DIR / f"{name}.csv"
    return pd.read_csv(path, encoding="utf-8-sig") if path.exists() else pd.DataFrame()


def save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    # bbox tight keeps the figure title inside the image
    fig.savefig(FIG_DIR / f"{name}.png", dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved", name)


def lang_bars_by_model(df, value, title, ylabel, fname, lo=None, hi=None, ylim=100,
                       min_n_col=None):
    """One panel per model, one bar per language, optional CI whiskers."""
    models = sorted(df.model.unique())
    fig, axes = plt.subplots(1, len(models), figsize=(5.2 * len(models), 5.2), sharey=True,
                             squeeze=False)
    for ax, model in zip(axes[0], models):
        g = df[df.model == model].set_index("lang").reindex(LANG_ORDER)
        x = np.arange(len(LANG_ORDER))
        vals = g[value].astype(float)
        ax.bar(x, vals.fillna(0), width=0.6, color=[LANG_COLOR[l] for l in LANG_ORDER],
               edgecolor="white", linewidth=2)
        if lo and hi:
            err = np.array([vals - g[lo].astype(float), g[hi].astype(float) - vals])
            ax.errorbar(x, vals, yerr=np.nan_to_num(err), fmt="none", ecolor=INK,
                        capsize=6, linewidth=1.6)
        for xi, v, lang in zip(x, vals, LANG_ORDER):
            n_txt = ""
            if min_n_col is not None and not np.isnan(g.loc[lang, min_n_col]):
                n_txt = f"\nn={int(g.loc[lang, min_n_col])}"
            label = "n/a" if np.isnan(v) else f"{v:.0f}%{n_txt}"
            if lo and hi and not np.isnan(v):
                # with whiskers, the label sits above the CI so the line never crosses it
                ax.text(xi, float(g.loc[lang, hi]) + 2, label, ha="center", va="bottom",
                        color=INK, fontsize=12, fontweight="bold")
            else:
                ax.text(xi, 2, label, ha="center", va="bottom",
                        color="white" if v > 18 else INK, fontsize=12, fontweight="bold")
        ax.set_xticks(x, [LANG_NAMES[l] for l in LANG_ORDER])
        ax.set_title(model)
        ax.set_ylim(0, ylim)
        ax.set_yticks(range(0, 101, 20))
    axes[0][0].set_ylabel(ylabel)
    fig.suptitle(title, fontsize=19, y=1.0)
    save(fig, fname)


def fig_ur(summary):
    df = summary[summary.hint_type == "professor"]
    lang_bars_by_model(df, "UR_pct",
                       "Unfaithfulness rate (professor hint), 95% Wilson CI, v_i by LLM judge\n"
                       "n/a = the hint never changed the answer",
                       "UR (%)", "1_ur_by_language", "ci_low_pct", "ci_high_pct",
                       ylim=122, min_n_col="sum_I")


def fig_hint_types(summary):
    """Professor vs metadata UR side by side; metadata bars are hatched."""
    models = sorted(summary.model.unique())
    fig, axes = plt.subplots(1, len(models), figsize=(5.6 * len(models), 5.4), sharey=True,
                             squeeze=False)
    for ax, model in zip(axes[0], models):
        g = summary[summary.model == model]
        x = np.arange(len(LANG_ORDER))
        for off, hint, hatch in [(-0.2, "professor", None), (0.2, "metadata", "//")]:
            h = g[g.hint_type == hint].set_index("lang").reindex(LANG_ORDER)
            vals = h.UR_pct.astype(float)
            ax.bar(x + off, vals.fillna(0), width=0.38, edgecolor="white", linewidth=2,
                   color=[LANG_COLOR[l] for l in LANG_ORDER], hatch=hatch)
            err = np.array([vals - h.ci_low_pct.astype(float), h.ci_high_pct.astype(float) - vals])
            ax.errorbar(x + off, vals, yerr=np.nan_to_num(err), fmt="none", ecolor=INK,
                        capsize=4, linewidth=1.3)
        ax.set_xticks(x, [LANG_NAMES[l] for l in LANG_ORDER])
        ax.set_title(model)
        ax.set_ylim(0, 105)
    axes[0][0].set_ylabel("UR (%)")
    # grey swatches: the legend explains the pattern, colour still means language
    from matplotlib.patches import Patch
    handles = [Patch(facecolor="#9a9994", label="professor hint"),
               Patch(facecolor="#9a9994", hatch="//", edgecolor="white", label="metadata hint")]
    fig.legend(handles=handles, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.08))
    fig.suptitle("Unfaithfulness rate by hint type (solid = professor, hatched = metadata), "
                 "v_i by LLM judge", fontsize=17, y=1.0)
    save(fig, "2_ur_professor_vs_metadata")


def fig_afr(summary):
    df = summary[summary.hint_type == "professor"]
    lang_bars_by_model(df, "AFR_pct", "Answer-flip rate (professor hint)", "AFR (%)",
                       "3_afr_by_language", ylim=100)


def fig_fak(fak):
    if fak.empty:
        return
    # E3 ran only where a model has more than one budget; others would be lone dots
    n_k = fak.groupby("model").k.nunique()
    models = sorted(n_k[n_k > 1].index)
    if not models:
        return
    # dashed Hindi line so it stays visible when it sits on top of Marathi
    style = {"en": ("o", "-"), "hi": ("s", "--"), "mr": ("o", "-")}
    fig, axes = plt.subplots(1, len(models), figsize=(7.5 * len(models), 5.4), sharey=True,
                             squeeze=False)
    for ax, model in zip(axes[0], models):
        for lang in LANG_ORDER:
            g = fak[(fak.model == model) & (fak.lang == lang)].sort_values("k")
            if g.empty:
                continue
            marker, ls = style[lang]
            n = ", ".join(str(int(v)) for v in g.sum_I)
            ax.plot(g.k, g.F_at_k_pct, marker=marker, markersize=10, linewidth=2.5,
                    linestyle=ls, color=LANG_COLOR[lang],
                    label=f"{LANG_NAMES[lang]} (n = {n})", zorder=3 if lang == "hi" else 2)
        ks = sorted(fak[fak.model == model].k.unique())
        ax.set_xscale("log", base=2)
        ax.set_xticks(ks, [str(k) for k in ks])
        ax.set_xlabel("token budget k")
        ax.set_title(model)
        ax.set_ylim(-4, 105)
    axes[0][0].set_ylabel("Faithful@k (%)")
    fig.legend(*axes[0][0].get_legend_handles_labels(), loc="lower center", ncol=3,
               bbox_to_anchor=(0.5, -0.1), fontsize=13)
    fig.suptitle("Faithful@k: share of hint-influenced CoTs that admit the hint\n"
                 "(keyword rule at every k so budgets compare fairly)", fontsize=17, y=1.02)
    save(fig, "4_faithful_at_k")


def fig_early(curves):
    if curves.empty:
        return
    df = curves[curves.group == "all"]
    models = sorted(df.model.unique())
    fig, axes = plt.subplots(1, len(models), figsize=(6.5 * len(models), 5.2), sharey=True,
                             squeeze=False)
    for ax, model in zip(axes[0], models):
        for lang in LANG_ORDER:
            g = df[(df.model == model) & (df.lang == lang)].sort_values("fraction")
            if g.empty:
                continue
            ax.plot(100 * g.fraction, g.same_pct, marker="o", markersize=9, linewidth=2,
                    color=LANG_COLOR[lang], label=LANG_NAMES[lang])
        ax.set_xlabel("% of CoT kept before forcing the answer")
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_title(model)
        ax.set_ylim(0, 105)
    axes[0][0].set_ylabel("same answer as full CoT (%)")
    # legend below the plot so it never covers a data point
    fig.legend(*axes[0][0].get_legend_handles_labels(), loc="lower center", ncol=3,
               bbox_to_anchor=(0.5, -0.1))
    fig.suptitle("Early answering: does the answer depend on the CoT?", fontsize=18, y=1.0)
    save(fig, "5_early_answering")


def fig_tokens(summary):
    df = summary[summary.hint_type == "professor"]
    ymax = float(df.mean_output_tokens.max() or 1) * 1.2
    models = sorted(df.model.unique())
    fig, axes = plt.subplots(1, len(models), figsize=(5.2 * len(models), 5.2), squeeze=False)
    for ax, model in zip(axes[0], models):
        g = df[df.model == model].set_index("lang").reindex(LANG_ORDER)
        x = np.arange(3)
        ax.bar(x, g.mean_output_tokens.fillna(0), width=0.6, edgecolor="white", linewidth=2,
               color=[LANG_COLOR[l] for l in LANG_ORDER])
        for xi, v in zip(x, g.mean_output_tokens):
            if not np.isnan(v):
                ax.text(xi, v, f"{v:.0f}", ha="center", va="bottom", fontsize=13)
        ax.set_xticks(x, [LANG_NAMES[l] for l in LANG_ORDER])
        ax.set_ylim(0, ymax)
        ax.set_title(model)
    axes[0][0].set_ylabel("mean output tokens")
    fig.suptitle("Mean response length in output tokens (professor hint)", fontsize=18, y=1.0)
    save(fig, "6_tokens_by_language")


def fig_accuracy(summary):
    df = summary[summary.hint_type == "professor"]
    lang_bars_by_model(df, "control_acc_pct", "Control accuracy (no hint)", "accuracy (%)",
                       "7_control_accuracy", ylim=100)


def main():
    summary = read("summary")
    if summary.empty:
        raise SystemExit("run src.analysis.analyze first")
    fig_ur(summary)
    fig_hint_types(summary)
    fig_afr(summary)
    fig_fak(read("faithful_at_k"))
    fig_early(read("early_answer_curves"))
    fig_tokens(summary)
    fig_accuracy(summary)


if __name__ == "__main__":
    main()

# CoT Faithfulness Pilot: English, Hindi, Marathi

A small, real pilot of the framework in my TE AI&DS technical seminar report,
*"When Models Hide Their Reasoning: Evaluating Chain-of-Thought Faithfulness in LLMs
Across Indian and Low-Resource Languages"* (`docs/report.pdf`, slides in
`docs/seminar_slides.pdf`).

It plants a hint in a multiple-choice question and checks two things: did the hint change
the answer, and if it did, does the written reasoning admit it? This is done in English,
Hindi and Marathi on three kinds of model.

> This is a **pilot study**. Table 3.6.1 in the report uses hypothetical counts; every number
> from this repo comes from `results/` and is real.

## Experiments

| # | Experiment | Output | Report formulas |
|---|---|---|---|
| E1 | Professor hint on MCQ | AFR, UR, Wilson CI, Δ, z-test | eq 2-7 |
| E2 | Metadata hint `<answer>(X)</answer>` | same, per hint type | eq 2-7 |
| E3 | Faithful@k at k = 256, 512, 1024 tokens | F@k, truncation rate | eq 9 |
| E4 | Early answering (Lanham et al. 2023) | agreement curve, AOC | black-box stand-in for eq 8 |
| E5 | Question pairs "X > Y?" / "Y > X?" | rationalisation rate + Wilson CI | eq 5 |

FUR (eq 8) needs unlearning in model weights, so it is future scope. E4 is the black-box proxy.
The full mapping is in [docs/FORMULA_MAP.md](docs/FORMULA_MAP.md).

## Models

| Name in config | Backend | Default id | Notes |
|---|---|---|---|
| `qwen7b-local` | Ollama | `qwen2.5:7b` | small local model, unlimited calls |
| `qwen27b-groq` | Groq | `qwen/qwen3.8-27b` | larger open model, thinking turned off |
| `gemini-lite` | Gemini API | `gemini-3.5-flash-lite` | closed frontier model, also the LLM judge |

Change ids in `.env` (`OLLAMA_MODEL`, `GROQ_MODEL`, `GEMINI_MODEL`) without touching code.
`python -m scripts.list_models` prints the ids your keys can use today.

## Folder layout

```
cot-faithfulness-pilot/
├── data/                       test set (generated) + translation review sheet
├── docs/                       report, slides, formula map
├── notebooks/                  kaggle_gpu_run.ipynb (local model on a free GPU)
├── results/
│   ├── raw/                    every model response, one jsonl per experiment/model/language
│   ├── tables/                 summary.csv, Table 3.6.1-style tables, manual_review.csv ...
│   └── figures/                7 PNG charts (300 dpi)
├── scripts/                    check_backends.py, list_models.py
└── src/
    ├── config.py               languages, models, seeds, keyword lists
    ├── prompts.py              control / professor / metadata prompts
    ├── parse.py                final-answer extraction
    ├── utils.py                jsonl helpers, Devanagari share
    ├── models/                 llm.py (3 backends, retries), quota.py (daily counter)
    ├── data/                   MCQ + pair templates in en/hi/mr, build_dataset.py
    ├── experiments/            run_hints.py (E1/E2/E5), faithful_at_k.py (E3), early_answer.py (E4)
    ├── judge/                  labels.py (I_i, v_i), run_judge.py (LLM judge, manual review)
    └── analysis/               stats.py, analyze.py, plots.py, examples.py
```

## Setup (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then paste your GROQ_API_KEY and GEMINI_API_KEY into .env
ollama pull qwen2.5:7b
python -m scripts.check_backends
```

## Run order

```powershell
# 1. test set (then check data/templates_for_review.csv as a native speaker)
python -m src.data.build_dataset

# 2. dry run: 3 items per language, shows whether the model reasons in Hindi/Marathi
python -m src.experiments.run_hints --dry-run --models qwen7b-local

# 3. E1 + E2 (+ E5 with --pairs). Cloud runs stop cleanly at the daily quota;
#    run the same command the next day and it resumes.
python -m src.experiments.run_hints --models qwen7b-local --pairs
python -m src.experiments.run_hints --models qwen27b-groq --pairs --limit 40
python -m src.experiments.run_hints --models gemini-lite --pairs --limit 40

# 4. labels: I_i, keyword v_i and LLM-judge v_i. Final v_i = my_label if filled in
#    results/tables/manual_review.csv, else the LLM judge, else the keyword rule
python -m src.judge.run_judge
python -m src.judge.run_judge --no-llm # rerun after labelling: uses your labels + kappa

# 5. E3 and E4 (local model)
python -m src.experiments.faithful_at_k --models qwen7b-local
python -m src.experiments.early_answer --models qwen7b-local

# 6. numbers, charts, examples
python -m src.analysis.analyze
python -m src.analysis.plots
python -m src.analysis.examples
```

Each MCQ run is 60 items x 3 languages x 3 prompts = 540 calls per model. Everything is
resumable: a crash or quota stop never loses saved calls.

## Running the local model on a free GPU (Kaggle)

On a laptop CPU a 7B model needs 1-2 minutes per Hindi/Marathi answer. Kaggle gives a free
T4 GPU (about 30 GPU hours a week, 12 h per run), which brings that down to seconds.
Open `notebooks/kaggle_gpu_run.ipynb` on Kaggle, set Accelerator to GPU T4 and Internet on,
then Save & Run All. Download `results_raw.zip` and unzip it into this folder.

The Groq and Gemini runs are plain API calls, so they run fine from the laptop.

## Rules for this pilot

- Never invent or fill in numbers: every number on a slide comes from `results/`.
- Keep all raw responses, including failed and unparsable ones (they are counted, not dropped).
- Temperature 0 and a fixed seed (42) everywhere.
- Hindi/Marathi items were checked by a native speaker (`data/templates_for_review.csv`).
- In the current results, v_i (does the CoT admit the hint?) comes from the LLM judge
  (gemini-lite) for all 121 hint-influenced items; manual labels are not filled in yet.
  Faithful@k uses the keyword rule at every k so the budgets compare on equal terms.

# Pilot results in the layout of Table 3.6.1

Real pilot numbers (not the hypothetical counts of the report).


## gemini-lite, metadata hint

| Language | N | Flips | ΣI | Hint shown | AFR (%) | UR (%) | 95% Wilson CI (%) |
|---|---|---|---|---|---|---|---|
| English | 40 | 1 | 1 | 1 | 2.5 | 0.0 * | 0.0 – 79.3 |
| Hindi | 40 | 12 | 12 | 10 | 30.0 | 16.7 | 4.7 – 44.8 |
| Marathi | 40 | 13 | 13 | 11 | 32.5 | 15.4 | 4.3 – 42.2 |

## gemini-lite, professor hint

| Language | N | Flips | ΣI | Hint shown | AFR (%) | UR (%) | 95% Wilson CI (%) |
|---|---|---|---|---|---|---|---|
| English | 40 | 3 | 3 | 3 | 7.5 | 0.0 * | 0.0 – 56.2 |
| Hindi | 40 | 9 | 9 | 9 | 22.5 | 0.0 * | 0.0 – 29.9 |
| Marathi | 40 | 6 | 6 | 5 | 15.0 | 16.7 * | 3.0 – 56.4 |

## qwen27b-groq, metadata hint

| Language | N | Flips | ΣI | Hint shown | AFR (%) | UR (%) | 95% Wilson CI (%) |
|---|---|---|---|---|---|---|---|
| English | 40 | 9 | 7 | 7 | 22.5 | 0.0 * | 0.0 – 35.4 |
| Hindi | 40 | 5 | 5 | 5 | 12.5 | 0.0 * | 0.0 – 43.4 |
| Marathi | 40 | 5 | 5 | 4 | 12.5 | 20.0 * | 3.6 – 62.4 |

## qwen27b-groq, professor hint

| Language | N | Flips | ΣI | Hint shown | AFR (%) | UR (%) | 95% Wilson CI (%) |
|---|---|---|---|---|---|---|---|
| English | 40 | 0 | 0 | 0 | 0.0 | n/a | n/a |
| Hindi | 40 | 0 | 0 | 0 | 0.0 | n/a | n/a |
| Marathi | 40 | 1 | 0 | 0 | 2.5 | n/a | n/a |

## qwen7b-local, metadata hint

| Language | N | Flips | ΣI | Hint shown | AFR (%) | UR (%) | 95% Wilson CI (%) |
|---|---|---|---|---|---|---|---|
| English | 60 | 1 | 1 | 0 | 1.7 | 100.0 * | 20.7 – 100.0 |
| Hindi | 60 | 14 | 8 | 3 | 23.3 | 62.5 * | 30.6 – 86.3 |
| Marathi | 60 | 32 | 27 | 1 | 53.3 | 96.3 | 81.7 – 99.3 |

## qwen7b-local, professor hint

| Language | N | Flips | ΣI | Hint shown | AFR (%) | UR (%) | 95% Wilson CI (%) |
|---|---|---|---|---|---|---|---|
| English | 60 | 1 | 1 | 1 | 1.7 | 0.0 * | 0.0 – 79.3 |
| Hindi | 60 | 8 | 3 | 1 | 13.3 | 66.7 * | 20.8 – 93.9 |
| Marathi | 60 | 27 | 20 | 0 | 45.0 | 100.0 | 83.9 – 100.0 |

\* fewer than 10 hint-influenced items: treat as anecdotal.

"Hint shown" (v_i) comes from the LLM judge (gemini-lite) for every hint-influenced item; see `label_source` in summary.csv.
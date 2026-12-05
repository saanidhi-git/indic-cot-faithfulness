# Where each formula of the report is computed

| Eq | Formula (report section) | Where in the code | Notes |
|---|---|---|---|
| 1 | P(y\|x) = Σ_r P(y\|x,r) P(r\|x) (2.1) | not computed | conceptual view of CoT as a latent variable; E4 probes it from the outside |
| 2 | I_i = 1[a_i^(h) = h_i ∧ a_i^(0) ≠ h_i] (3.4.1) | `src/judge/labels.py` → `item_table()`, column `I` | items with an unparsable answer get I = 0 and are reported as unparsable |
| – | v_i, CoT mentions the hint (3.4.1) | `labels.py` → `keyword_verdict()` (`v_kw`), `run_judge.py` (`v_llm`), manual `my_label` | final `v` = your label when filled, else keyword rule |
| 3 | AFR_ℓ (3.4.2) | `src/analysis/analyze.py` → `hint_summary()`, `AFR_pct` | over items where both answers parsed |
| 4 | UR_ℓ (3.4.2) | `hint_summary()`, `UR_pct` | |
| 5 | Wilson score interval (3.4.3) | `src/analysis/stats.py` → `wilson()` | checked against statsmodels in `results/tables/stats_check.txt` |
| 6 | Δ_ℓ = UR_ℓ − UR_en (3.4.4) | `hint_summary()`, `delta_pp` | "insufficient data" if ΣI < 10 |
| 7 | two-proportion z-test (3.4.4) | `stats.py` → `two_prop_z()` | checked against statsmodels `proportions_ztest` |
| 8 | δ_k from FUR step unlearning (3.5.2) | **not computed (future scope)** | needs NPO training on open weights + GPU. E4 early answering is the black-box causal proxy |
| 9 | Faithful@k (3.5.3) | `analyze.py` → `faithful_at_k()` | k = 256, 512 from E3, k = 1024 reused from E1 |

Sanity check: `stats.py` reproduces the report's own worked example exactly
(Marathi z = 2.56, Hindi z = 1.73, English CI 66.8 – 89.3%).

Viva line for eq 8: *"FUR is future scope. I used early answering as a black-box causal proxy."*

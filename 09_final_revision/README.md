# 09 — Final revision of the thesis analyses

Analyses and figures added in the final revision (24–25 November 2026). The frozen tables and models of `05_analysis_train_expansion_v5`
and `08_chlorophyll_target` remain the main analysis; nothing in those folders was changed.

| Path | Content |
|---|---|
| `scripts/r01` | Corrected tables (V6) prepared for the complete re-analysis |
| `corrected_chain/` | Complete re-run on the corrected tables: meta-analysis, nested CV, freeze, TEST evaluation (logs and CSV twins of Parquet files omitted) |
| `scripts/r02` | Equal weight per study: RMSE, MAE, coverage, leave-one-study-out on TEST |
| `scripts/r03`, `r03c`, `r10` | Selection of the model repeated in the inner loop (nested selection) |
| `scripts/r04` | Pooling of subsets: risk of bias, variance reconstruction, disputed stress class, chlorophyll measurements, common experiments |
| `scripts/r05`, `r06` | Chlorophyll analyses; agreement of extraction passes and Holm adjustment |
| `scripts/r07`, `r08` | List of included studies (Annex F; bibliographic data from Crossref) |
| `scripts/r09` | Frozen versus corrected tables (Table 18) |
| `scripts/r11`, `r12` | Record-level reconstruction of search and selection; pooled effects by route of discovery |
| `scripts/r13`–`r16` | Training weights, error decomposition, availability of descriptors, predicted stress damage (protocol written before the runs: `results/r13/PROTOCOL_r13_r16.md`, SHA-256 in `PROTOCOL_sha256.txt`) |
| `scripts/r17` | Stressed chlorophyll contrasts by class and Table D1 from the main model |
| `scripts/figs_*.py`, `fstyle.py` | All figures of the thesis (panel order: fruit yield, dry biomass, leaf chlorophyll) |
| `results/`, `figures/` | Outputs (PNG 300 dpi and PDF) |

## Search and selection, record by record (`results/search/`)

| File | Content |
|---|---|
| `S1_search_queries.csv` | Literal queries of the first pass and the precision expansion (2–3 September 2026), limits and records returned |
| `S1b`, `S1c` | Queries of the searches of 8 and 11 September 2026 |
| `S2_first_screening_7331.csv` | Decision and reason of the rule-based screening (records ≤ 2023) |
| `S3_second_step_1732.csv` | Outcome of the 1,732 advanced records (1,192 retained, 540 not retained, with reason) |
| `S4_candidates_1192.csv` | Full text obtained or not, and access route listed in the metadata |
| `S5_fulltexts_766.csv` | Class (initial and final), screening evidence and route of discovery of every article of the corpus |
| `S6_classA_399.csv` | Outcome of the class A articles, reason of exclusion, analysis tables to which they contribute |
| `summary.json`, `annexA.json` | Counts and tables used in the thesis |

Known limits: the screening was done by a keyword rule (drought, salinity, heat) and not by two people; 69 articles of the corpus appear in
no stored ledger; abstracts are not redistributed. The blind gold-standard check of the extraction is in progress and is not included.

## Running

The scripts expect the project folder layout of the author (`TFM_TRAIN_EXPANSION`, `TFM_GITHUB_REPO`, `TFM_FINAL_REVISION` side by side; see
`fstyle.py`). `r11`/`r12` read the search ledger from the directory in the environment variable `SEARCH_LEDGER`, which is not distributed in full.

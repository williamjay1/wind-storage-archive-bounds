# Exact storage delivery from aggregated wind records

Version 1.1.0 accompanies **Exact storage delivery bounds from aggregated wind power records**, Junjie Zhang. The intended journal is Sustainable Energy, Grids and Networks; this is a research data/software release, not an accepted journal article.

The new `storage_exact.py` evaluates the exact worst total delivery with a two-parameter backward recursion and constructs an attaining history. It replaces the numerical state grid in all main field and resolution calculations. See `EXACT_CLOSURE_PROOF.md`. The gain interval remains conservative. Fixed export cap, battery limits, efficiency, equal energy value, no grid charging and zero terminal salvage are essential assumptions. Field runs start empty at each gap.

## Data and provenance

All 13 lightweight input parquet files are included. Original data: Kelmarsh version 4, https://doi.org/10.5281/zenodo.16807551 (2016 and 2019), by Charlie Plumley and Roberta Takeuchi; SMARTEOLE, https://doi.org/10.5281/zenodo.7342466 (2020), by Thomas Duc and Eric Simley. Original source support and license obligations are documented in DATA_PROVENANCE.md. French input was verified against the original source member before cache construction. Input caches are unchanged from v1.0.1, whose 13-dataframe source rebuild was validated. These are recorded-output analyses, not available-power reconstructions or observations of battery operation.

## Reproduction

Use Python 3.12 in a writable working directory and `python -m pip install -r requirements.txt`. No authentication, downloads or publication occurs in these scripts.

1. `python verify_manifest.py` verifies the untouched release payload.
2. `python verify_exact.py` reproduces 600 exact-method checks, including 250 independent LP and 400 block-vertex cases. Other `verify_storage_*.py`, `verify_ambiguity_witnesses.py` and `verify_validation_time_runs.py` retain the independent dispatch, grid comparator and history checks.
3. `python run_kelmarsh_validation.py` and `python run_smarteole_validation.py` regenerate 252 UK and 270 French hourly cases.
4. `python run_smarteole_resolution.py`, then `python run_ambiguity_witnesses.py`, then `python run_continuity_sensitivity.py` regenerate the 72 matched-resolution cases, feasible histories and continuity sensitivity. Respect this order; downstream scripts consume completed outputs.
5. `python run_kelmarsh_exact_sensitivity.py` regenerates 54 efficiency cases. `python run_kelmarsh_sensitivity.py` retains the separate 90-case state-grid baseline.
6. `python benchmark_exact.py` regenerates descriptive timing comparisons (machine load affects timings).
7. `python run_engineering_screening.py`, then `python summarize_field_validation.py`, then `python freeze_manuscript_values.py`, then `python audit_completed_field_outputs.py`, then `python make_paper_figures.py` regenerates decisions, numerical tables, audits and figures.

Long field batches overwrite working result copies. Results contain all scenarios rather than a selection by success. The 522 cases share plants and periods and are not independent statistical replicates. Intervals are deterministic conditional guarantees, not confidence intervals. Timing numbers need not match a different machine.

`baselines/v1.0.1` contains the frozen prior main/resolution grid results required for exact/grid comparisons; original DOI https://doi.org/10.5281/zenodo.22659535. Older proof files document the grid method; EXACT_CLOSURE_PROOF.md documents the new closure. New exact validation and field reruns are recorded in RELEASE_VALIDATION.json. `file_manifest.json` lists SHA-256 digests and sizes; rerunning scripts can change result bytes or timing metadata.

## Source cache rebuild

`python build_analysis_caches.py --kelmarsh-2016 /path/to/2016.zip --kelmarsh-2019 /path/to/2019.zip --smarteole-csv /path/to/SMARTEOLE_WakeSteering_SCADA_1minData.csv --output /writable/path/rebuilt --compare datasets` reads the original sources without changing them. Parquet encodings can differ across library versions even for equal dataframes.

## AI assistance

OpenAI Codex assisted literature retrieval and comparison, mathematical derivation exploration, Python implementation and verification, and manuscript drafting/editing. The declaration does not assert unconfirmed personal author contribution roles. No language-model output is treated as a field measurement.

Repository: https://github.com/williamjay1/wind-storage-archive-bounds

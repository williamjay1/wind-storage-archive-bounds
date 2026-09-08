# Wind storage archive bounds: data and code

This package accompanies the manuscript on storage delivery bounds from aggregated wind telemetry. The supplied data are lightweight analysis copies, not the original raw archives. Power values are retained as recorded; eligibility is applied by the scripts. Source records are Kelmarsh version 4, https://doi.org/10.5281/zenodo.16807551 (2016 and 2019), and SMARTEOLE, https://doi.org/10.5281/zenodo.7342466 (2020). Kelmarsh creators: Charlie Plumley and Roberta Takeuchi. SMARTEOLE creators: Thomas Duc and Eric Simley. Please retain the original dataset acknowledgements and license obligations. French data match the original ZIP member byte for byte before cache construction. The source dictionary attributes some reduced counts to frozen-data filtering.

Use Python 3.12 with the pinned scientific packages. Work in this directory on a writable analysis disk. No download or publication happens when running the analysis.

1. `python audit_completed_field_outputs.py` audits the supplied completed results.
2. `python verify_storage_block.py`, `python verify_storage_initial_state.py`, `python verify_storage_robust_dp.py`, `python verify_storage_summary_fast.py`, `python verify_storage_witness.py` run mathematical/LP checks.
3. `python run_kelmarsh_validation.py` and `python run_smarteole_validation.py` regenerate the main factorial results. These are longer operations and overwrite the local results copies.
4. `python run_smarteole_resolution.py` and `python run_kelmarsh_sensitivity.py` regenerate controlled resolution and numerical/efficiency checks.
5. `python run_ambiguity_witnesses.py`, `python verify_ambiguity_witnesses.py` and `python run_continuity_sensitivity.py` regenerate the constructive ambiguity, fixed-values ordering comparisons, and long-run sensitivity.
6. `python summarize_field_validation.py`, then `python audit_completed_field_outputs.py`, then `python make_paper_figures.py` summarize, check and plot.

Every contiguous eligible run starts empty and receives zero terminal salvage. The 522 hourly cases are deterministic, dependent scenarios, not independent experimental subjects. Field containment refers to a dispatch model on recorded generation, not observed battery operation. The gain interval can be much wider than the total-delivery interval.

The original implementation briefly produced invalid hourly-reset results because timestamp integers used different time units. Those outputs were quarantined, the implementation was corrected to explicit nanoseconds, and the completed main batch was rerun. Invalid outputs are intentionally excluded from this package. Grid sensitivity and independent script agreement check the corrected calculations.

`file_manifest.json` records package file sizes and SHA-256 digests. Source scripts supplied here replace the original machine-specific analysis paths with package-relative paths; numerical methods are unchanged.

## Release v1.0.1

Companion data and code for **Assessing battery storage delivery from aggregated wind power records: bounds and information limits**, Junjie Zhang, Shanghai International Studies University. Target journal: Energy Sources, Part A: Recovery, Utilization, and Environmental Effects. This is a reproducibility release, not a claim of journal acceptance.

Repository: https://github.com/williamjay1/wind-storage-archive-bounds

After the field and ambiguity analyses, run `python run_engineering_screening.py` to reproduce all 216 delivery-target classifications (72 scenarios, three thresholds). Supplied CSVs allow this step without rerunning the longer field calculations. `python verify_manifest.py` checks the distributed payload before rerunning analyses; reruns may legitimately change output formatting or audit timestamps.

All data required for the supplied analyses are tracked in Git and included in the release source archive. No Git LFS pointers or external download credentials are needed. Install dependencies with `python -m pip install -r requirements.txt`. See DATA_PROVENANCE.md for source attribution, units, transformations and license boundaries. The raw source archives remain available under their original DOIs.

Release v1.0.1 is publicly archived at Zenodo: https://doi.org/10.5281/zenodo.22659535. The archive checksum and all 78 payload manifest entries have been verified. The version DOI identifies the frozen release; subsequent repository documentation commits do not change that archive.

AI assistance was used in research development, literature work, Python implementation and verification, and drafting/editing. This statement does not assert unconfirmed author contribution roles.

## Rebuild the input caches

Run `python build_analysis_caches.py --kelmarsh-2016 /path/to/2016.zip --kelmarsh-2019 /path/to/2019.zip --smarteole-csv /path/to/SMARTEOLE_WakeSteering_SCADA_1minData.csv --output /writable/path/rebuilt --compare datasets`. Source archives are read only. All 13 rebuilt dataframes were checked for exact equality against the distributed caches. Parquet byte encodings can differ across library versions.

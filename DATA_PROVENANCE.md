# Data provenance and licenses

## Kelmarsh

Original creators: Charlie Plumley and Roberta Takeuchi. Kelmarsh wind farm data, version 4 (12 August 2025), https://doi.org/10.5281/zenodo.16807551. License: Creative Commons Attribution 4.0 International (https://creativecommons.org/licenses/by/4.0/). The distributed datasets/kelmarsh files are column subsets of 2016 and 2019 records for turbines 1 through 6: `Date and time` (UTC) and `Power (kW)` (recorded ten-minute average). Timestamp parsing and Parquet conversion are the only cache transformations; no power values are imputed, clipped, or rescaled in these files. Each turbine has nameplate power 2050 kW. Analysis scripts apply eligibility and normalization separately. Year ZIP MD5: 2016 ca8efbb6dbcfae3516583937eb5b5402; 2019 14348a1572b722e1be10e53cd145c39a.

## SMARTEOLE

Original creators: Thomas Duc and Eric Simley. SMARTEOLE Wind Farm Control open dataset, version 1.0 (24 November 2022), https://doi.org/10.5281/zenodo.7342466. License: Licence Ouverte / Open Licence Etalab 2.0 (https://www.etalab.gouv.fr/licence-ouverte-open-licence/). The dataset used in this research has been obtained by ENGIE Green in the scope of French national project SMARTEOLE (grant no. ANR-14-CE05-0034).

The distributed datasets/smarteole_power_1min.parquet contains 134661 rows with UTC `time` and `active_power_{1..7}_{avg,min,max,count}`. Power values are in kW, and count is the number of retained one-second observations in a minute. Each turbine has nameplate power 2050 kW. Cache construction selects columns, parses UTC timestamps and converts to Parquet. No numerical values are imputed or replaced. Source preprocessing and missingness mean these are eligible operating periods, not unrestricted annual production. The original ZIP MD5 and original/mirror CSV SHA-256 equality are recorded in results/smarteole_original_verification.json. Original source preprocessing removed stopped-turbine periods and filtered frozen data; reduced counts are not interpreted as independent random missingness.

## Analysis and result fields

Scripts document complete-block eligibility (six ten-minute observations per UK hour; sixty one-minute observations per French hour), nonnegative finite power and French count thresholds (30 primary, 54 strict). Farm series use simultaneous eligible observations. Every contiguous eligible run starts with an empty battery. Power is normalized by nameplate capacity; period delivery and gain fields are in MWh per MW of wind capacity; duration is hours; cap and power are MW per MW; energy is MWh per MW. Bounds are deterministic model bounds, not statistical confidence intervals. Results are scenario evaluations, not independent experimental subjects. See the validation protocols and executable code for the exact field definitions and parameters.

Original source rights and attribution are retained. No endorsement by the source creators, ENGIE Green or the wind farm operators is implied. Original analysis code is MIT licensed; original documentation and derived results are CC BY 4.0. Third-party data retain the licenses above and are not relicensed by the code license. License identifiers were checked against the public Zenodo record metadata on 8 September 2026.

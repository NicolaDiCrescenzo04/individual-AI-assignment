# data/README.md — Dataset documentation

Source file: `data/raw/data.csv` (never modified; nothing in `data/raw/` is edited).
Description source: `data/raw/metadata.txt`.

**Provenance:** every number below is taken from
`results/data_readme_stats.txt`, produced by
`scripts/make_data_readme_stats.py` (descriptive inspection of
`data/raw/data.csv`; no filters, merges or drops applied; no modeling
performed).

## Unit of observation

One **firm-year**: one corporate report (annual/financial or
sustainability/social) per company per calendar year.

## Dimensions

- Rows: 962; columns: 8
- Firms: 96 (unique `companyid` 1–96; 1:1 mapping with `company`, verified)
- Years: 2007–2017 (11 calendar years; index `year` 1–11; verified
  `year = year_f − 2006` for every row)
- Panel is unbalanced: observations per firm range 5 to 11 (median 11);
  22 of 96 firms have gaps in their `year_f` span
- Reports: 352 sustainability reports (`sustain=1`), 610 annual reports
  (`sustain=0`)
- `quota`: 632 firm-years with 0, 330 firm-years with 1

## Columns

| Column | Meaning | Type | Units | Range / values | Missing |
|---|---|---|---|---|---|
| `year_f` | Calendar year of the company report | integer | years | 2007–2017 (11 unique values) | 0 |
| `company` | External company identifier from the source listings (e.g., Orbis / exchange records); stable within firm, not consecutive | integer | ID code | 101248–499776 (96 unique) | 0 |
| `quota` | Policy-period indicator: 1 for firm-years from the 2011 Italian board-gender law onward; 0 otherwise | integer (stored as float) | binary 0/1 | 0 (632), 1 (330) | 0 |
| `sustain` | Report type: 1 = sustainability/social report, 0 = annual/financial report (when both existed, the sustainability report was kept) | integer | binary 0/1 | 0 (610), 1 (352) | 0 |
| `pct_rev_change` | Year-over-year change in year-end revenue, 100 × (Rev_t − Rev_{t−1}) / Rev_{t−1} | float | percent (%) = 100 × (Rev_t − Rev_{t−1}) / Rev_{t−1} | −92.90 to 958.65 (observed n = 761; mean 4.5188, median 2.2478) | **201** |
| `prop_attn` | Share of report tokens matching a curated gender-equality dictionary, divided by total tokens (English-standardized text) | float | proportion | 0 to 0.4506 (mean 0.0618, median 0.0141; 336 rows exactly 0) | 0 |
| `companyid` | Study-assigned panel identifier (distinct from the source `company` code) | integer (stored as float) | ID code | 1–96 | 0 |
| `year` | Integer time index: 1 = 2007 … 11 = 2017 | integer (stored as float) | index | 1–11 | 0 |

## Known gaps and caveats (facts only; no interpretation)

1. **No `country` column exists**, although `metadata.txt` describes
   country roles (Italy vs Greece). Country membership can only be
   inferred indirectly: 52 firms ever have `quota=1` and 44 never do,
   which is consistent with the metadata's "52 in Italy and 44 in
   Greece" but is not directly verified by any column in the file.
2. Firm `companyid` 58 (`company` 318204) has **no 2011 row**; its rows
   cover 2008–2010 and 2012–2013, so its `quota` goes 0 (2010) → 1
   (2012). Its first observed row with `quota=1` is therefore in 2012;
   this is an observation gap, not evidence of a later policy-adoption date.
3. Of the 201 missing `pct_rev_change` values, 96 are on each firm's
   first observed row (no prior-year revenue available). The remaining
   105 are on the 866 non-first firm rows; of those rows, 27 follow a
   missing year and 839 are consecutive-year transitions, and the 105
   missing values split into 8 on rows following a missing year and 97
   on consecutive-year transitions.
4. `quota`, `companyid` and `year` are stored as floats in the CSV,
   although they are conceptually integer codes.
5. Extreme `pct_rev_change` values exist (min −92.90%, max +958.65%);
   they are retained exactly as they appear in the raw file.
6. Panel gaps: 22 of 96 firms are not observed in every year between
   their first and last `year_f`.

# mistakes.md
## Template
### M1 — short title
- Session / date / model:
- What the agent did or claimed:
- How I found out (what I checked, how, against what):
- What is correct (with evidence: file, script, number):
- Why it went wrong (prompt? missing context? silent choice? model limit?):
- What it implies for relying on the agent next time / rule added to AGENTS.md:



### M1 — Wrong unit for `pct_rev_change`
- Session / date / model: OpenCode, 11/11/2026, GLM-5.3-Flash Free, Task: write data/README.md. Prompt: "Read data/raw/metadata.txt and inspect data/raw/data.csv. Then propose a data/README.md that lists every column with its meaning, type and units, its range, and its number of missing values; the unit of observation; the number of rows, firms and years; and anything in the data that does not match metadata.txt. Do not run any regression and do not interpret results."
- What the agent did or claimed: listed the unit of `pct_rev_change` as "percentage points".
- How I found out (what I checked, how, against what): read the formula given in metadata.txt.
- What is correct (with evidence: file, script, number): the formula is 100 × (Rev_t − Rev_{t−1}) / Rev_{t−1}, i.e. a percent change (%). Percentage points are only the unit of a difference between two percentages.
- Why it went wrong (prompt? missing context? silent choice? model limit?): model confusion between percent and percentage points; no context missing, the formula was in the metadata.
- What it implies for relying on the agent next time / rule added to AGENTS.md: units must be checked by hand against the formula; the agent does not reason about them reliably.

### M2 — A number in data/README.md not taken from results/, and imprecise wording
- Session / date / model: OpenCode, 11/11/2026, GLM-5.3-Flash Free — same task as M1 (data/README.md).
- What the agent did or claimed: caveat 3 says "105 of the 866 potential within-firm transitions", while the README header states that every number comes from results/data_readme_stats.txt (made by scripts/make_data_readme_stats.py).
- How I found out (what I checked, how, against what): searched results/data_readme_stats.txt for 866 (absent), then recomputed from data/raw/data.csv with pandas.
- What is correct (with evidence: file, script, number): 866 = 962 − 96, computed by the agent outside the script, which breaks the AGENTS.md rule "Every number in a write-up comes from a file in results/". The 866 rows are non-first firm rows, not consecutive-year transitions: 27 of them follow a missing year, and 8 of the 105 "interior" missing `pct_rev_change` values are on such rows.
- Why it went wrong (prompt? missing context? silent choice? model limit?): mental arithmetic added during writing, after the script had been run; the agent claimed full provenance without re-checking it.
- What it implies for relying on the agent next time / rule added to AGENTS.md: provenance claims made by the agent must be verified, not trusted. Proposed rule: "If a number is not in a results/ file, add it to the script and rerun before writing it."

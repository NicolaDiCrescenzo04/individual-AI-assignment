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

### M3 — Untested explanation of why statsmodels and linearmodels give different SEs
- Session / date / model: OpenCode (web interface, v2.2.5), 16/11/2026, GLM-5.3-Flash Free. Task: estimate M0 and M1 (scripts/m0_m1_did.py). Prompt: plan first, then "use statsmodels for both models [...] cross-check M1 with linearmodels PanelOLS [...] write in the output which small-sample correction each library applies".
- What the agent did or claimed: in the cross-check section of results/m0_m1_did.txt it called the linearmodels SE with debiased=False (0.011402) the "raw CRV1" SE, and said the statsmodels SE (0.011463) is 1.0053 times that, "consistent with a G/(G-1)-type cluster factor (sqrt(96/95) = 1.00525)". The leftover gap was put down to "numerical" differences between LSDV and demeaning, with "I am not sure of its exact source". None of it was tested.
- How I found out (what I checked, how, against what): I refit M1 myself with the corrections switched off (statsmodels use_correction=False, linearmodels debiased=False) and compared the SEs and their ratios against the textbook factors.
- What is correct (with evidence: file, script, number): the uncorrected statsmodels SE is 0.010756, so statsmodels inflates it by 1.0657 = sqrt(G/(G-1) × (N-1)/(N-K)), with G = 96, N = 962 and K = 107 (all the firm and year dummies count in K). The linearmodels "raw" SE is not raw: it is 1.0601 times the uncorrected one, roughly sqrt((N-1)/(N-K)). So the ratio between the two libraries does come out close to sqrt(G/(G-1)), but only because both apply a degrees-of-freedom correction for the fixed effects, and statsmodels adds G/(G-1) on top. The agent's ratio was roughly right, its labels and its explanation weren't. The beta and the conclusions don't change.
- Why it went wrong (prompt? missing context? silent choice? model limit?): the agent saw a ratio that looked like a known factor and wrote down a story that fit, without switching the corrections off to check. Its first draft of the same section was already wrong and it rewrote it once, still without testing. When I first checked I also jumped to a conclusion: I told the agent the ratio was not sqrt(G/(G-1)), and only got it right after running the comparison for both libraries. The agent then replied "my previous explanation was wrong, as you said" and agreed with all of my correction, including the part that was off, before checking. After checking, it rewrote the section with every factor reproduced in code (linearmodels scales by sqrt(N/(N-106)) even with debiased=False), and that version is right.
- What it implies for relying on the agent next time / rule added to AGENTS.md: explanations of what a library does internally sound confident and cost the agent nothing, so they need a test in code, not a read-through. The same goes for my own corrections before I send them. Rule added: "When you explain why two numbers differ, test the explanation in code (e.g. turn the option off and recompute) before writing it."

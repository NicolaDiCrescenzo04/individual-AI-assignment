# choices.md — every choice not written in plan.md

Run: agent `DeepSeek V4.1 Flash Free`, working alone, 16 Nov 2026.
Code: `scripts/agent_run_deepseek/00_descriptives.py` … `05_tables.py`, driver `run_all.sh`.
Outputs: all in `results/agent_run_deepseek/`.

## Data and sample

1. **Country had to be inferred.** The file has no `country` column; I defined Italy as any firm with at least one `quota == 1` (52 firms, 519 firm-years), Greece as the rest (44 firms, 443 firm-years). *Why:* `metadata.txt` says `quota` is 1 only for Italian firm-years from 2011 on, and the README says 52 Italian / 44 Greek firms; the check in `00_descriptives.py` confirms exactly that split.
2. **No rows dropped, no winsorising, no transformation.** *Why:* the plan says use all firm-years, and the outcome is a share in [0,1] by construction; 336 exact zeros are kept as real zeros (firms that never mention the topic).
3. **`pct_rev_change` is never used** (201 missing values therefore irrelevant). *Why:* no model in the plan contains it.
4. **`prop_attn` units restated.** Unit = share of report tokens = dictionary tokens / total tokens (`metadata.txt`); coefficients are therefore in proportion units and I report 100×coef as "percentage points of report text" so the magnitudes are readable.
5. **Extra check (not in plan): descriptives by country and year** (`descriptives.csv`). *Why:* AGENTS.md asks for a year-by-year description of the results, which needs the cell means.

## Estimation

6. **All models are OLS with dummies written out explicitly** (firm dummies, year dummies), not a canned FE routine. *Why:* it makes the exact formula in `plan.md` visible in the code, and lets me compute the clustered covariance the same way in every model.
7. **M1 is cross-checked with `linearmodels.PanelOLS`** (entity + time effects). *Why:* to show the FE estimate is not an artefact of my dummy construction; coefficients agree to 1e-16.
8. **Two clustered-SE conventions are reported for every coefficient**: CR1 = sandwich × G/(G−1) × (N−1)/(N−k) with t(G−1) critical values (main; Stata `vce(cluster)` convention), and CR0 = sandwich with no small-sample factor and normal critical values (sensitivity). *Why:* AGENTS.md asks for both when significance could depend on the correction; they are labelled in every `.txt`/`.csv`.
9. **Joint Wald tests in M2** use CR1 with F(q, G−1), computed from the clustered covariance (not statsmodels' default df). *Why:* consistent with the coefficient CIs.
10. **`Post` for M1/M0 follows the plan's calendar definition** (`1[year_f ≥ 2011]`) for *all* Italian firms, including firm 58, whose 2011 row is missing and whose `quota` turns 1 only in 2012. *Why:* the plan defines `Post_t` by calendar year; firm 58's `quota` start is a data gap, not a different treatment date.
11. **Extra robustness M3d (not in plan): treatment timed by each firm's own `quota`.** *Why:* to show the choice in item 10 does not matter (the two treatment columns are identical because firm 58 has no 2011 row).
12. **`C(companyid)` + `C(year_f)` rather than `year` index.** *Why:* `year_f` and `year` are 1:1, and `year_f` is the variable the plan names.

## M3 and the 2012 robustness

13. **The "2012 vs 2010" robustness is run three ways**: (a) full panel with `Post = 1[year_f ≥ 2012]`, FE and 2×2; (b) the panel restricted to 2010 and 2012 only, 2×2 (the literal "2012 vs 2010 only"); (c) the same restricted sample with firm + year FE, as a check. *Why:* the plan says both "using 2012 as the post period and 2010 as the baseline" and "2012 vs 2010 only", which are different samples; (b) is the direct answer, (a)/(c) show it is not driven by the sample cut.
14. **Dropping 777 of 962 rows for (b)/(c)** (keeping 185 rows, 96 firms: Italy 102, Greece 83) is reported in `m3_robustness.txt` and `log_04_m3.txt` with the reason. *Why:* AGENTS.md requires the row count and the reason for every drop; these are the only rows dropped anywhere in the run.
15. **`sustain` enters M3a as an additive control in the M1 specification, un-interacted.** *Why:* the plan says "M1 adding `sustain` as a control"; keeping it additive means the DiD coefficient keeps its interpretation as a shift in the Italy-vs-Greece change.
16. **M3a also reports the `sustain` coefficient itself.** *Why:* to show what is being absorbed when the control enters.

## Presentation

17. **M2 plots 2010 at exactly 0 with no interval** (open marker) and the omitted-year coefficient is stored as 0 in the CSV. *Why:* it is a normalisation, not an estimate; showing an interval would be wrong.
18. **Figure is a PNG at 200 dpi** (`m2_event_study.png`), vertical dashed line at 2010.5 marking the law, horizontal zero line. *Why:* one readable point per year with 95% CIs as the plan asks.
19. **Every M2 coefficient is described relative to 2010** (per the updated AGENTS.md), never as a level difference between Italy and Greece.
20. **Fixed seed 20261116**, although nothing in the run is stochastic (no bootstrap, no simulation). *Why:* AGENTS.md asks for a fixed seed; it is logged in `run_log.txt`.
21. **No LLM/API calls are made, so the prompt/output log is empty by construction**; this is stated in `run_log.txt`. *Why:* AGENTS.md requires logging model calls; there are none to log.
22. **`plan.md` is not edited**, including its header line naming a different agent/model. *Why:* AGENTS.md says ask before changing the plan and this run was instructed not to ask; the mismatch is recorded here instead.
23. **`M0` reports the Italy and Post main effects too**, although the firm/year FE in M1 absorb them. *Why:* the plan writes them into the M0 formula, and they answer "was there a pre-existing gap?".
24. **The 2010-vs-2012 restricted-sample FE model has only 87 residual df for 96 clusters**, so the CR1 correction is large (factor 2.14); I report both conventions and say which is which rather than picking one. *Why:* AGENTS.md rule on small-sample corrections; here the verdict genuinely depends on it (p = 0.094 CR1 vs 0.014 CR0).
25. **"Effect, pp" = 100 × coefficient** is added to `tables.md` so that the percentage-point numbers quoted in `summary.md` literally appear in a results file. *Why:* AGENTS.md rule that every quoted number must be in `results/`.

# choices.md — decisions not written in plan.md (agent run GLM)

All analysis was done by `scripts/agent_run_glm/run_analysis.py`; every file named
below is in `results/agent_run_glm/`.

1. **Country assignment**: Italy = the 52 firms with `quota=1` in at least one
   year; Greece = the 44 firms with `quota=0` in every year. There is no
   `country` column (data/README.md caveat 1), and this rule reproduces the
   52/44 split stated in `data/raw/metadata.txt`; verified in code that within
   Italy `quota == 1[year_f >= 2011]` on every row and Greece always 0
   (`run_log.txt`).
2. **No special handling of firm 58** (no 2011 row): `Post` is calendar-based
   (`year_f >= 2011`), so its first treated year is 2012 automatically; no code
   branch was needed.
3. **Sample**: all 962 firm-years in every model except M3(b); the columns used
   by the models have zero missing values, so no row ever had to be dropped
   (`run_log.txt`). `pct_rev_change` (201 missing) is not used by any model in
   plan.md, so it triggers no drop.
4. **Estimator**: OLS with explicit firm and year dummies (statsmodels) rather
   than a panel package — identical point estimates, full design matrix visible
   for the cluster-sandwich check below.
5. **Cluster conventions**: every model reports two standard cluster-robust
   conventions (AGENTS.md): **S** = CR1 with the Stata-like small-sample
   correction `G/(G-1)·(n-1)/(n-k)`, 95% CI with t(G−1); **P** = plain CR0 with
   no correction factor, 95% CI with normal z. statsmodels' covariance matrices
   were verified against a hand-rolled cluster sandwich (max |dSE| ≈ 1e−15,
   printed in each `m*.txt` file). The figure uses convention S.
6. **Units**: `prop_attn` = (dictionary-matching tokens) / (total tokens)
   (formula from `data/raw/metadata.txt`); a difference of 0.01 = 1 percentage
   point (pp) of report text. Coefficients are reported in both raw-share and
   ×100 pp form.
7. **Secondary question "2012 vs 2010 only" implemented two ways** because the
   plan wording admits both readings: M3(b) = estimate on the 2010 and 2012
   firm-years only (962 → 185 rows, all 96 firms retained, printed in
   `run_log.txt`); M3(c) = full panel with `Post = 1[year_f >= 2012]`
   (`m3_robustness_post2012_fullsample.txt`).
8. **Auxiliary LPM M3(d)** (`m3_aux_sustain_lpm.txt`) — not in plan.md: `sustain`
   regressed on Italy×Post with firm+year FE, to test the mechanism behind
   theory-wrong criterion 3 (did Italian firms switch report type after 2011?).
9. **Decomposition step** (`m3_decomposition.txt`) — not in plan.md: AGENTS.md
   requires testing in code any explanation of why two numbers differ, so the
   M1→M3(a) drop is checked against `sustain_coef × LPM_coef`.
10. **Joint pre-trend test** added to `m2_event_study.txt` — to apply
    criterion 2 with a single test statistic (F(3, 95) and asymptotic χ²(3),
    both reported).
11. **Figure choices**: 2010 drawn as a hollow reference point at 0 (it has no
    β_k); a dashed vertical line marks the 2011 law; CIs are convention S; the
    y-axis states that ×100 = pp.
12. **Seed**: `numpy` seed 2011 fixed at the top of the script per AGENTS.md;
    nothing stochastic is actually drawn (no bootstrap, no simulation).
13. **Model-call logging**: no generative/LLM model was called in this run; the
    six OLS regressions (M0, M1, M2, M3a, M3b, M3c, M3d) are each logged with
    name, full formula and complete output (`full_summaries.txt`, `run_log.txt`).
14. **Control clusters never switch**: `quota = italy × post` on all 962 rows
    (`run_log.txt`), so Greece provides a pure never-treated comparison group;
    no staggered-adoption estimator (e.g., Callaway–Sant'Anna) is needed.

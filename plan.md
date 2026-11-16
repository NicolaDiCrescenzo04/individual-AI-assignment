# plan.md
Agent: OpenCode, model: GLM-5.3-Flash Free.
## Question
By how much did the proportion of report text devoted to gender-equality topics change in Italian firms after the 2011 board gender quota, compared with Greek firms, relative to 2010?

Robustness check: same comparison using 2012 as the post period and 2010 as the baseline.

## Theory
The 2011 Italian law forced listed firms to put more women on their boards. More women on boards, and the public attention around the law, should push firms to talk more about workplace gender equality in their reports. Greek listed firms faced no such law in 2007–2017, so they show what would have happened to Italian firms without it.

## How to test it

### Groups and periods
- Treated group: Italian firms. Control group: Greek firms.
- Pre period: 2007–2010 (baseline year: 2010). Post period: 2011–2017.
- Outcome: `prop_attn`. Panel unit: `companyid`. Time: `year_f`.
- Sample: all firm-years. Do not drop any row unless you explain why and report N before and after.

### M0 — Basic DiD (2x2)
prop_attn_it = α + γ · Italy_i + δ · Post_t + β · (Italy_i × Post_t) + ε_it
- Italy_i = 1 if firm i is Italian.
- Post_t = 1 if year_f ≥ 2011.
- γ: pre-existing difference between Italian and Greek firms; δ: common change after 2011 in both countries.
- β: the DiD estimate. The extra change in Italian firms after 2011, compared with Greek firms.

### M1 — Main estimate (two-way fixed effects DiD)
prop_attn_it = α_i + λ_t + β · (Italy_i × Post_t) + ε_it
- α_i: firm fixed effects (absorb each firm's own average level of `prop_attn`).
- λ_t: year fixed effects (absorb shocks common to all firms in a given year).
- Italy_i = 1 if firm i is Italian.
- Post_t = 1 if year_f ≥ 2011.
- β: the DiD estimate. How much the share of report text devoted to gender equality changed in Italian firms after the 2011 quota, beyond the change in Greek firms over the same years, comparing each firm with itself over time. 

### M2 — Event study / pre-trends
prop_attn_it = α_i + λ_t + Σ_{k ≠ 2010} β_k · (Italy_i × 1[year_f = k]) + ε_it
- 2010 is the omitted reference year.
- Plot β_k with 95% confidence intervals, one point per year.

### M3 — Robustness
- M1 adding `sustain` as a control.
- Secondary question: 2012 vs 2010 only.

### For every model, report
- the coefficient, its standard error clustered by `companyid`, and the 95% confidence interval;
- N (firm-years) and the number of firms (clusters);

## What would prove the theory wrong
- The DiD estimate is zero or negative, or its confidence interval clearly includes zero.
- Italian and Greek firms were already diverging before 2011 (pre-trends), so the comparison is not credible.
  Also flag, as a warning and not as proof, pre-2011 coefficients that all have the same sign and grow in size toward 2010, even if none is significant.
- The effect disappears once report type (`sustain`) is taken into account, meaning it is driven by firms switching to sustainability reports rather than by the quota.

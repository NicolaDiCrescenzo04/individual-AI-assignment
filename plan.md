# plan.md
Agent: OpenCode, model: GLM-5.3-Flash Free.

Editorial clarification, 28 November 2026: the wording below distinguishes the pooled pre/post comparison from the event-study reference year and qualifies the interpretation of the report-type control. No sample, regression specification, warning rule or reported estimate was changed. The preceding text is preserved in `verification/plan_before_finalisation.md`; this is not a new preregistration.

## Question
By how much did the proportion of report text devoted to gender-equality topics change in Italian firms between 2007–2010 and 2011–2017, compared with the change in Greek firms over the same periods?

The event study uses 2010 as its omitted reference year. The secondary robustness question compares 2012 with 2010 only; a full-panel specification with Post redefined as 2012 onward is a separate sensitivity exercise, not the same estimand.

## Theory
The dataset metadata describes an Italian board-gender law enacted in 2011 with phased compliance. The proposed mechanism is that changes in board composition and public attention around the law would lead firms to discuss workplace gender equality more in their reports. Board composition itself is not observed here, so this mechanism cannot be tested directly. Greek firms provide the comparison group; interpreting their reporting path as the counterfactual for Italy requires parallel trends and the absence of differential shocks that explain the change. These assumptions are not established by the estimates alone.

## How to test it

### Groups and periods
- Treated group: Italian firms. Control group: Greek firms.
- Pre period for M0/M1: 2007–2010. Post period: 2011–2017. Event-study reference year: 2010.
- Outcome: `prop_attn`. Panel unit: `companyid`. Time: `year_f`.
- Sample: all firm-years. Do not drop any row unless you explain why and report N before and after.

### M0 — Basic DiD (2x2)
prop_attn_it = α + γ · Italy_i + δ · Post_t + β · (Italy_i × Post_t) + ε_it
- Italy_i = 1 if firm i is Italian.
- Post_t = 1 if year_f ≥ 2011.
- γ: Italian-minus-Greek difference in the pre period; δ: post-minus-pre change in Greek firms, the reference group. The corresponding change in Italian firms is δ + β.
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
- The DiD estimate is zero or negative, or its confidence interval clearly includes zero. An interval containing zero indicates that the estimate does not distinguish a positive association from zero at that confidence level; it does not prove a zero effect.
- Italian and Greek firms were already diverging before 2011 (pre-trends), so the comparison is not credible.
  Also flag, as a warning and not as proof, pre-2011 coefficients that all have the same sign and grow in size toward 2010, even if none is significant.
- The positive estimate no longer excludes zero once report type (`sustain`) is taken into account. This would weaken the robustness of the conditional association, but would not prove that report-type switching caused the original estimate. `sustain` may itself respond to the reform, so this control does not identify a causal mechanism or a direct effect.

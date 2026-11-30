# Validated analysis: gender-equality attention in corporate reports

## Question and answer

The main question compares the change in Italian firms' reporting between 2007–2010 and 2011–2017 with the change in Greek firms over the same periods. The main firm- and year-fixed-effects estimate is 0.039458, or **+3.95 percentage points of report text**, with a firm-clustered 95% confidence interval of [+1.670, +6.221] percentage points under the default correction and t-based critical values.

This is a positive relative change in dictionary-based attention to gender equality in reports. It is not a measured change in board representation, employee outcomes or workplace practices, and it is not established here as the causal effect of the reform.

The single year 2010 is the omitted reference for the event study, not the entire pre-period comparison for M0/M1. The restricted 2012-versus-2010 check is a separate question.

## Data and design

The supplied data contain 962 firm-years from 96 firms during 2007–2017. Metadata describe 52 Italian and 44 Greek firms. There is no country column: the scripts infer Italy from whether a firm ever has `quota=1`, recover the metadata counts, and check that `quota = Italy × Post` on every observed row. This establishes internal consistency with the metadata, not external validation of country labels. The panel is unbalanced; main models retain every supplied row. Missing revenue growth does not reduce the sample because that variable is not used in the specified models.

The outcome is `prop_attn = dictionary-matching tokens / total report tokens`. A coefficient multiplied by 100 is a difference in percentage points of this share. Reports were standardised to English upstream; this analysis uses the supplied measure and does not independently validate the dictionary or translation.

The model formulas are:

- M0: `prop_attn_it = a + g Italy_i + d Post_t + b (Italy_i × Post_t) + e_it`.
- M1: `prop_attn_it = a_i + l_t + b (Italy_i × Post_t) + e_it`.
- M2: `prop_attn_it = a_i + l_t + sum_(k != 2010) b_k (Italy_i × 1[year = k]) + e_it`.
- M3a adds `sustain_it` to M1. The restricted robustness check estimates pooled and firm-FE comparisons using only 2010 and 2012.

`Post=1` from 2011 onward. Firm effects absorb time-invariant firm characteristics; year effects absorb shocks common to both groups. In M0, `d` is the change in Greece; the change in Italy is `d+b`. All reported standard errors are clustered by firm.

## Main and robustness estimates

All intervals below are 95% intervals using t(G−1) critical values. “Default” counts all explicit dummy coefficients in the small-sample adjustment; “nested-FE” leaves out the firm effects nested within firm clusters while retaining the year terms. These conventions scale the same underlying clustered covariance differently.

| Specification | Correction | Coefficient | SE | Estimate (pp) | 95% CI (pp) | Firm-years | Firms |
|---|---|---|---|---|---|---|---|
| M0: pooled pre/post | default | 0.038785 | 0.011571 | +3.88 | [+1.581, +6.176] | 962 | 96 |
| M1: firm and year FE | default | 0.039458 | 0.011463 | +3.95 | [+1.670, +6.221] | 962 | 96 |
| M3a: M1 plus sustain | default | 0.026431 | 0.009591 | +2.64 | [+0.739, +4.547] | 962 | 96 |
| 2012 vs 2010: pooled | default | 0.032724 | 0.013107 | +3.27 | [+0.670, +5.874] | 185 | 96 |
| 2012 vs 2010: firm FE | default | 0.032399 | 0.019179 | +3.24 | [-0.568, +7.047] | 185 | 96 |
| 2012 vs 2010: firm FE | nested-FE | 0.032399 | 0.013224 | +3.24 | [+0.615, +5.865] | 185 | 96 |

The main positive association remains after adding `sustain`, at +2.64 percentage points. This establishes robustness of the conditional association in this specification. It does not establish that report-type switching caused the coefficient reduction: the omitted-variable-bias decomposition is an algebraic identity on the same sample. Report type may also respond to the reform, in which case conditioning on it changes the question being estimated.

For the restricted firm-FE comparison, the interval includes zero under the default correction and excludes it under the nested-FE correction. Both conventions must therefore be reported. The distinction concerns inference rather than a changed point estimate. The workflow also checks the balanced subset to separate differences in sample composition from differences in standard-error correction.

Sources: `m0_m1_coefficients.csv`, produced by `scripts/m0_m1_did.py`; `m3_robustness_coefficients.csv` and its explanatory text, produced by `scripts/m3_robustness.py`. The machine-readable values and percentage-point conversions used here are in `validated_summary.csv`, produced by `scripts/build_validated_analysis.py`.

## Event study and pre-period checks

Each estimate below is the change in the Italy-minus-Greece reporting gap **relative to the same gap in 2010**, after the specified fixed effects. A negative pre-period coefficient does not say that Italian firms were below Greek firms in levels.

| Year | Estimate (pp) | 95% CI (pp) | Reading under the reported convention |
|---|---|---|---|
| 2007 | -0.55 | [-3.902, +2.802] | Interval includes zero |
| 2008 | -0.80 | [-3.022, +1.415] | Interval includes zero |
| 2009 | -1.38 | [-3.475, +0.715] | Interval includes zero |
| 2010 | 0 (reference) | Not estimated | Omitted reference year |
| 2011 | +0.60 | [-1.788, +2.993] | Interval includes zero |
| 2012 | +3.05 | [+0.357, +5.748] | Positive interval |
| 2013 | +3.41 | [+1.167, +5.649] | Positive interval |
| 2014 | +3.46 | [+0.305, +6.618] | Positive interval |
| 2015 | +3.35 | [+0.045, +6.654] | Positive interval |
| 2016 | +3.77 | [+0.790, +6.741] | Positive interval |
| 2017 | +5.52 | [+1.500, +9.533] | Positive interval |

The joint test of the pre-period coefficients does not reject zero (p = 0.634197). Their common negative sign and increasing magnitudes before the reference year trigger the warning stated in the plan. This is a warning, not formal evidence of a pre-trend. Conversely, failure to reject is not proof of parallel trends. The separate differential linear pre-trend test also does not distinguish its slope from zero (p = 0.902035); it does not support extrapolating drift, or assigning a direction of bias, from these noisy points.

The enactment-year interval includes zero. The subsequent annual point estimates are positive and their reported individual intervals exclude zero, with the largest annual estimate at the end of the observation window. This describes the observed timing; it does not test phased compliance as a mechanism.

Source: `m2_event_study_coefficients.csv`, `m2_event_study.txt` and [the figure](m2_event_study.png), produced by `scripts/m2_event_study.py`.

## Assessment against the plan

- **Positive DiD:** the main estimate is positive and its reported interval excludes zero. The corresponding full-sample checks under the nested-FE convention give the same qualitative conclusion, as recorded in `m3_robustness.txt`. This is evidence of a positive association within the specified design, not a proof of the theory.
- **Pre-period divergence:** it is not statistically detected, but the planned visual warning is triggered. The identifying assumption remains uncertain; the data do not establish a trend-bias direction.
- **Report-type control:** the positive coefficient continues to exclude zero when `sustain` is included. The robustness criterion is not triggered, but the causal role of report type remains unresolved.

## Verification, reflection and limits

The separate headline calculator reproduces the main coefficient with an absorbed-effects implementation, while the pooled estimate is also checked against group-period means. The project explains why the libraries' reported standard errors differ. These checks test numerical implementation; agreement would not detect an assumption shared by every run or establish a causal counterfactual. The original description of the independent check is kept as it was; the clean-copy rerun of 28 November only checks that the scripts reproduce their saved outputs, it is not a new independent verification.

The comparison with autonomous GLM and DeepSeek runs shows agreement in matching numerical specifications alongside consequential errors in interpretation. The mistakes record documents errors in units, formulas, test interpretation and causal explanations, together with how they were found. DeepSeek benefited from instructions updated after earlier GLM mistakes; the comparison therefore does not isolate model quality under identical context.

The main identification concern is a differential change affecting the two countries: common year effects cannot remove a country-specific shock. The firm-clustered intervals are those specified in the project and do not by themselves establish robustness to common country-level shocks. Dictionary coverage, report format and translation are further measurement limitations. The dataset does not observe the proposed board-composition mechanism.

The supported conclusion is a positive relative change in reported attention to gender equality. Causal attribution to the quota, and any claim about actual workplace equality, remain outside what this analysis establishes. For the full audit, read [mistakes.md](../mistakes.md), [comparison_runs.md](comparison_runs.md) and [the finalisation record](../verification/finalisation_notes.md).

## Provenance

This synthesis was put together on 28 November 2026 from the existing results; it does not describe a new autonomous model run. Descriptive quantities above come from `data_readme_stats.txt` and `m0_m1_did.txt`, produced by `scripts/make_data_readme_stats.py` and `scripts/m0_m1_did.py`. All model quantities come from the result files and generating scripts identified alongside the tables. The generator performs presentation conversions only and does not change the estimation sample or fit new regressions.

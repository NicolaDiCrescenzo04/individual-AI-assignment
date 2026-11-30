"""Assemble the final interpretation from saved workflow outputs; no estimation.

Run with uv run python scripts/build_validated_analysis.py.
All displayed estimates, interval conversions and sample sizes are written to
results/validated_summary.csv before the prose summary is written.
"""
from pathlib import Path
import csv
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results'


def read_csv(name):
    with (OUT / name).open(newline='') as handle:
        return list(csv.DictReader(handle))


def row_named(rows, model_prefix, term):
    matches = [r for r in rows if r['model'].startswith(model_prefix) and r['term'] == term]
    if len(matches) != 1:
        raise ValueError(f'Expected one result for {model_prefix}, {term}')
    return matches[0]


main = read_csv('m0_m1_coefficients.csv')
robust = read_csv('m3_robustness_coefficients.csv')
event = read_csv('m2_event_study_coefficients.csv')
selected = [
    ('M0: pooled pre/post', row_named(main, 'M0 coefficients', 'italy:post'), 'default', 'm0_m1_coefficients.csv', 'scripts/m0_m1_did.py'),
    ('M1: firm and year FE', row_named(main, 'M1 coefficient', 'quota'), 'default', 'm0_m1_coefficients.csv', 'scripts/m0_m1_did.py'),
    ('M3a: M1 plus sustain', row_named(robust, 'A2 - M3a', 'quota'), 'default', 'm3_robustness_coefficients.csv', 'scripts/m3_robustness.py'),
    ('2012 vs 2010: pooled', row_named(robust, 'B-i - 2x2', 'italy:d2012'), 'default', 'm3_robustness_coefficients.csv', 'scripts/m3_robustness.py'),
    ('2012 vs 2010: firm FE', row_named(robust, 'B-ii - firm-FE', 'quota'), 'default', 'm3_robustness_coefficients.csv', 'scripts/m3_robustness.py'),
    ('2012 vs 2010: firm FE', row_named(robust, 'B-ii - firm-FE', 'quota'), 'nested-FE', 'm3_robustness_coefficients.csv', 'scripts/m3_robustness.py'),
]
records = []
for label, result, convention, source, script in selected:
    lo_key, hi_key = 'ci95_tGm1_low', 'ci95_tGm1_high'
    se_key = 'se_clustered'
    if convention == 'nested-FE':
        lo_key, hi_key = 'ci95_tGm1_nested_fe_low', 'ci95_tGm1_nested_fe_high'
        se_key = 'se_nested_fe'
    beta, se, low, high = [float(result[k]) for k in ('coef', se_key, lo_key, hi_key)]
    records.append(dict(model=label, convention=convention, coefficient=beta, standard_error=se,
                        ci_low=low, ci_high=high, coefficient_pp=beta*100,
                        ci_low_pp=low*100, ci_high_pp=high*100,
                        n=int(result['n_firm_years']), firms=int(result['n_firms_clusters']),
                        source=source, script=script))

event_records = []
for result in event:
    if not result['term'].startswith('ev_'):
        continue
    year = int(result['term'].removeprefix('ev_'))
    beta, low, high = [float(result[k]) for k in ('coef', 'ci95_tGm1_low', 'ci95_tGm1_high')]
    event_records.append(dict(year=year, beta=beta, low=low, high=high))
event_records.sort(key=lambda x: x['year'])
if [x['year'] for x in event_records] != [2007, 2008, 2009, 2011, 2012, 2013, 2014, 2015, 2016, 2017]:
    raise ValueError('Unexpected event-study years')

# Read the specific tests, rather than inventing p-values from rounded tables.
event_text = (OUT / 'm2_event_study.txt').read_text()
joint_match = re.search(r'p, F\(q, G-1\) = F\(3, 95\).*?: ([0-9.]+);', event_text)
trend_match = re.search(r'p under t\(G-1\) = t\(95\).*?: ([0-9.]+)', event_text)
if not joint_match or not trend_match:
    raise ValueError('Cannot locate the saved joint pre-test or trend-test p-value')
joint_p, trend_p = float(joint_match[1]), float(trend_match[1])

with (OUT / 'validated_summary.csv').open('w', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=list(records[0]))
    writer.writeheader()
    writer.writerows(records)

table = '\n'.join(
    f"| {r['model']} | {r['convention']} | {r['coefficient']:.6f} | {r['standard_error']:.6f} | "
    f"{r['coefficient_pp']:+.2f} | [{r['ci_low_pp']:+.3f}, {r['ci_high_pp']:+.3f}] | {r['n']} | {r['firms']} |"
    for r in records)
event_table = []
for result in event_records:
    if result['year'] == 2011:
        event_table.append('| 2010 | 0 (reference) | Not estimated | Omitted reference year |')
    reading = 'Interval includes zero' if result['low'] <= 0 <= result['high'] else 'Positive interval'
    event_table.append(f"| {result['year']} | {result['beta']*100:+.2f} | "
                       f"[{result['low']*100:+.3f}, {result['high']*100:+.3f}] | {reading} |")

m1, controlled = records[1], records[2]
summary = f'''# Validated analysis: gender-equality attention in corporate reports

## Question and answer

The main question compares the change in Italian firms' reporting between 2007–2010 and 2011–2017 with the change in Greek firms over the same periods. The main firm- and year-fixed-effects estimate is {m1['coefficient']:.6f}, or **{m1['coefficient_pp']:+.2f} percentage points of report text**, with a firm-clustered 95% confidence interval of [{m1['ci_low_pp']:+.3f}, {m1['ci_high_pp']:+.3f}] percentage points under the default correction and t-based critical values.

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
{table}

The main positive association remains after adding `sustain`, at {controlled['coefficient_pp']:+.2f} percentage points. This establishes robustness of the conditional association in this specification. It does not establish that report-type switching caused the coefficient reduction: the omitted-variable-bias decomposition is an algebraic identity on the same sample. Report type may also respond to the reform, in which case conditioning on it changes the question being estimated.

For the restricted firm-FE comparison, the interval includes zero under the default correction and excludes it under the nested-FE correction. Both conventions must therefore be reported. The distinction concerns inference rather than a changed point estimate. The workflow also checks the balanced subset to separate differences in sample composition from differences in standard-error correction.

Sources: `m0_m1_coefficients.csv`, produced by `scripts/m0_m1_did.py`; `m3_robustness_coefficients.csv` and its explanatory text, produced by `scripts/m3_robustness.py`. The machine-readable values and percentage-point conversions used here are in `validated_summary.csv`, produced by `scripts/build_validated_analysis.py`.

## Event study and pre-period checks

Each estimate below is the change in the Italy-minus-Greece reporting gap **relative to the same gap in 2010**, after the specified fixed effects. A negative pre-period coefficient does not say that Italian firms were below Greek firms in levels.

| Year | Estimate (pp) | 95% CI (pp) | Reading under the reported convention |
|---|---|---|---|
{chr(10).join(event_table)}

The joint test of the pre-period coefficients does not reject zero (p = {joint_p:.6f}). Their common negative sign and increasing magnitudes before the reference year trigger the warning stated in the plan. This is a warning, not formal evidence of a pre-trend. Conversely, failure to reject is not proof of parallel trends. The separate differential linear pre-trend test also does not distinguish its slope from zero (p = {trend_p:.6f}); it does not support extrapolating drift, or assigning a direction of bias, from these noisy points.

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
'''
(OUT / 'validated_analysis.md').write_text(summary)
print('Saved results/validated_summary.csv and results/validated_analysis.md')

# summary.md — agent run GLM

All numbers below come from files in `results/agent_run_glm/`, all produced by
`scripts/agent_run_glm/run_analysis.py` (a single script; the console log is
`run_log.txt`). Unit of the outcome, from the formula in `data/raw/metadata.txt`:
`prop_attn` = (dictionary-matching tokens) / (total tokens) — the share of report
text on gender-equality topics; 0.01 = 1 percentage point (pp) of report text.
Standard errors are clustered by `companyid`; two conventions are reported
throughout (choices.md, item 5): **S** = CR1 with Stata-like correction, t(95)
CIs; **P** = plain CR0, normal-z CIs.

## Sample (no filters; `run_log.txt`)

962 firm-years loaded, 96 firms, 0 duplicate (companyid, year_f) pairs, 0
missing values in any used column, so **no row was dropped in any model**.
Italy (ever `quota=1`): 52 firms — 189 pre (2007–2010) and 330 post (2011–2017)
firm-years. Greece (always `quota=0`): 44 firms — 156 pre, 287 post. Verified in
code: `quota == italy × 1[year_f ≥ 2011]` on all 962 rows, so Greece is a pure
never-treated group. Raw means (`descriptives_pre_post.csv`): Italy 0.0527 pre →
0.0833 post; Greece 0.0550 pre → 0.0468 post.

## Answer to the question (plan.md)

**The share of report text on gender-equality topics rose by ≈ 3.9 pp more in
Italian firms than in Greek firms after the 2011 quota, relative to 2010.**

- **M1 (main, two-way FE DiD, `m1_twfe.txt`)**: β = **0.0395** (SE 0.0115; 95% CI
  [0.0167, 0.0622] under S, [0.0184, 0.0605] under P; p = 0.0009 S, 0.0002 P;
  N = 962, 96 clusters, R² = 0.687). That is 0.748× Italy's pre-2011 mean level
  of 0.0527 (`m1_twfe.txt`, "Magnitude" block).
- **M0 (basic 2×2, `m0_did.txt`)**: β = **0.0388** (SE 0.0116; CI [0.0158,
  0.0618] S, [0.0163, 0.0613] P; p = 0.0012 S, 0.0007 P; R² = 0.034). The Italy
  main effect is −0.0022 (p = 0.89) and the Post main effect −0.0082 (p = 0.33):
  Italian and Greek firms started at statistically indistinguishable levels, and
  Greek firms on average did not increase after 2011. The two estimates are
  close because the firm-FE and country-composition adjustments barely move the
  contrast.

## M2 — event study, year by year (`m2_event_study.txt`, `m2_event_study_coefs.csv`, figure `m2_event_study.png`)

Each β_k is the Italy-vs-Greece gap relative to 2010 (reference, set to 0);
convention-S p-values, with P in the CSV:

| year | β_k | p(S) | reading |
|---|---|---|---|
| 2007 | −0.0055 | 0.745 | null, tight around zero |
| 2008 | −0.0080 | 0.474 | null |
| 2009 | −0.0138 | 0.194 | null |
| 2010 | 0 (ref.) | — | reference year |
| 2011 | +0.0060 | 0.618 | law year: no jump yet |
| 2012 | +0.0305 | 0.027 | first significant divergence |
| 2013 | +0.0341 | 0.003 | stable at ~3.4 pp |
| 2014 | +0.0346 | 0.032 | stable |
| 2015 | +0.0335 | 0.047 | stable (p = 0.031 under P) |
| 2016 | +0.0377 | 0.014 | drift upward |
| 2017 | +0.0552 | 0.008 | largest gap |

No pre-2011 coefficient is significantly different from zero and none trends
toward divergence; joint test H0: β_2007 = β_2008 = β_2009 = 0 gives F(3, 95) =
0.57, p = 0.634 (χ²(3) = 1.72, p = 0.633). Divergence appears one year after the
law (2012) — plausible given reports cover the year and the law had a phased
compliance schedule (metadata.txt) — then holds at 3–4 pp and grows to 5.5 pp by
2017.

## M3 — robustness

- **M3(a) adding `sustain` (`m3_robustness.txt`)**: β = **0.0264** (SE 0.0096;
  CI [0.0074, 0.0455] S, [0.0088, 0.0441] P; p = 0.0070 S, 0.0033 P). The
  estimate falls by 0.0130 vs M1 but stays significant at 1%. Sustainability
  reports carry +0.115 more gender-equality share than annual reports
  (p < 0.0001), the strongest predictor in the model.
- **Decomposition of the M1→M3(a) drop (`m3_decomposition.txt`)**: the gap
  (0.0130) equals sustain_coef (0.1151) × LPM_coef (0.1131) = 0.0130, i.e.
  **100% of the drop is report-type composition**: after 2011 Italian firms
  shifted toward sustainability reports, which mention gender more. The LPM
  itself (M3(d), `m3_aux_sustain_lpm.txt`) puts the switch at +11.3 pp in
  probability — significant under P (p = 0.0496) but not under S (p = 0.0685);
  under the more conservative convention S this composition shift is only
  marginally significant, the one place in this run where the two conventions
  disagree on the 5% level.
- **Secondary question, 2012 vs 2010**: on the two-year sample only
  (`m3_robustness_2012vs2010.txt`, 962 → 185 rows after the year restriction,
  all 96 firms retained): β = **0.0327** (SE 0.0131; CI [0.0067, 0.0587] S,
  [0.0074, 0.0581] P; p = 0.014 S). Full panel with Post = 1[year ≥ 2012]
  (`m3_robustness_post2012_fullsample.txt`): β = **0.0415** (CI [0.0169, 0.0660]
  S, [0.0188, 0.0642] P; p = 0.0011 S). The event-study β_2012 (+0.0305) is the
  same comparison with all years in the year FE; all three agree.

## "What would prove the theory wrong" — the three points

1. **"DiD estimate zero or negative, or CI clearly includes zero"** — *not
   observed*. M1 β = +0.0395 with 95% CIs excluding zero under both cluster
   conventions (p = 0.0009 S, 0.0002 P); M0 and all M3 variants agree in sign
   and significance.
2. **"Pre-trends: Italy and Greece already diverging before 2011"** — *not
   observed*. β_2007 = −0.0055 (p = 0.745), β_2008 = −0.0080 (p = 0.474), β_2009
   = −0.0138 (p = 0.194); all slightly negative and insignificant, i.e. if
   anything Italy drifted marginally *below* Greece, and the joint test cannot
   reject zero (F(3, 95) = 0.57, p = 0.634). The parallel-trends assumption is
   consistent with the data over the three usable pre-years.
3. **"Effect disappears once report type is controlled"** — *not observed, but
   with an important qualification*. With `sustain` controlled the estimate
   drops from 0.0395 to 0.0264 (−33%) and the decomposition attributes this drop
   entirely to the post-2011 switch toward sustainability reports; however a
   significant 2.6 pp within-report-type effect remains (p = 0.007). So part of
   the headline effect reflects *what kind of report* Italian firms issued
   rather than more gender talk *inside* each report — but the effect does not
   disappear.

## Bottom line and caveats

Italian listed firms' reports went from devoting ~5.3% of text to
gender-equality topics (pre-2011 mean, `descriptives_pre_post.csv`) to a
Italy-vs-Greece gap of ~3.9 pp after 2011, appearing one year after the law and
persisting through 2017. Under the parallel-trends assumption — which the event
study supports but cannot prove — the DiD design supports reading this as the
effect of the 2011 quota; I am not sure beyond that design, because year fixed
effects cannot absorb shocks that hit the two countries differently (e.g.
Greece's crisis-era reporting changes), and country is inferred from `quota`
since no country column exists. About a third of the headline number is
report-type composition (more sustainability reports), with the rest showing up
within reports of the same type.

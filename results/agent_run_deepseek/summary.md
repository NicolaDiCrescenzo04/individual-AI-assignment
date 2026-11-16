# summary.md — did Italian firms talk more about gender equality after the 2011 board quota?

Agent: `DeepSeek V4.1 Flash Free`. Everything below comes from files in
`results/agent_run_deepseek/`, produced by `scripts/agent_run_deepseek/00_descriptives.py` …
`05_tables.py` (driver `run_all.sh`). Tables are collected in `tables.md`.

**Outcome and units.** `prop_attn` = dictionary tokens on gender-equality themes ÷ total report
tokens (`data/raw/metadata.txt`). So a coefficient of 0.0395 means 3.95 percentage points of the
words in a report. All models use all 962 firm-years (96 firms: 52 Italian, 44 Greek); no row is
dropped, and the 336 exact zeros are kept.

---

## 1. Answer to the question

**About +3.95 percentage points of report text** (M1, two-way fixed-effects DiD):

| | estimate | SE (cluster by firm) | 95% CI | p | N | firms |
|---|---|---|---|---|---|---|
| M1 `Italy × Post` | **+0.0395** | 0.0115 | [+0.0167, +0.0622] | 0.001 | 962 | 96 |

Source: `m1_main.csv`, `tables.md` Table 1; script `02_m1.py`. `Post = 1[year_f ≥ 2011]`;
firm and year fixed effects; the Italy main effect and the Post main effect are absorbed.

The basic 2×2 (M0) gives almost the same number, +0.0388 (SE 0.0116, CI [+0.0158, +0.0618],
p = 0.001), and its main effects say there was **no pre-existing level gap**: Italy −0.0022
(p = 0.893) and Post −0.0082 (p = 0.335). Source: `m0_basic_did.csv`. For scale, the Italian mean
in 2010 was 0.0506 and the Greek mean 0.0504 (`descriptives.csv`, `tables.md` Table 0), so the
estimated change is large relative to the pre-period level of the outcome, not a marginal tweak.

Year by year, from the event study (each number is the Italy-minus-Greece gap in that year
**relative to the same gap in 2010**, not a level difference between the countries;
`m2_event_study.csv`, `tables.md` Table 2):

- 2007 −0.0055 (p = 0.745), 2008 −0.0080 (p = 0.474), 2009 −0.0138 (p = 0.194): all small and all
  insignificant. Being relative to 2010, these say the Italy−Greece gap was *smaller* in 2007–2009
  than in 2010, by 0.55, 0.80 and 1.38 points. They are all negative and grow in size toward 2010 —
  the pattern the plan asks me to flag as a warning, though none is significant and the joint test
  does not reject (p = 0.634 below). The flag is computed explicitly in `m2_event_study.txt`
  (DRIFT FLAG line).
- 2011 +0.0060 (p = 0.618): essentially nothing in the year of enactment.
- 2012 +0.0305 (p = 0.027), 2013 +0.0341 (p = 0.003), 2014 +0.0346 (p = 0.032),
  2015 +0.0335 (p = 0.047), 2016 +0.0377 (p = 0.014), 2017 +0.0552 (p = 0.008): a jump from
  2012 on, flat at roughly 3–4 points for five years, then higher in 2017.
- Joint test that all 2011–2017 coefficients are zero: F(7,95) = 2.123, p = 0.048
  (`m2_joint_tests.csv`).

The timing (nothing in 2011, a jump in 2012) matches the phased compliance schedule described in
`metadata.txt`, but that is a description of the pattern, not a causal test. Figure:
`m2_event_study.png`.

**Robustness (M3, `m3_robustness.csv`, `tables.md` Table 3).**

- Adding `sustain`: +0.0264 (SE 0.0096, CI [+0.0074, +0.0455], p = 0.007). The control itself is
  +0.1151 (p < 0.001): sustainability reports contain much more gender-equality text.
- 2012 as the post period, full panel: FE +0.0415 (SE 0.0124, p = 0.001); 2×2 +0.0419
  (SE 0.0125, p = 0.001).
- 2010 vs 2012 only (185 rows, 777 dropped because only those two years are used): 2×2 +0.0327
  (SE 0.0131, CI [+0.0067, +0.0587], p = 0.014); the same sample with firm and year FE gives
  +0.0324 but SE 0.0192. That last SE is inflated by the small-sample correction: with 98
  parameters and 87 residual df the CR1 factor is 2.14, so p = 0.094 under CR1 + t(95) but 0.014
  under CR0 + normal. The two-year FE model is the one case in this run where the significance
  verdict depends on the convention; the 2×2 version (4 parameters) does not have the problem.
- Treating each firm's own `quota` date as the treatment switch changes nothing (+0.0395): the
  treatment columns are identical because the only firm that differs (companyid 58) has no 2011
  row. (This check would have failed if any |`did` − `did_quota`| were non-zero; the script prints
  the maximum, which is 0.)

So the answer holds in sign and rough size across every specification: **positive, between +2.64 and
+4.19 percentage points of report text**, with the main estimate at 3.95.

---

## 2. The three ways the theory could have been proved wrong

**(1) "The DiD estimate is zero or negative, or its confidence interval clearly includes zero."**
This did **not** happen. The estimate is +0.0395 with CI [+0.0167, +0.0622], which excludes zero;
it also excludes zero under the uncorrected convention (SE 0.0108, p < 0.001), and M0, M3a, the full-panel
2012 versions and the 2010-vs-2012 2×2 are all positive and significant. The only estimate whose interval includes zero is
the 2010-vs-2012 *fixed-effects* model under CR1 (CI [−0.0057, +0.0705]), and its own 2×2
counterpart on the same 185 rows excludes zero. This criterion is not met.

**(2) "Italian and Greek firms were already diverging before 2011 (pre-trends)."**
No divergence is *detected*: the 2007–2009 coefficients are −0.0055, −0.0080 and −0.0138, each
insignificant, joint F(3,95) = 0.573 (p = 0.634), and the joint equality test across the three pre
years gives F(2,95) = 0.195 (p = 0.823) (`m2_joint_tests.csv`).

**Warning, as the plan requires, and not as proof:** all three pre-period coefficients have the
same sign (negative) and their magnitude grows toward the reference year 2010 (−0.55, −0.80,
−1.38 percentage points). Because they are measured relative to 2010, this means the Italy−Greece
gap in each of 2007–2009 was smaller than in 2010 and the shortfall grew as 2010 approached; it
does not mean Italy was below Greece (the level gap is −0.0022, p = 0.893 in M0). If the gap had
kept moving in the direction it moved between 2009 and 2010, part of the post-2011 gap would
appear without any law, so this warning cuts *against* the finding, not for it. On the other hand
the three pre points are not on a straight line, the magnitudes are at most 1.4 points against a
3.95-point estimate, and the joint test does not reject (p = 0.634); I therefore record the warning
without treating it as evidence of divergence. Three pre years is weak power, and **I am not sure**
the pre-period is clean.

This criterion is therefore *not* met in the sense of a detectable divergence, but it is not
cleared cleanly either.

**(3) "The effect disappears once report type (`sustain`) is taken into account."**
It does not disappear, but it shrinks: 0.0395 → 0.0264, still positive and significant
(p = 0.007). The estimate falls by 0.0130 when `sustain` enters, and `sustain` itself is worth
+0.1151 (p < 0.001). That drop is exactly the product of how much report type matters for
`prop_attn` and how much the law is associated with report type (an omitted-variable-bias
identity with the same sample and the same fixed effects), so its size is not evidence that
report-type switching is the mechanism — it only says the two things move together. Italian
firms did move into sustainability reports more (share 0.365 in 2007–2010 vs 0.430 in 2011–2017,
`sample_audit.txt`), but **I am not sure** whether that switch is a channel of the same response
to the law or a separate change: if it is a channel, controlling for it removes part of the effect
rather than cleaning it. This criterion is not met, and the data cannot rule out the
report-type story.

---

## 3. What this design can and cannot say

- The comparison is two countries, one treated, with no randomisation. The estimate is a DiD
  under a parallel-trends assumption; it is **not** an estimate of the causal effect of board
  composition, and I make no causal claim. The board seats themselves are not in the data, so the
  mechanism in the theory (more women on boards → more talk about gender equality) is untested
  here; only the reduced-form Italy-vs-Greece change is measured.
- Greece had a severe recession in this window. Year fixed effects absorb shocks common to both
  countries, but not a Greece-specific trend in reporting; that is the main threat I cannot rule
  out, and it would work in the direction of the finding.
- `prop_attn` is a dictionary share of machine-translated text, so it mixes changes in topic
  attention with changes in report length, format and translation quality. The `sustain` control
  addresses only one part of that.
- Firm 58 has no 2011 row (its `quota` turns 1 in 2012); it contributes 5 rows and does not change
  any conclusion.

## 4. Formula check (AGENTS.md)

| model | formula in `plan.md` | term whose coefficient answers the question | present in the estimated formula? |
|---|---|---|---|
| M0 | `prop_attn = a + g·Italy + d·Post + b·(Italy×Post)` | `Italy×Post` | yes (`italy:post`) |
| M1 | `prop_attn = a_i + λ_t + b·(Italy×Post)` | `Italy×Post` | yes (`did` with firm + year dummies) |
| M2 | `prop_attn = a_i + λ_t + Σ β_k·(Italy×1[year=k])` | each `β_k` | yes (11 interactions, 2010 omitted) |
| M3 | M1 + `sustain`; 2012 vs 2010 | `Italy×Post`, `Italy×Post2012` | yes (`did`, `did2012`) |

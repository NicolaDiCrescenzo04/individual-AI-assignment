# plan_template.md — reusable DiD plan

Template version of `plan.md`. Every `<placeholder>` in angle brackets is filled in
by the user for the new dataset; the models, the reporting rules and the
falsification criteria stay identical across datasets. Agent: OpenCode,
model: `<model_name>`.

## 0. Before you fill anything in

- Read `data/README.md` first. It documents the panel: rows, columns, unit
  identifier, time variable, missing values, panel gaps, and any known caveat
  about how group membership was inferred.
- Read `data/raw/metadata.txt` and derive every unit from the formula written
  there. Write the formula next to every number that uses it.
- Confirm, in the data, before writing any formula:
  - `<unit_id_col>` is unique within `<time_col>`;
  - `<time_col>` is an integer calendar year (not an index), and the pre/post
    split can be defined from it;
  - there is exactly one treated group and one control group;
  - treatment starts in the same year `<treatment_start_year>` for all treated
    units — if adoption is staggered, stop: this template does not cover it;
  - there are pre years and post years on both sides of `<treatment_start_year>`,
    and how many;
  - the treated definition is available from a membership column or a list
    (see §2). If it is not, stop and say what is missing rather than inferring it
    from outcomes.
- Never modify anything in `data/raw/`.

## 1. Question

By how much did `<outcome_col>` change in treated units (`<treated_label>`)
between `<first_year>`–`<treatment_start_year> − 1` and `<treatment_start_year>`–`<last_year>`,
compared with the change in control units (`<control_label>`) over the same
periods?

The pooled pre period in the question and in §4 is defined by the treatment
start year, not by the reference year. The event study uses `<reference_year>` as
its omitted reference year. Default:
`<reference_year> = <treatment_start_year> − 1`, the last year before treatment
starts. If another reference year is used, state why: it changes the estimand of
the event study, because every event-study coefficient is measured relative to
that year, but it does not change the pooled pre period used in M0/M1.

If a secondary robustness question restricts the comparison to a single pair of
years (e.g. year A vs year B), say so explicitly and note that a full-panel
specification with `Post` redefined to start later is a different estimand, not
the same one.

## 2. Treated-group definition (fix this before looking at outcomes)

- Define treated units from a group-membership column `<treated_col>` taking the
  value `<treated_value>`, or from an explicit list of unit ids
  `<treated_unit_ids>`. Everyone else in the sample is the control group.
- Never define the treated group from `<outcome_col>`, and never from
  post-treatment data alone (for example "units whose `<outcome_col>` jumps after
  `<treatment_start_year>`"). Either construction puts the outcome on the
  right-hand side of the group definition and makes the DiD result mechanical
  rather than estimated.
- If the only available membership information is indirect (for example a
  policy-period flag that is 0 for everyone before `<treatment_start_year>` and 1
  afterwards only for one group), state that inference, its limitations, and
  check for units whose first "1" appears later than `<treatment_start_year>`
  only because of a panel gap. A gap is not a later adoption date.
- Do not use a policy-period indicator as a membership variable if a real
  membership column exists: the period indicator is defined by the date, so it
  cannot also identify the group.
- Record here: source column or list, number of treated units, number of control
  units, and the exact rule used.

## 3. Theory

State the mechanism through which treatment starting in `<treatment_start_year>`
is expected to move `<outcome_col>`, and what in the data would be needed to test
that mechanism directly. If the mechanism's intermediate variables are not
observed, say so: the design then estimates an association, not the mechanism.

Control units provide the counterfactual only under parallel trends and the
absence of differential shocks between the groups that coincide with
`<treatment_start_year>`. Neither assumption is established by the estimates
alone.

## 4. How to test it

### Notation

- `i` = unit, given by `<unit_id_col>`; `t` = `<time_col>`, calendar year, integer.
- `Y_it` = `<outcome_col>` for unit `i` in year `t`.
- `D_i = 1` if unit `i` is in the treated group (defined in §2), `0` for control units.
- `Post_t = 1` if `<time_col>` for that observation is `≥ <treatment_start_year>`, `0` otherwise.
- `r` = `<reference_year>` (default `<treatment_start_year> − 1`).
- Clusters = `<cluster_col>` (default `<unit_id_col>`).
- Controls = `<control_cols>` (optional; used in M3 only).

### Groups and periods

- Treated group: `<treated_label>` (`D_i = 1`). Control group: `<control_label>` (`D_i = 0`).
- Pre period for M0/M1: `<first_year>`–`<treatment_start_year> − 1`. Post period: `<treatment_start_year>`–`<last_year>`.
- Event-study reference year: `<reference_year>` (default `<treatment_start_year> − 1`); it affects M2 only, not the pooled pre period above.
- Event window for M2: every year present in the panel, unless `<event_window>` is set; if it is set, say which years are dropped and why.
- Sample: all unit-years, including an unbalanced panel as observed. Do not drop any row unless you explain why and report N before and after, together with the reason, for every filter, merge or drop. Do not impute missing outcome values. If panel gaps could matter, report a balanced-panel version of M1 as a robustness check.

### M0 — Basic DiD (2x2)

```
Y_it = α + γ · D_i + δ · Post_t + β · (D_i × Post_t) + ε_it
```

- `D_i = 1` for treated units (`<treated_col> = <treated_value>`, or in `<treated_unit_ids>`).
- `Post_t = 1` if `<time_col> ≥ <treatment_start_year>`.
- `γ`: treated-minus-control difference in the pre period.
- `δ`: post-minus-pre change in the control group, the reference group. The
  corresponding change in the treated group is `δ + β`.
- **`β` is the DiD estimate and answers the question**: the extra change in
  treated units after `<treatment_start_year>`, compared with control units.
- All years are pooled; `Post_t` is defined from the calendar year, so control
  units are never treated inside the panel.

### M1 — Main estimate (two-way fixed effects DiD)

```
Y_it = α_i + λ_t + β · (D_i × Post_t) + ε_it
```

- `α_i`: unit fixed effects, absorbing each unit's own average level of `<outcome_col>`.
- `λ_t`: year fixed effects, absorbing shocks common to all units in a given year.
- `D_i = 1` for treated units; `Post_t = 1` if `<time_col> ≥ <treatment_start_year>`.
- **`β` is the DiD estimate and answers the question**: how much `<outcome_col>`
  changed in treated units after `<treatment_start_year>`, beyond the change in
  control units over the same years, comparing each unit with itself over time.
  `D_i` and `Post_t` are absorbed by the two sets of fixed effects and are not
  reported separately.

### M2 — Event study and pre-trend tests

```
Y_it = α_i + λ_t + Σ_{k ≠ r} β_k · (D_i × 1[<time_col>_it = k]) + ε_it
```

- `r = <reference_year>` is the omitted reference year; its coefficient is not
  estimated and is normalised to zero.
- **`β_k` answers the question for each year `k`**: the treated-minus-control
  difference in `<outcome_col>` in year `k`, relative to the reference year `r`.
  It is never a level difference between groups, and never a difference from the
  pre-period average.
- Plot `β_k` with 95% confidence intervals, one point per year in the event
  window; the reference year is shown as the omitted point at zero, labelled as
  the omitted year.
- Joint Wald test of the pre period: `H0: β_k = 0` for every `k <
  <treatment_start_year>` (all pre-period coefficients; the reference year is
  already normalised to zero and is not part of the test). Report the test
  statistic, its degrees of freedom, and the p-value under both conventions in §5.
- Linear differential pre-trend test, estimated on the pre years and the
  reference year only (`<time_col> ≤ r`):

```
Y_it = α_i + λ_t + ρ · (D_i × (<time_col>_it − r)) + ε_it
```

  - `ρ` is the treated-minus-control difference in the linear trend of
    `<outcome_col>` per year, measured relative to `r`. `H0: ρ = 0`. The sample
    is the years `≤ r`, and the reference year's observations do contribute to
    estimating `ρ`: there the trend variable is 0, and with unit and year fixed
    effects those observations enter the fit.
  - Report `ρ`, its standard error, and its 95% CI under both conventions.
  - Do not run this on post years and present it as a pre-trend test.
- Optional, descriptive only: a joint test that all post-period coefficients are
  zero. Label it as descriptive, since the question is asked of `β` and `β_k`,
  not of a joint post-period restriction.

### M3 — Robustness (optional)

```
Y_it = α_i + λ_t + β · (D_i × Post_t) + Σ_j θ_j · <control_cols>_jit + ε_it
```

- M1 with the controls `<control_cols>` added.
- **`β` answers the question** here too, now as the DiD estimate holding the
  controls fixed.
- Controls observed only after `<treatment_start_year>`, or plausibly affected by
  treatment, are "bad controls": `β` in M3 then no longer estimates the same
  quantity as `β` in M1. Say for each control whether it is pre-determined or
  potentially post-treatment. M3 tests the robustness of a conditional
  association; it does not identify a causal channel.

### Optional secondary question

If `<secondary_years>` is specified (e.g. "year A vs year B only"), restate the
estimand, run it separately from M1, and report it under its own heading. Do not
describe it as the same estimate as M1.

## 5. For every model, report

- The coefficient that answers the question: `β` in M0, M1 and M3; each `β_k`
  in M2, plus the joint pre-period test and the pre-trend `ρ`.
- Its standard error, clustered by `<cluster_col>` (`<cluster_col>` defaults to
  `<unit_id_col>`; if clustering is at a coarser level, name that level and say
  why).
- The 95% confidence interval under **both** conventions:
  1. `t(G − 1)`, where `G` is the number of clusters — the small-sample convention;
  2. the normal approximation.
  State which convention each reported p-value and interval uses, and report both
  wherever significance differs between them. When `G` is small, say so and note
  that inference is sensitive to the correction.
- `N` (unit-years) and `G` (number of clusters); for M2 also the number of units
  observed in each event year.
- Every number must appear in a file in `results/`; name the script that produced
  it. If a number is not there, add it to the script, rerun, then write it.
- Scripts run with `uv run`. Fix random seeds and log the prompt, the output and
  the model name of every model call.
- Describe results year by year (M2) or coefficient by coefficient (M0, M1, M3),
  reading them off the table, and apply every criterion in §6 before summarising.

## 6. What would prove the theory wrong

- The DiD estimate (`β` in M0/M1, or `β` in M3) is zero or negative, or its
  confidence interval clearly includes zero. An interval containing zero means
  the estimate does not distinguish a positive association from zero at that
  confidence level; it does not prove a zero effect.
- Treated and control units were already diverging before `<treatment_start_year>`
  (differential pre-trends), so the comparison is not credible. Operationally:
  the joint pre-period test rejects, **or** `ρ` is significant with either sign.
  A pre-trend is a problem whatever its sign; what differs is the direction of
  the bias in `β`. Say separately which way it would bias `β`: if `ρ` has the
  same sign as the post-period movement, `β` is overstated; if the opposite
  sign, `β` is understated. Do not claim the direction unless `ρ` is significant.
- Drift warning — flag, as a warning and not as proof: pre-period `β_k`
  coefficients that all have the same sign and grow in size as `k` approaches
  `r`, even if none is individually significant.
- The estimate no longer excludes zero once `<control_cols>` are included (M3).
  This weakens the robustness of the conditional association; it does not prove
  that those controls caused the original estimate, and if a control may itself
  respond to treatment it does not identify a mechanism or a direct effect.
- Design failure: if treated membership can only be derived from `<outcome_col>`
  or from post-treatment data alone (§2), the design cannot test the theory at
  all. Report that as a failure of the design, not as a null result.
- Before calling any check "verified", state what result of the check would have
  proved it wrong.

## 7. Analysis choices log

List every choice made while applying this template, at minimum: the filled-in
placeholder values; the reference year and the reason if it is not
`<treatment_start_year> − 1`; the event window; every dropped row, year or unit
with N before and after; the control set; the clustering level; the small-sample
convention used for each reported p-value; and any specification not listed here.
No causal claim is made unless the design in §2–§4 supports it; when it does not,
write "I am not sure".

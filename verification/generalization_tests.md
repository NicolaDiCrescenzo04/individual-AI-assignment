# Generalization tests for the DiD pipeline

Does `scripts/did_pipeline.py` give correct results on datasets other than the one it was built on? Four tests, run on 02/12/2026 with `uv run`. Every number below comes from a file in `results/`, named next to it.

How to rerun:

```
uv run python scripts/did_pipeline.py --config config/original.json
uv run python scripts/check_generic_vs_reference.py
uv run python verification/simulate_panel.py
uv run python scripts/did_pipeline.py --config config/sim_parallel.json
uv run python scripts/did_pipeline.py --config config/sim_pretrend.json
uv run python scripts/did_pipeline.py --config config/sim_null.json
uv run python verification/placebo_original.py
uv run python scripts/did_pipeline.py --config config/placebo_original.json
```

CIs below are 95% under t(G−1). The normal-convention CIs are in the same files, and here they never change whether zero or the true value is inside.

## T1 — Reproduce the original analysis

- What would have proved the pipeline wrong: any coefficient or SE differing from `results/m0_m1_coefficients.csv`, `results/m2_event_study_coefficients.csv` or `results/m3_robustness_coefficients.csv` by more than 1e-8, or a different N, G, joint pre-test p or drift flag.
- Result (`results/generic/original/reference_check.txt`, made by `scripts/check_generic_vs_reference.py`): PASS on every check.
  - M0 β = 0.038785 (SE 0.011571).
  - M1 β = 0.039458, SE 0.011463, N = 962, G = 96.
  - All ten event-study coefficients, the pre-trend slope (0.000699, SE 0.005663, N = 345) and M3 (0.026431) match to within 4e-16.
  - Joint pre-test p = 0.634197; drift flag True.
- Limit: this only shows that the generic code repeats the original fits. It can't catch an error that both share. That's what T2–T4 are for.

## T2 — Simulated panel with a known effect and parallel trends

Data: `data/simulated/sim_parallel.csv`, made by `verification/simulate_panel.py` (seed [20261202, 1]).
- Column names differ from the original: `school_id`, `period`, `score`, `group_flag`, `x1`.
- 120 units (48 treated), years 2008–2021, treatment start 2015, reference year 2014.
- 42 unit-years dropped at random, leaving 1638 rows.
- DGP: score = 0.1 + α_i + λ_t + 0.05·D_i·1[period ≥ 2015] + ε_it, with noise sd 0.08 (`results/verification/simulated_dgp.csv`).

- What would have proved the pipeline wrong: an M1 CI that excludes 0.05, a significant joint pre-test or slope, or a jump at the wrong year.
- Result (`results/generic/sim_parallel/coefficients.csv` and `tests.csv`):
  - M1 β = 0.0581, SE 0.0078, CI [0.0426, 0.0736]: it contains the true 0.05.
  - M0 β = 0.0574 (SE 0.0075).
  - Joint pre-test p = 0.650 (F(6, 119)). Slope ρ = 0.0017, SE 0.0034, p = 0.613. Drift flag False.
- Year by year, relative to 2014:
  - Pre coefficients (2008–2013): −0.022, −0.016, −0.028, −0.008, −0.032, −0.027. All six are negative, which is what happens when the reference year's own draw is high for the treated group: every coefficient shares that one draw. The joint test doesn't reject.
  - Post coefficients (2015–2021): 0.068, 0.044, 0.021, 0.005, 0.055, 0.044, 0.036.
- Null version: `sim_null` (true effect 0, seed [20261202, 3]).
  - M1 β = −0.0034, SE 0.0075, CI [−0.0183, 0.0116]; joint pre-test p = 0.853.
  - What would have proved the pipeline wrong: a CI excluding zero (possible by chance in 5% of draws, so it would have needed a second draw before calling it a bug).
- Limit: this is one draw per panel, not a Monte Carlo. It shows the pipeline isn't biased in an obvious way on this draw. It says nothing about the coverage of the CIs over repeated samples. I am not sure about coverage with 120 clusters and serially correlated errors, and I didn't test it.

## T3 — Placebo: treatment reassigned at random on the original data

Data: `data/simulated/placebo_original.csv`, made by `verification/placebo_original.py` (seed 20261203).
- 52 of the 96 firms are given `placebo_group = 1` at random.
- The real `quota` column is kept for provenance only; the config doesn't use it.

- What would have proved the pipeline wrong: a placebo estimate as large as the real one, or a permutation distribution centred away from zero. Either would mean the pipeline produces an "effect" whatever the treatment assignment.
- Result:
  - Written placebo panel (`results/generic/placebo_original/coefficients.csv`): M1 β = −0.0088, SE 0.0125, CI [−0.0336, 0.0159]; joint pre-test p = 0.751.
  - 200 permutations (`results/verification/placebo_permutation.txt`):
    - mean β = 0.0009, sd 0.0114, range −0.0346 to 0.0344;
    - none reaches |0.039458|, so the permutation p-value is 0/200 (0.0050 with the (1 + count)/(1 + 200) convention);
    - self-check: the real assignment run through the same function gives back 0.039457527560917 exactly.
- Reading: the real estimate lies outside the range of every random reassignment of the same 52/44 split. This is a check on the code and on how unusual the estimate is. It isn't evidence about the mechanism, and it doesn't answer the parallel-trends question.

## T4 — Simulated panel with a pre-trend

Data: `data/simulated/sim_pretrend.csv` (seed [20261202, 2]). Same design as T2 plus an extra +0.01 per year trend for treated units in every year.

- What would have proved the pipeline wrong:
  - the joint pre-test and the slope both failing to reject;
  - or ρ far from 0.01;
  - or M1 close to 0.05, which would mean the trend is hidden rather than showing up as bias.
- Result (`results/generic/sim_pretrend/coefficients.csv` and `tests.csv`):
  - The pre-trend is caught by both tests:
    - Joint pre-test F(6, 119) = 6.07, p = 1.4e-5.
    - Slope ρ = 0.0135, SE 0.0027, p = 2.0e-6 (t(G−1)); its CI (about 0.008 to 0.019) contains the true 0.01.
  - M1 β = 0.1328, CI [0.1168, 0.1489]. The expected value under this DGP is 0.05 + 0.01 × 7.05 = 0.1205 (`results/verification/simulated_dgp.csv`, `c_trend_to_post`), and the CI contains it. So the pipeline reports the biased DiD that the design implies, and the pre-trend tests are what warn about it.
  - Pre coefficients relative to 2014 (2008–2013): −0.064, −0.059, −0.036, −0.005, +0.011, +0.011.
- The drift flag is False here, and that is correct by its definition: it fires when pre coefficients of one sign grow toward the reference year. A linear trend measured relative to the last pre year gives coefficients that shrink toward it. So the drift warning catches a different pattern (the one in the original data) and can't stand in for the joint test and the slope. This is now written in AGENTS.md.

## What these tests do not cover

- Staggered adoption: the config takes a single `treatment_start`, so a design where groups start in different years can't be expressed, and two-way FE would be the wrong estimator for it anyway.
- More than two groups, and continuous treatment.
- Coverage over repeated samples (see T2).
- Whether a new dataset's treated group is defined correctly. That depends on its documentation, not on the code (AGENTS.md).

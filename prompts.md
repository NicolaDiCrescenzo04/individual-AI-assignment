# prompts.md

The prompts I gave the agent (OpenCode), collected in one place. The standing instructions every session loaded are in [AGENTS.md](AGENTS.md); the design every analysis prompt pointed to is in [plan.md](plan.md).

I didn't export full session transcripts, so this file only has what I wrote down at the time, mostly in [mistakes.md](mistakes.md). Where only part of a prompt was recorded, that's marked with [...]. Nothing here is rewritten from memory.

## How the sessions were set up

- One session per task, plan first. Each session started in Plan mode; I read the plan and only then switched to Build.
- Every session loaded AGENTS.md automatically. AGENTS.md grew during the project: each rule after the six starter rules was added after a specific mistake (see the last line of each entry in mistakes.md).
- Models: GLM-5.3-Flash Free for the workflow and the first agent run, DeepSeek V4.1 Flash Free for the second agent run. OpenCode web interface v2.2.5 from 16/11/2026.

## Workflow sessions (step by step)

### 1. Data documentation — 11/11/2026, GLM-5.3-Flash Free
Output: `data/README.md`, `scripts/make_data_readme_stats.py`, `results/data_readme_stats.txt`. Mistakes: M1, M2.

> Read data/raw/metadata.txt and inspect data/raw/data.csv. Then propose a data/README.md that lists every column with its meaning, type and units, its range, and its number of missing values; the unit of observation; the number of rows, firms and years; and anything in the data that does not match metadata.txt. Do not run any regression and do not interpret results.

### 2. M0 and M1 — 16/11/2026, GLM-5.3-Flash Free
Output: `scripts/m0_m1_did.py`, `results/m0_m1_did.txt`. Mistake: M3.

Plan first, then:

> use statsmodels for both models [...] cross-check M1 with linearmodels PanelOLS [...] write in the output which small-sample correction each library applies

### 3. M2 event study — 16/11/2026, GLM-5.3-Flash Free (new session)
Output: `scripts/m2_event_study.py`, `results/m2_event_study.txt`, `results/m2_event_study.png`. Mistakes: M4, M5.

Read the context files, then:

> first propose a plan, don't write or run anything yet

and list how to build the dummies, how to cluster, how to build the CIs, how to judge pre-trends, and every choice not in plan.md.

### 4. M3 robustness — 16/11/2026, GLM-5.3-Flash Free (new session)
Output: `scripts/m3_robustness.py`, `results/m3_robustness.txt`. Mistakes: M6, M7.

Plan first, and say:

> exactly which rows go in, how many firms are observed in both years, and whether you estimate it as a 2x2 or with firm fixed effects (and what the difference is)

### 5. Pre-trend direction test — 16/11/2026, GLM-5.3-Flash Free
Output: the "Direction check" in `results/m2_event_study.txt`. Mistake: M10.

I estimated the linear differential pre-trend myself first (prop_attn ~ italy × (year_f - 2010) + firm FE + year FE on 2007–2010, clustered by firm) and then asked the agent to add the same test to `scripts/m2_event_study.py`. The exact wording of that request wasn't recorded.

## Agent runs (no interaction)

### 6. GLM agent run — 16/11/2026, GLM-5.3-Flash Free (fresh session)
Output: `scripts/agent_run_glm/`, `results/agent_run_glm/`. Mistakes: M8, M9.

The whole of plan.md in one prompt, with no questions allowed: the agent had to make every choice on its own and list them in `results/agent_run_glm/choices.md`. The exact text wasn't saved.

### 7. DeepSeek agent run — 16/11/2026, DeepSeek V4.1 Flash Free (fresh session)
Output: `scripts/agent_run_deepseek/`, `results/agent_run_deepseek/`. Compared in `results/comparison_runs.md` and M10.

Same prompt as the GLM run, other model. It read AGENTS.md and plan.md after the rules from M8 and M9 had been added, so it didn't start from the same context as the GLM run.

## Generalizable pipeline (02/12/2026)

Goal: make the agent work on any panel dataset of the same shape (one treated group, one control group, one start year) and check that it gives correct results. Output: `plan_template.md`, `config/`, `scripts/did_pipeline.py`, `scripts/check_generic_vs_reference.py`, `verification/simulate_panel.py`, `verification/placebo_original.py`, the last section of AGENTS.md, and the tests in `verification/generalization_tests.md`. Mistakes: M11–M14 (M15 is mine).

Model: DeepSeek V4.1 Flash Free (`opencode/deepseek-v4.1-flash-free`). GLM-5.3-Flash Free answered "Model unavailable" that day. OpenCode v2.2.5. I first drove it from the command line (`opencode run`, one fresh session per task, plan agent then build agent). Two build runs didn't finish: one hung for about 50 minutes with no output, and one stopped at the 15-minute timeout without writing anything; another failed at once with ECONNRESET. From step 9 on I used the web interface (`opencode serve` on 127.0.0.1), where a new session starts in the build agent. Prompts below are verbatim and in order, including the ones whose run failed.

### 8. plan_template.md: plan — command line, plan agent
Output: the draft of plan_template.md (no file). Mistakes: M11, M12, M13.

> Read AGENTS.md, plan.md, data/README.md and data/raw/metadata.txt. I want to make this DiD analysis reusable on other panel datasets with the same structure (units observed over years, one treated group and one control group, a treatment that starts in one year for the whole treated group).
>
> Task: write plan_template.md, a template version of plan.md. Where plan.md has dataset-specific names, the template has placeholders in angle brackets that the user fills in: unit id column, time column (calendar year, integer), outcome column, treated-group definition (a column and the value that marks treated units, or an explicit list of unit ids), treatment start year, event-study reference year (default: the year before treatment starts), cluster column (default: the unit id), optional control columns.
>
> Keep the same models as plan.md, with every formula written in full in terms of the placeholders: M0 basic 2x2 DiD (outcome ~ 1 + treated + post + treated:post), M1 two-way fixed effects DiD (unit FE + year FE + treated x post), M2 event study with unit FE, year FE and treated x 1[year = k] for every k except the reference year, with a joint Wald test that all pre-period coefficients are zero and a linear differential pre-trend test on the pre-period (outcome ~ treated x (year - reference year) + unit FE + year FE, pre years and the reference year only). Optional M3: M1 with the controls. Say for every model which coefficient answers the question. Keep the reporting rules (clustered SE, 95% CI under both the t(G-1) and the normal convention, N and number of clusters) and the "What would prove the theory wrong" criteria, including the drift warning (pre coefficients with the same sign growing toward the reference year), written generically. Event-study coefficients are relative to the reference year. Add a short section saying the treated group must be defined from a group membership column or list, never from the outcome and never from post-treatment data alone, and that the user must check the data README before filling it in.
>
> Do not change plan.md. This session is plan only: propose the structure and the full text you would write, don't write any file yet.

### 9. plan_template.md: corrections — command line, build agent
The first attempt continued the plan session and hung with no output; the second, in a fresh session with the draft attached as a file, failed with ECONNRESET; the same prompt was sent once more in a web-interface session that had stayed in the plan agent, which answered with the corrected text but asked me to switch agents; the fourth attempt (command line, fresh session, draft attached) wrote the file. Prompt of the attempt that worked:

> The attached file plan_draft.md is the plan_template.md you proposed in an earlier plan session. Write it to plan_template.md in the repo root with these three corrections, everything else unchanged:
> 1. Question and "Groups and periods": the M0/M1 pre period is <first_year> to <treatment_start_year - 1>, not <first_year> to <reference_year>. The reference year only matters for M2; if a user picks a reference year other than treatment_start - 1, the pooled pre period does not change. That's the same distinction plan.md makes.
> 2. Linear pre-trend test: the reference-year observations do help estimate rho (they are the point where the trend variable is 0, and with unit and year FE they enter the fit). Remove the sentence saying rho is not estimated from that year; say instead that the sample is years <= r and the trend variable is 0 in r.
> 3. "What would prove the theory wrong": a pre-trend is a problem whatever its sign. Flag the comparison as not credible if the joint pre-period test rejects OR rho is significant, of either sign; then say separately which way it would bias beta (same sign as the post movement: beta overstated; opposite sign: beta understated), without claiming the direction unless rho is significant.
> Write the file and stop. Do not touch any other file.

The web-interface version said the same with "Good plan. Write plan_template.md with these three corrections, everything else as you proposed." in place of the first sentence.

### 10. Pipeline: plan — command line, plan agent
Output: the design of the pipeline (no file).

> Read AGENTS.md, plan_template.md, plan.md, data/README.md, data/raw/metadata.txt, scripts/m0_m1_did.py, scripts/m2_event_study.py and results/m0_m1_did.txt.
>
> Task: a config-driven DiD pipeline that runs the models in plan_template.md on any panel dataset of this shape.
>
> 1. config/original.json: the settings that reproduce the current analysis on data/raw/data.csv. Use JSON (pyyaml is not installed and I don't want a new dependency). Keys: data_path, unit_col, time_col, outcome_col, treated (either {"column": ..., "value": ...} for a group membership column, or {"from_indicator": ..., } for this dataset, or {"units": [...]} for an explicit list), treatment_start, reference_year, cluster_col, controls (list, may be empty), and a short "notes" string. This dataset has no country column: the existing scripts define treated firms as firms with quota = 1 in any row, and check that treated x post reproduces quota in every row and that the groups are 52/44 as in metadata.txt. The config must allow that and the pipeline must run that same check when the treatment comes from an indicator.
>
> 2. scripts/did_pipeline.py --config <file>: reads the config, prints the number of rows after every load, cast, filter or drop with the reason (AGENTS.md), checks for duplicate (unit, year) rows and missing values in the columns used, builds treated and post (post = year >= treatment_start), runs M0 (OLS outcome ~ 1 + treated + post + treated:post), M1 (outcome ~ treated_post + C(unit) + C(year)), M2 (event dummies treated x 1[year = k] for every k except reference_year, + C(unit) + C(year)), the joint Wald test that all pre coefficients are zero, the linear differential pre-trend slope on years <= reference_year (outcome ~ treated:year_c + C(unit) + C(year), year_c = year - reference_year), the drift warning from plan_template.md applied in code, and M3 = M1 plus controls if any are given. All SEs clustered by cluster_col with statsmodels (cov_type="cluster", same corrections as the existing scripts). For every coefficient report coef, SE, 95% CI under the normal convention and under t(G-1), and the p-value under both, plus N and G. Write a text report and a CSV of all coefficients to results/generic/<config file name without extension>/, and print the formulas exactly as estimated. Fix a seed even if nothing is random. Use only pandas, numpy, scipy, statsmodels, matplotlib (already in pyproject.toml); run it with uv run. It must not depend on any column name from this dataset: every name comes from the config. It must stop with a clear error if the reference year or the treatment start is outside the data, if either group is empty, or if there is no pre or no post period.
>
> Never modify data/raw/ and never change plan.md or the existing scripts. This session is plan only: propose the design, the functions, the exact formulas, how you will check the result against results/m0_m1_did.txt (M0 beta 0.038785, M1 beta 0.039458, SE 0.011463), and every choice not fixed by plan_template.md. Don't write any file yet.

### 11. Pipeline: build — first on the command line (timed out), then in the web interface
Output: `config/original.json`, `scripts/did_pipeline.py`, `scripts/check_generic_vs_reference.py`, `results/generic/original/`. Mistake: M14. Prompt that worked (web interface, new session):

> The file /Users/nicoladicrescenzo/Personale/opencode-prompts/01_pipeline_plan_approved.md is the design you proposed in an earlier plan session for config/original.json, scripts/did_pipeline.py and scripts/check_generic_vs_reference.py. Read it first. I approve it as written, including your four assumptions (controls ["sustain"] in original.json, expected_counts inside treated, hard error / listwise-delete rule for missing values, text report with an FE appendix). One simplification: for the rank check, numpy.linalg.matrix_rank on the design matrix is enough; when it fails, name the terms by dropping one column at a time, no pivoted QR. Keep the code as short as the design allows. Write the three files now, then run, from the repo root: "uv run python scripts/did_pipeline.py --config config/original.json" and "uv run python scripts/check_generic_vs_reference.py", and show me the last 40 lines of each output. Never modify data/raw/, plan.md or the existing scripts. If the check fails, say which values differ and fix the pipeline, not the checker or its tolerances.

### 12. Simulated panels and placebo: plan — web interface
Output: the design (no file).

> Read AGENTS.md, plan_template.md, scripts/did_pipeline.py and config/original.json.
>
> Task: verification/simulate_panel.py, which writes simulated panels to data/simulated/ (never data/raw/) plus a config for each in config/, so that I can check that scripts/did_pipeline.py recovers known effects on a dataset that is not this one. Fixed seed (numpy default_rng), print the seed and every parameter used, and write them into the "notes" of each config.
>
> Panels to generate, all with column names different from data/raw/data.csv (e.g. "region_code", "school_id", "period", "score", "group_flag", "x1"), 120 units, years 2008-2021, treatment start 2015, reference year 2014, about 40% of units treated, a unit effect, a common year effect, noise, and a few randomly dropped unit-years so the panel is unbalanced:
> - sim_parallel: parallel trends, true effect +0.05 in every post year, no pre-trend. Treated group given by a membership column.
> - sim_pretrend: same, but treated units have an extra linear trend of +0.01 per year in all years (so the pre-period diverges).
> - sim_null: parallel trends, true effect 0.
> Use a noise level that makes the +0.05 effect detectable with 120 units (say what standard deviation you chose and why).
>
> Also verification/placebo_original.py: takes data/raw/data.csv, randomly reassigns the treated status across firms (same number of treated firms as the original, 52 of 96, fixed seed), writes the placebo panel to data/simulated/ with a membership column and a config in config/, so that did_pipeline.py can be run on it. Then do the same for 200 permutations inside the script (calling the M1 estimation directly, not writing 200 files) and report the share of permutations with a |beta| at least as large as the original M1 beta (0.039458) as a permutation p-value. Print the seed.
>
> Run everything with uv run. This session is plan only: propose the design and what each panel's results should look like if the pipeline is right and if it is wrong. Don't write any file yet.

### 13. Simulated panels and placebo: build — web interface, same session
Output: `verification/simulate_panel.py`, `verification/placebo_original.py`, `data/simulated/`, `config/sim_*.json`, `config/placebo_original.json`, `results/generic/sim_*`, `results/generic/placebo_original/`, `results/verification/`.

> Approved, with your recommended choices: independent draws per panel, sigma = 0.08, x1 and region_code as described, keep quota in the placebo panel for provenance, no third comparison script. Write verification/simulate_panel.py and verification/placebo_original.py now, then run exactly the six commands in your Run section with uv run, and show me for each config: M1 beta, its clustered SE, both 95% CIs, the joint pre-test p (F(q, G-1)), rho with its p-value, the drift flag, and for the placebo script the permutation p-value, the permutation mean and sd of beta, and the self-check result. Also, in scripts/did_pipeline.py, the module docstring points to a file outside the repo (/Users/.../opencode-prompts/01_pipeline_plan_approved.md): replace that sentence with "The pipeline follows plan_template.md." and change nothing else in that file. Never modify data/raw/.

### 14. AGENTS.md section — web interface, new session
Output: the section "Using the DiD pipeline on a new dataset" at the end of AGENTS.md.

> Read AGENTS.md, plan_template.md, config/original.json, scripts/did_pipeline.py, verification/simulate_panel.py and verification/placebo_original.py. Task: add a section at the end of AGENTS.md titled "Using the DiD pipeline on a new dataset". Keep every existing rule unchanged. The section should be short bullet rules, in the same style as the existing ones, covering: read the dataset's README and metadata before filling anything in; copy plan_template.md to a plan for the new dataset and fill every placeholder, and copy config/original.json to config/<name>.json; define the treated group from a group membership column or an explicit list of units, never from the outcome and never only from post-treatment data, and if it has to be inferred (as quota is used for the original data) check the inference against an independent source and write that check down; the reference year and the treatment start come from the documentation, not from looking at the results; run uv run python scripts/did_pipeline.py --config config/<name>.json and read results/generic/<name>/; report both CI conventions; event-study coefficients are relative to the reference year; read the pre-trend joint test, the linear slope and the drift warning before the DiD estimate, and remember that the drift warning does not fire on a steady linear pre-trend (on the simulated sim_pretrend panel it is False while the joint test and the slope reject), so it never replaces the two tests; run verification/simulate_panel.py and verification/placebo_original.py once and check that the pipeline recovers the known effects before trusting it on new data. Write the file now and change no other file.

### 15. Relative paths in the outputs — web interface, new session
Output: paths relative to the repo root in `results/generic/*/config_used.json`, `report.txt` and `reference_check.txt`; coefficients and tests unchanged (the CSVs are byte-identical). Mistake: M14.

> Small fix, nothing else. scripts/did_pipeline.py and scripts/check_generic_vs_reference.py write absolute paths of my machine (/Users/...) into their outputs: "data_path" in results/generic/*/config_used.json, the "Figure saved:" and "Saved:" lines in results/generic/*/report.txt, and the "Generated:" line in results/generic/original/reference_check.txt. Change only how these paths are printed or stored, so that they are relative to the repo root (e.g. data/raw/data.csv, results/generic/original/report.txt). Keep resolving files from the repo root as now; do not change any computation, number, check or file name. Then rerun with uv run: the pipeline on config/original.json, config/sim_parallel.json, config/sim_pretrend.json, config/sim_null.json, config/placebo_original.json, and scripts/check_generic_vs_reference.py, and show me the output of "git grep -n /Users/ -- results/generic" (should be empty) and "git diff --stat". Never modify data/raw/.

## Not done with the agent

`verification/recompute_headline.py` (the headline number recomputed by hand) was written outside OpenCode. So were `verification/generalization_tests.md` and the entries M11–M15 in mistakes.md: I wrote them after checking the agent's output and rerunning every test.

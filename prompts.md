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

## Not done with the agent

`verification/recompute_headline.py` (the headline number recomputed by hand) was written outside OpenCode.

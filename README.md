# Corporate reporting on gender equality: analysis and agent audit

Individual AI Project, 20595 Business Analytics. I used the OpenCode agent (GLM-5.3-Flash Free and DeepSeek V4.1 Flash Free) to run a difference-in-differences analysis of how much attention Italian and Greek corporate reports give to gender equality around the Italian board-gender quota law of 2011, and I kept a record of where the agent went wrong and how I found out.

Everything for the submission is in this repository.

## Where to find each part

| Part | Where |
|---|---|
| Code of the agents | [`scripts/`](scripts) (code the agent wrote), [`AGENTS.md`](AGENTS.md) (standing instructions), [`plan.md`](plan.md) (the design every prompt pointed to), [`prompts.md`](prompts.md) (the prompts I gave) |
| Error analysis | [`mistakes.md`](mistakes.md): ten errors (M1–M10), each with where it was, how I found it, what is correct and why it happened. Supporting evidence in [`results/comparison_runs.md`](results/comparison_runs.md) and [`verification/`](verification) |
| Reflection | [`reflection.md`](reflection.md) |
| Results | [`results/validated_analysis.md`](results/validated_analysis.md): question, estimates, interpretation and limits |

## How the repository is structured

```
.
├── README.md                  this file
├── AGENTS.md                  standing instructions loaded by the agent in every session
├── plan.md                    question, theory, model formulas and what would prove the theory wrong
├── prompts.md                 the prompts I gave the agent, session by session
├── mistakes.md                error analysis: where the agent went wrong and how I found out
├── reflection.md              one-page reflection
├── data/
│   ├── README.md              every column, its meaning and units (written with the agent, checked by me)
│   ├── raw/                   the dataset and its metadata as given; never edited
│   └── derived/               empty: every script reads data/raw/ directly
├── scripts/                   all the code, in the order it runs
│   ├── make_data_readme_stats.py   numbers used in data/README.md
│   ├── m0_m1_did.py                M0 (2x2 DiD) and M1 (two-way fixed effects)
│   ├── m2_event_study.py           M2 event study, figure and pre-trend tests
│   ├── m3_robustness.py            M3 robustness: sustain control and 2012 vs 2010
│   ├── build_validated_analysis.py builds results/validated_analysis.md from the result files
│   ├── reproduce_workflow.sh       reruns the whole main workflow
│   ├── agent_run_glm/              GLM agent run, written in one go with no interaction
│   └── agent_run_deepseek/         DeepSeek agent run, same prompt, other model
├── results/
│   ├── validated_analysis.md       final interpretation
│   ├── comparison_runs.md          workflow vs the two agent runs vs the hand recomputation
│   ├── m0_m1_did.txt, m2_event_study.txt, m3_robustness.txt   outputs of the main workflow
│   ├── *.csv, m2_event_study.png   tables and figure
│   ├── agent_run_glm/              original GLM agent output, mistakes included
│   └── agent_run_deepseek/         original DeepSeek agent output
├── verification/
│   ├── recompute_headline.py       headline number recomputed without the agent
│   ├── recompute_headline_output.txt
│   ├── finalisation_notes.md       what was rerun and changed in the last pass
│   ├── plan_before_finalisation.md plan.md before the last editorial pass
│   └── editorial_changes.patch     diff of that pass
├── pyproject.toml, uv.lock, .python-version   Python environment
└── src/individualaiassignment/  placeholder created by `uv init`; not used (the code is in scripts/)
```

The brief's layout puts the code in `src/`. I kept it in `scripts/` instead, split into the main workflow and one folder per agent run, so it's clear which code came from which run.

## Suggested reading order

1. [`results/validated_analysis.md`](results/validated_analysis.md): what the analysis finds.
2. [`mistakes.md`](mistakes.md): where the agent went wrong.
3. [`results/comparison_runs.md`](results/comparison_runs.md): the step-by-step workflow against the two autonomous runs.
4. [`reflection.md`](reflection.md).
5. [`verification/finalisation_notes.md`](verification/finalisation_notes.md), [`plan.md`](plan.md), [`AGENTS.md`](AGENTS.md), [`prompts.md`](prompts.md), [`data/README.md`](data/README.md) as supporting material.

The folders `results/agent_run_glm/` and `results/agent_run_deepseek/` hold the original autonomous outputs, mistakes included. I kept them unchanged as evidence; they are not the final interpretation (see `ORIGINAL_OUTPUTS.md` in each folder).

## Reproduce the main workflow

Requirements: `uv` and the Python version in `.python-version`. Run from this folder; the lockfile pins the package versions.

```sh
uv sync --locked
bash scripts/reproduce_workflow.sh
```

This reruns the descriptive and main-analysis scripts, the separate headline calculator and the validated summary. It doesn't call any language model and doesn't touch `data/raw/`. It overwrites the main workflow outputs (and their run dates), so use a copy of the folder if you want to keep them byte for byte. The original agent-run outputs are not regenerated.

To rerun only the headline calculator:

```sh
uv run --no-sync python verification/recompute_headline.py
```

To rerun the two agent runs, use a separate copy of the folder (their outputs get overwritten; their summaries and choices lists are session records and are not recreated by Python):

```sh
# GLM agent run
uv run --no-sync python scripts/agent_run_glm/run_analysis.py

# DeepSeek agent run, in order
uv run --no-sync python scripts/agent_run_deepseek/00_descriptives.py
uv run --no-sync python scripts/agent_run_deepseek/01_m0.py
uv run --no-sync python scripts/agent_run_deepseek/02_m1.py
uv run --no-sync python scripts/agent_run_deepseek/03_m2.py
uv run --no-sync python scripts/agent_run_deepseek/04_m3.py
uv run --no-sync python scripts/agent_run_deepseek/05_tables.py
```

Offline, with the environment already installed: `uv run --offline --no-sync python <script>`.

## Provenance

The analyses were run in OpenCode with GLM-5.3-Flash Free and DeepSeek V4.1 Flash Free (dates and models for each step in `mistakes.md` and `prompts.md`). The DeepSeek run read AGENTS.md and plan.md after rules prompted by the GLM mistakes had been added, so the two runs didn't start from the same context and their agreement isn't a fully independent check. I didn't export full session transcripts; the prompts I recorded are in `prompts.md`.

On 28 November 2026 I did a last editorial pass and reran the main workflow from a clean copy. What changed, and what that rerun does and doesn't show, is in `verification/finalisation_notes.md`.

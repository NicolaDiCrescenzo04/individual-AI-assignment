# agents.md
- Never modify anything in data/raw/ .
- After every filter, merge or drop, print the number of rows and the reason.
- Every number in a write-up comes from a file in results/ ; name the script that made it.
- Follow plan.md. Ask before changing anything in it, and list every analysis choice you make.
- Fix random seeds, and log the prompt, output and model name of every model call.
- No causal claims unless the design supports them. Say "I am not sure" when you are not.

- Read data/README.md before touching the data.
- Derive every unit from the formula in data/raw/metadata.txt and write the formula next to it.
- Before writing any number, check that it appears in a results/ file. If it does not, add it to the script, rerun it, then write it. 
- When you explain why two numbers differ, test the explanation in code (e.g. turn the option off and recompute) before writing it.
- Describe results year by year or coefficient by coefficient from the table, and apply every criterion written in the plan before summarising.
- Write every model formula in full in the plan and check that the term whose coefficient answers the question is in it.
- When significance depends on a small-sample correction, report the result under each standard convention and say which one is which.
- Before calling something verified, say what result of the check would have proved you wrong.
- Event-study coefficients are relative to the omitted year: describe them that way, never as a level difference between groups.
- Run every script with uv run so all results come from the project environment.
- When you turn something written for one dataset into a template, keep separate every setting that only happens to share a value in that dataset (e.g. the reference year and the year before treatment).
- Never say that some rows or years do not contribute to an estimate unless dropping them leaves the estimate unchanged in code.
- When you rewrite a criterion from plan.md, keep its full scope: a pre-trend of either sign makes the comparison not credible; its sign only says which way the estimate is biased.
- Never point code or results to a file outside the repository; copy what is needed into the repo first and use paths relative to the repo root.
- Before stating whether a confidence interval contains a value, compute the comparison in code and print it.

## Using the DiD pipeline on a new dataset

- Read the dataset's `README` and `metadata.txt` before filling in anything; do not infer the panel's columns from the data alone.
- Copy `plan_template.md` to a plan for the new dataset and fill every `<placeholder>`; copy `config/original.json` to `config/<name>.json` and change only the dataset-specific values.
- Define the treated group from a group-membership column or an explicit list of units, never from the outcome and never only from post-treatment data. If membership has to be inferred (as `quota` is for the original data), check the inference against an independent source and write that check down.
- Take the reference year and the treatment start from the documentation, not from looking at the results.
- Run `uv run python scripts/did_pipeline.py --config config/<name>.json` and read `results/generic/<name>/` (`report.txt`, `coefficients.csv`, `tests.csv`).
- Report both CI conventions (normal and `t(G-1)`) for every coefficient, and say which one each p-value and interval uses.
- Event-study coefficients are relative to the reference year; describe them that way.
- Read the joint pre-trend test, the linear slope `rho` and the drift warning before the DiD estimate. The drift warning does not fire on a steady linear pre-trend (on the simulated `sim_pretrend` panel it is `False` while the joint test and the slope reject), so it never replaces the two tests.
- Run `verification/simulate_panel.py` and `verification/placebo_original.py` once and check that the pipeline recovers the known effects before trusting it on new data.

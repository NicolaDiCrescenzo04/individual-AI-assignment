# Finalisation and verification record

Date: 28 November 2026.

## Scope

This is the record of the last pass on the project, after a review of the draft. It added a reading guide and a validated synthesis, clarified the plan, labelled the original agent outputs that contain errors, and prepared a clean submission copy.

It covers only that editorial and reproduction work. It doesn't touch or reconstruct the original OpenCode sessions, and the model names for those analyses are the ones documented in the project. The analysis scripts don't call any hosted language-model API.

## Editorial changes and choices

- Clarified the pooled pre/post question versus the event-study reference year and the restricted two-year question. The regression equations, samples, estimates and existing warning rule were retained.
- Corrected the reference-group interpretation of the Post coefficient.
- Qualified the counterfactual assumption and report-type criterion: statistical non-rejection is not proof of no effect, and coefficient attenuation is not a causal mechanism test.
- Preserved the preceding plan in `plan_before_finalisation.md`. This is a copy of the file found at finalisation, not a reconstruction of the exact context of each earlier run. The editorial corrections are not a preregistration. A before/after diff of all edited existing prose is in `editorial_changes.patch`.
- Clarified in the data documentation that the first observed treated row for a firm need not be the policy-adoption date.
- Added the root reading guide, generated `results/validated_analysis.md` and `results/validated_summary.csv`, and added a reproducible main-workflow command.
- Added `ORIGINAL_OUTPUTS.md` beside each autonomous run. Original summaries, choices, logs and analysis scripts were retained unchanged as evidence, along with the existing mistakes record. The comparison of runs now points to the validated interpretation and dates the plan clarification.
- Prepared a submission copy excluding repository internals, the local Python environment and caches. The supplied raw data and metadata were not changed.

## Reproduction checks

The finalisation audit runs the main workflow in a clean copy using the existing locked project environment. Its scripts are the original descriptive and estimation scripts, followed by the original separate headline calculator and the new summary generator. Machine-readable outcomes are recorded in `../results/finalisation_checks.json` and the rerun calculator output is in `../results/headline_recheck.txt`.

Before running the checks, a disagreement would be defined as any changed raw-data byte, altered original autonomous output, changed result labels or sample sizes, a numerical discrepancy exceeding the stated tolerance, failure to reproduce the saved calculator output, or a broken link in the new reading material. The audit compares coefficients, standard errors, interval endpoints and sample sizes with the pre-finalisation files. It allows only small floating-point differences and does not equate differing run dates with changed analysis.

Successful reproduction shows that the existing scripts regenerate the saved numerical results and that the new synthesis is traceable to them. It is not an independent re-estimation of every model and cannot validate country assignment externally, test unobserved mechanisms, establish parallel trends or rule out country-specific shocks. The separate calculator uses a different implementation for the headline fixed-effects estimate but still shares the supplied data and design assumptions.

## Submission presentation

The deadline is 6 December 2026. The brief doesn't prescribe a format, so I chose PDF for reading. The PDF, kept outside this repository, combines the validated analysis, complete error record (without its unused template), comparison of runs and verification evidence. The original Markdown files and original agent outputs remain in the supporting project folder and ZIP. Producing the PDF changes the presentation, not the estimates or the original error record.

Update, 2 December 2026: the submission instructions now ask for a single GitHub repository with everything inside it, so the separate PDF is no longer part of the submission. The repository itself is the reading version: start from the root README.

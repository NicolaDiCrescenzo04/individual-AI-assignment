# Comparing the runs

Reading note added on 28 November 2026: this file compares the original runs. The final interpretation is in `validated_analysis.md`; the unedited autonomous outputs are retained as evidence of the errors discussed in `../mistakes.md`. Wording clarifications made after the runs are documented in `../verification/finalisation_notes.md` and do not change their estimates.

Four ways of getting the same numbers, all on `data/raw/data.csv`:

- **Workflow**: the main analysis done step by step with GLM-5.3-Flash Free (OpenCode web interface v2.2.5). One session per model, plan first, me reading every plan and output before saying go. Files: `scripts/m0_m1_did.py`, `scripts/m2_event_study.py`, `scripts/m3_robustness.py` and their outputs in `results/`.
- **Agent, GLM**: the whole of plan.md in one prompt, fresh session, no questions allowed. `results/agent_run_glm/`.
- **Agent, DeepSeek**: same prompt, other free model (DeepSeek V4.1 Flash Free), fresh session. `results/agent_run_deepseek/`.
- **By hand**: `verification/recompute_headline.py`, written outside OpenCode with a different library for the fixed effects. Output in `verification/recompute_headline_output.txt`.

One caveat on independence: the DeepSeek run read AGENTS.md and plan.md after I had added the rules from M8 and M9 (the drift warning and the "relative to the omitted year" rule). Some of what it got right, it got right because of corrections I made to the GLM runs earlier in the day.

## Headline numbers

| | Workflow | Agent GLM | Agent DeepSeek | By hand |
|---|---|---|---|---|
| M0 beta (SE) | 0.0388 (0.0116) | 0.0388 (0.0116) | 0.0388 (0.0116) | 0.0388 (0.0116) |
| M1 beta (SE) | 0.0395 (0.0115) | 0.0395 (0.0115) | 0.0395 (0.0115) | 0.0395 (0.0114, PanelOLS) |
| M2 pre coefficients 2007/08/09 | -0.0055 / -0.0080 / -0.0138 | same | same | not redone |
| M2 joint pre-test | F(3,95) = 0.57, p = 0.634 | same | same | not redone |
| M3a beta with sustain | 0.0264 | 0.0264 | 0.0264 | not redone |
| 2012 vs 2010, 2x2 | 0.0327 | 0.0327 | 0.0327 | not redone |
| 2012 vs 2010, firm FE | 0.0324 | not estimated | 0.0324 | not redone |
| Post = 2012+ on the full panel | not estimated | 0.0415 | 0.0415 | not redone |

The point estimates are the same everywhere. That's expected here: once the sample and the formula are fixed, OLS is deterministic, and the three runs made the same basic choices (Italy = firm ever with `quota = 1`, calendar `Post`, all 962 rows kept, SEs clustered by firm). The by-hand SE for M1 is a bit smaller because linearmodels uses a different small-sample correction (see M3 in mistakes.md).

## Where the runs actually differ

**What "2012 vs 2010" means.** The workflow ran it on the 2010 and 2012 rows only, both as a 2x2 and with firm FE. Both agent runs also added a full-panel version with Post redefined as 2012 onwards, which treats 2011 as a pre year (0.0415). GLM only estimated the 2x2 on the two-year sample and didn't say so in choices.md. The wording available during the runs was ambiguous, and each run settled it differently without asking. The final editorial clarification distinguishes these exercises; it does not retroactively change what the agents were given.

**The second SE convention.** All three runs report two. The workflow uses statsmodels' default plus the nested-FE convention (firm dummies left out of K, as in Stata's xtreg fe / reghdfe and fixest). Both agent runs use CR1 plus plain CR0 with normal critical values. This only matters for 2012 vs 2010 with firm FE: significant under nested-FE (workflow) and under CR0 (DeepSeek), not significant under statsmodels' default.

**Reading the pre-trends.** Same three coefficients, three readings. The workflow, after I pushed it (M5), flags the same-sign pattern as a warning. The GLM agent run calls it flat and misreads the sign as a level difference (M9). DeepSeek flags the warning and reads the sign correctly, but it had the updated plan.md and AGENTS.md. On the direction of any drift, the workflow and DeepSeek said opposite things, neither tested. See `results/m2_event_study.txt` for the linear pre-trend test that settles it.

**The sustain mechanism.** All three runs get 0.0395 → 0.0264. The GLM agent run reads the omitted-variable-bias identity as "100% of the drop is report-type composition" (M8). DeepSeek says it's an identity and not evidence of the mechanism, again after the rule was in AGENTS.md. The workflow reports the attenuation (33%) and the DiD of sustain on quota (0.113, CI includes zero) without decomposing.

## Choices the agent made without asking

From the workflow (each one was either in a plan I read or turned up in the output):

- Italy inferred as "firm ever with quota = 1", checked row by row against quota = Italy × Post (52/44 firms).
- Firm 58 kept with no special handling: its 2011 row is missing, so it contributes nothing to 2011.
- Integer codes cast from float (`quota`, `companyid`, `year`, `sustain`, `year_f`).
- quota used as the M1 regressor instead of building Italy × Post again (checked to be the same column).
- Seed fixed at 20261116 even though nothing is random.
- Two CIs for every coefficient: statsmodels' normal one and a t(G−1) one; the M2 figure uses t(G−1).
- 2010 drawn as a hollow marker at zero in the event-study figure.
- A joint Wald test for the pre coefficients and one for M2 reducing to M1 (the second after my correction, M4).
- The criterion-3 rule: "disappears" if the CI includes zero, "attenuates" if beta falls by more than half. Proposed by the agent before the result, and I approved it.
- Read-only shell commands during the planning steps, after being told not to run anything.

From the agent runs: see `results/agent_run_glm/choices.md` (14 items) and `results/agent_run_deepseek/choices.md` (25 items). Two choices neither list mentions: GLM estimated 2012 vs 2010 only as a 2x2, and both runs picked CR0 with normal critical values as the second convention.

## What this says about relying on the agent

Both models got the numbers right with nobody watching. Everything that went wrong was in the words around the numbers: what a coefficient means, why two SEs differ, what a test shows. The workflow wasn't better because the agent was smarter there. It was better because I could stop it at each plan and each output, and the fixes I wrote into AGENTS.md and plan.md only helped runs that started after them. The agent run shows what the agent does when nobody reads its plan: the same kind of interpretation mistakes, made faster.

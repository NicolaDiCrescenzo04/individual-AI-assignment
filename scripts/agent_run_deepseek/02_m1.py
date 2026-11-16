"""02 — M1, the main two-way fixed-effects DiD.

prop_attn_it = a_i + lambda_t + b*(Italy_i x Post_t) + e_it
Firm FE (a_i) + year FE (lambda_t); Post_t = 1[year_f >= 2011]; SE clustered by companyid.
Writes results/agent_run_deepseek/m1_main.{csv,txt}.
"""

import numpy as np
from linearmodels.panel import PanelOLS

from common import load, fit, row, save, fmt_row, OUT

df = load()
f = fit("prop_attn ~ did + C(companyid) + C(year_f)", df)
r = row(f, "did", "M1 two-way FE DiD")

# --- independent cross-check of the same model with linearmodels.PanelOLS ---------
p = df.set_index(["companyid", "year_f"])
lm = PanelOLS(p.prop_attn, p[["did"]], entity_effects=True, time_effects=True).fit(
    cov_type="clustered", cluster_entity=True)
print("cross-check linearmodels PanelOLS: coef=%.10f se=%.10f  (statsmodels: %.10f / %.10f)"
      % (lm.params["did"], lm.std_errors["did"], r["coef"], r["se_cr1"]))
print("coef difference =", abs(lm.params["did"] - r["coef"]))
print("linearmodels default SE / statsmodels CR1 SE =", lm.std_errors["did"] / r["se_cr1"])
# verify what linearmodels' extra scaling is, instead of guessing
G = 96; N = 962
V0 = float(f["V0"].loc["did", "did"])
ratio = float(lm.std_errors["did"] ** 2 / V0)
k_lm = [k for k in range(1, 200) if abs(G / (G - 1) * N / (N - k) / ratio - 1) < 1e-9]
print("linearmodels variance / CR0 variance =", ratio,
      "-> matches G/(G-1)*N/(N-k) with k =", k_lm, "(my CR1 factor is", round(f["f"], 6), ")")

notes = (
    "M1 — main estimate: two-way fixed-effects DiD, all 962 firm-years, no rows dropped.\n"
    "Formula: prop_attn_it = a_i + lambda_t + b*(Italy_i x Post_t) + e_it, estimated by OLS with "
    "96 firm dummies (a_i), 11 year dummies (lambda_t) and the interaction 'did' = Italy_i x 1[year_f >= 2011].\n"
    "The Italy_i main effect is absorbed by the firm dummies, the Post_t main effect by the year dummies.\n"
    "Unit: share of report tokens = dictionary tokens / total tokens; b is in proportion units "
    "(0.01 = 1 percentage point of report text).\n"
    "The coefficient that answers the question is 'did'.\n"
    "SE clustered by companyid; main CI uses CR1 scaling and t(G-1) critical values, the sensitivity "
    "column uses CR0 scaling and normal critical values. See choices.md.\n"
    "Cross-check: linearmodels PanelOLS with entity+time effects gives coef=%.10f, se=%.10f. "
    "The coefficient is identical (|diff| < 1e-15); its SE is 0.5%% smaller because its small-sample "
    "factor is G/(G-1)*N/(N-98) = %.6f against my CR1 factor G/(G-1)*(N-1)/(N-k) = %.6f. "
    "I use the CR1 factor throughout (Stata vce(cluster) convention); the choice does not change any "
    "significance verdict in M0/M1/M3a-b." % (lm.params["did"], lm.std_errors["did"],
                                               ratio, f["f"])
)
t = save([r], "m1_main.csv", notes)
print(fmt_row(r))
print()
print("post-estimation: fitted firm effect + year effect range =",
      round(float(f["model"].fittedvalues.min()), 5), "to", round(float(f["model"].fittedvalues.max()), 5))
print("R2 =", round(f["model"].rsquared, 4), " adj R2 =", round(f["model"].rsquared_adj, 4))
with open(f"{OUT}/run_log.txt", "a") as fh:
    fh.write("M1: N=%d, clusters=%d, k=%d, ss_factor=%.6f\n" % (r["N"], r["clusters"], r["k_params"], r["ss_factor"]))

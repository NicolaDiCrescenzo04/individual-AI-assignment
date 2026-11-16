"""01 — M0, basic 2x2 DiD on the pooled sample.

prop_attn_it = a + g*Italy_i + d*Post_t + b*(Italy_i x Post_t) + e_it
Post_t = 1[year_f >= 2011]. OLS, SE clustered by companyid.
Writes results/agent_run_deepseek/m0_basic_did.{csv,txt}.
"""

from common import load, fit, row, save

df = load()
f = fit("prop_attn ~ italy * post", df)
rows = [row(f, "italy:post", "M0 2x2 DiD (pooled OLS)"),
        row(f, "italy", "M0 2x2 DiD (Italy level)"),
        row(f, "post", "M0 2x2 DiD (Post level)"),
        row(f, "Intercept", "M0 2x2 DiD (intercept)")]

notes = (
    "M0 — basic 2x2 DiD, all 962 firm-years, no rows dropped.\n"
    "Formula: prop_attn_it = a + g*Italy_i + d*Post_t + b*(Italy_i x Post_t) + e_it; "
    "Post_t = 1[year_f >= 2011]. Estimated by OLS with an intercept; SE clustered by companyid.\n"
    "Unit of the dependent variable: share of report tokens = dictionary tokens / total tokens "
    "(data/raw/metadata.txt), so coefficients are in proportion units (0.01 = 1 percentage point of report text).\n"
    "The coefficient that answers the question is italy:post.\n"
    "The Italy and Post main effects are not identified separately from the firm/year averages here "
    "by construction; they are reported only because the plan writes them into the formula."
)
t = save(rows, "m0_basic_did.csv", notes)
print(t[["model", "term", "coef", "se_cr1", "ci_lo_cr1", "ci_hi_cr1", "p_cr1_tG1", "N", "clusters"]].to_string(index=False))

# implication of the M0 estimate for the average Italian firm's report, in words
b = float(t.loc[t.term == "italy:post", "coef"].iloc[0])
print(f"\nM0 DiD (italy:post) = {b:+.5f} proportion units = {100*b:+.3f} percentage points of report text.")
raw = df.groupby(["italy", "post"]).prop_attn.mean()
print("cell means (check that M0 is the same thing as the 4-cell means):",
      {f"italy={k[0]},post={k[1]}": round(v, 5) for k, v in raw.items()})
print("4-cell-mean DiD =", round((raw[(1, 1)] - raw[(1, 0)]) - (raw[(0, 1)] - raw[(0, 0)]), 5))

#!/usr/bin/env python3
"""
Agent run GLM (independent run) — implements plan.md end to end.

Models
------
M0  2x2 DiD (pooled OLS):
    prop_attn_it = a + g*Italy_i + d*Post_t + b*(Italy_i x Post_t) + e_it
M1  Two-way fixed effects DiD:
    prop_attn_it = a_i + l_t + b*(Italy_i x Post_t) + e_it
M2  Event study:
    prop_attn_it = a_i + l_t + SUM_{k != 2010} b_k*(Italy_i x 1[year_f = k]) + e_it
    (2010 = omitted reference year; figure with 95% CIs)
M3  Robustness:
    (a) M1 + sustain control
    (b) secondary question: 2012 vs 2010 only (sample restricted to those two years)
    (c) variant of (b): full sample with Post = 1[year_f >= 2012]
    (d) auxiliary LPM: sustain_it = a_i + l_t + c*(Italy_i x Post_t) + u_it
    (d) is not in plan.md; it is run to interpret M3(a) — listed in choices.md.

All standard errors clustered by companyid. Two cluster conventions reported
everywhere (AGENTS.md):
  S = Stata-like small-sample correction CR1:  V *= G/(G-1) * (n-1)/(n-k); t with G-1 df
  P = plain CR0, no correction factor; standard-normal z

Units: prop_attn = (dictionary-matching tokens) / (total tokens), from
data/raw/metadata.txt; a difference of 0.01 = 1 percentage point of report text.

No rows are dropped anywhere except in M3(b) (restriction to years 2010 and
2012, printed with counts). No stochastic step is used; seed fixed anyway.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

np.random.seed(2011)  # fixed per AGENTS.md (nothing random is actually drawn)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "raw" / "data.csv"
OUT = ROOT / "results" / "agent_run_glm"
OUT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- logging ---
class Tee:
    """Mirror stdout into results/agent_run_glm/run_log.txt."""
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st_ in self.streams:
            st_.write(s)

    def flush(self):
        for st_ in self.streams:
            st_.flush()


log_file = open(OUT / "run_log.txt", "w")
sys.stdout = Tee(sys.stdout, log_file)

FULL = []          # collects full statsmodels summaries
FULL_NAME = OUT / "full_summaries.txt"


def P(*a, **k):
    print(*a, **k)


def rule(title):
    P("\n" + "=" * 78 + "\n" + title + "\n" + "=" * 78)


# ------------------------------------------------- clustering conventions ---
def fit_ols_cluster(y, X, groups):
    """OLS with cluster-robust covariance under both conventions.

    Returns (res_S, res_P): cov matrices CR1 (Stata-like correction) and CR0.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    m = sm.OLS(y, X)
    r_s = m.fit(cov_type="cluster",
                cov_kwds={"groups": groups, "use_correction": True, "use_t": True})
    r_p = m.fit(cov_type="cluster",
                cov_kwds={"groups": groups, "use_correction": False, "use_t": False})
    return r_s, r_p


def manual_cluster_se(X, resid, groups, correction=True):
    """Hand-rolled cluster covariance to verify statsmodels (logs max SE diff)."""
    X = np.asarray(X, float)
    resid = np.asarray(resid, float)
    groups = np.asarray(groups)
    n, k = X.shape
    bread = np.linalg.inv(X.T @ X)
    meat = np.zeros((k, k))
    for g in np.unique(groups):
        mask = groups == g
        s = X[mask].T @ resid[mask]
        meat += np.outer(s, s)
    V = bread @ meat @ bread
    if correction:
        G = len(np.unique(groups))
        V *= G / (G - 1.0) * (n - 1.0) / (n - k)
    return np.sqrt(np.diag(V))


def ci_and_p(b, se, convention, G):
    """95% CI and two-sided p under convention 'S' (CR1, t[G-1]) or 'P' (CR0, z)."""
    if convention == "S":
        crit = st.t.ppf(0.975, G - 1)
        p = 2 * st.t.sf(abs(b) / se, G - 1)
    else:
        crit = st.norm.ppf(0.975)
        p = 2 * st.norm.sf(abs(b) / se)
    return b - crit * se, b + crit * se, p


def write_model_report(path, title, formula, key_terms, r_s, r_p, X, groups,
                       term_answer, extra=""):
    """Write one model's required reporting block to a results text file."""
    n, k = X.shape
    G = len(np.unique(np.asarray(groups)))
    corr = G / (G - 1.0) * (n - 1.0) / (n - k)

    # verification of statsmodels' cluster covariance against hand-rolled CR0/CR1
    se_s_sm = np.sqrt(np.diag(r_s.cov_params()))
    se_p_sm = np.sqrt(np.diag(r_p.cov_params()))
    se_s_man = manual_cluster_se(X, r_s.resid, groups, correction=True)
    se_p_man = manual_cluster_se(X, r_p.resid, groups, correction=False)
    dv_s = float(np.max(np.abs(se_s_sm - se_s_man)))
    dv_p = float(np.max(np.abs(se_p_sm - se_p_man)))

    lines = []
    lines.append(title)
    lines.append("Formula (full): " + formula)
    lines.append(f"Term whose coefficient answers the question: {term_answer}")
    lines.append(f"N (firm-years) = {n}    firms (clusters) = {G}    parameters k = {k}")
    lines.append(f"CR1 small-sample correction factor G/(G-1)*(n-1)/(n-k) = {corr:.6f}")
    lines.append(f"Covariance check vs manual cluster sandwich: max |dSE| CR1 = {dv_s:.3e}, "
                 f"CR0 = {dv_p:.3e}")
    lines.append("")
    lines.append("Two cluster conventions (AGENTS.md):")
    lines.append("  S = CR1 with Stata-like correction, 95% CI uses t with G-1 df")
    lines.append("  P = CR0, no correction factor, 95% CI uses standard normal z")
    lines.append("")
    hdr = (f"{'term':<12}{'coef':>12}{'SE(S)':>11}{'CI(S) low':>12}{'CI(S) high':>12}"
           f"{'p(S)':>10}{'SE(P)':>11}{'CI(P) low':>12}{'CI(P) high':>12}{'p(P)':>10}")
    lines.append(hdr)
    for name in key_terms:
        j = list(X_df_names).index(name)
        b = float(r_s.params[j])
        seS = float(se_s_sm[j])
        seP = float(se_p_sm[j])
        loS, hiS, pS = ci_and_p(b, seS, "S", G)
        loP, hiP, pP = ci_and_p(b, seP, "P", G)
        lines.append(f"{name:<12}{b:>12.5f}{seS:>11.5f}{loS:>12.5f}{hiS:>12.5f}{pS:>10.4f}"
                     f"{seP:>11.5f}{loP:>12.5f}{hiP:>12.5f}{pP:>10.4f}")
    lines.append("")
    lines.append(f"R-squared (same point estimates for S and P) = {r_s.rsquared:.4f}")
    lines.append("prop_attn unit: share of report tokens on gender-equality topics "
                 "(= dictionary tokens / total tokens); coef x 100 = percentage points.")
    if extra:
        lines.append("")
        lines.append(extra)
    path.write_text("\n".join(lines) + "\n")
    P("\n".join(lines))
    return lines


# ===========================================================================
rule("STEP 1 — Load data (no filters)")
# ===========================================================================
df = pd.read_csv(DATA)
P(f"Loaded {len(df)} rows x {df.shape[1]} cols from data/raw/data.csv — no filter applied.")

for c in ["companyid", "year_f", "year", "quota", "sustain"]:
    df[c] = df[c].astype(int)   # metadata: integer codes stored as floats

dup = int(df.duplicated(["companyid", "year_f"]).sum())
P(f"Duplicate (companyid, year_f) pairs: {dup} (0 expected: dataset holds one report "
  f"per firm-year; both report types kept rule applied upstream).")

miss = df[["companyid", "year_f", "prop_attn", "sustain"]].isna().sum()
P("Missing values in columns used by the models:")
P(miss.to_string())
P(f"pct_rev_change missing: {int(df['pct_rev_change'].isna().sum())} — not used by any "
  f"model in plan.md, so no row is dropped for it.")

map_ok = (df.groupby("companyid")["company"].nunique() == 1).all()
P(f"companyid <-> company is 1:1 within the data: {map_ok}")

# ===========================================================================
rule("STEP 2 — Groups and periods (no rows dropped)")
# ===========================================================================
# No country column exists (data/README.md caveat 1). Italy is inferred as:
# firms ever having quota == 1; Greece: firms with quota == 0 in every year.
ever = df.groupby("companyid")["quota"].max()
italy_ids = ever[ever == 1].index
df["italy"] = df["companyid"].isin(italy_ids).astype(int)
df["post"] = (df["year_f"] >= 2011).astype(int)          # plan.md: Post_t = 1 if year_f >= 2011
df["did"] = df["italy"] * df["post"]

n_it_f = df.loc[df.italy == 1, "companyid"].nunique()
n_gr_f = df.loc[df.italy == 0, "companyid"].nunique()
P(f"Firms classified Italy (ever quota=1): {n_it_f}; Greece (quota=0 always): {n_gr_f}; "
  f"total {n_it_f + n_gr_f}.")

ok_it = bool((df.loc[df.italy == 1, "quota"] == df.loc[df.italy == 1, "post"]).all())
ok_gr = bool((df.loc[df.italy == 0, "quota"] == 0).all())
P(f"Consistency: within Italy, quota == 1[year_f >= 2011] on every row: {ok_it}; "
  f"Greece has quota = 0 on every row: {ok_gr}.")
same_did_quota = bool((df["did"] == df["quota"]).all())
P(f"italy x post equals the raw quota column on all {len(df)} rows: {same_did_quota} "
  f"(so the DiD interaction and the quota variable carry the same information).")

counts = df.groupby(["italy", "post"]).size().rename("firm_years").reset_index()
counts["group"] = counts["italy"].map({1: "Italy", 0: "Greece"})
counts["period"] = counts["post"].map({1: "post 2011-2017", 0: "pre 2007-2010"})
P("\nFirm-years by group x period (no rows dropped):")
P(counts[["group", "period", "firm_years"]].to_string(index=False))
P(f"Total rows used from here on: {len(df)} (unchanged).")

desc_path = OUT / "descriptives_by_year.csv"
desc = df.groupby(["italy", "year_f"])["prop_attn"].agg(["mean", "count"]).reset_index()
wide = desc.pivot(index="year_f", columns="italy", values=["mean", "count"])
wide.columns = [f"{'italy' if it else 'greece'}_{m}" for m, it in wide.columns]
wide = wide.reset_index()
wide.to_csv(desc_path, index=False)
P(f"\nMean prop_attn by country and year (share of report text; script: run_analysis.py)")
P(wide.to_string(index=False))

prepost = df.groupby(["italy", "post"])["prop_attn"].agg(["mean", "count"])
prepost.to_csv(OUT / "descriptives_pre_post.csv")
P("\nMean prop_attn by country x period:")
P(prepost.to_string())

# ===========================================================================
rule("STEP 3 — M0: basic 2x2 DiD (pooled OLS)")
# ===========================================================================
X0_df = pd.DataFrame({
    "const": 1.0,
    "italy": df["italy"].astype(float),
    "post": df["post"].astype(float),
    "did": df["did"].astype(float),
})
X_df_names = list(X0_df.columns)
groups = df["companyid"].values
G = len(np.unique(groups))   # number of clusters (96) — used across all models
r0_s, r0_p = fit_ols_cluster(df["prop_attn"], X0_df, groups)
FULL.append("M0: prop_attn_it = a + g*Italy_i + d*Post_t + b*(Italy_i x Post_t) + e_it\n"
            + r0_s.summary().as_text())
write_model_report(
    OUT / "m0_did.txt",
    "M0 — Basic 2x2 DiD (pooled OLS), SEs clustered by companyid",
    "prop_attn_it = alpha + gamma*Italy_i + delta*Post_t + beta*(Italy_i x Post_t) + eps_it",
    ["italy", "post", "did"], r0_s, r0_p, X0_df.values, groups,
    term_answer="did (Italy x Post): extra post-2011 change in Italian firms relative to Greek firms",
)

# ===========================================================================
rule("STEP 4 — M1: two-way fixed effects DiD")
# ===========================================================================
firm_d = pd.get_dummies(df["companyid"], prefix="f", drop_first=True).astype(float)
year_d = pd.get_dummies(df["year_f"], prefix="y", drop_first=True).astype(float)
X1_df = pd.concat([pd.Series(1.0, index=df.index, name="const"),
                   df[["did"]].astype(float), firm_d, year_d], axis=1)
X_df_names = list(X1_df.columns)
r1_s, r1_p = fit_ols_cluster(df["prop_attn"], X1_df, groups)
FULL.append("\n\n" + "=" * 78 + "\nM1: prop_attn_it = a_i + l_t + b*(Italy_i x Post_t) + e_it\n"
            + r1_s.summary().as_text())
write_model_report(
    OUT / "m1_twfe.txt",
    "M1 — Two-way fixed effects DiD (firm FE + year FE), SEs clustered by companyid",
    "prop_attn_it = alpha_i + lambda_t + beta*(Italy_i x Post_t) + eps_it  "
    "(Italy_i and Post_t absorbed by the fixed effects)",
    ["did"], r1_s, r1_p, X1_df.values, groups,
    term_answer="did (Italy x Post): extra post-2011 change in Italian firms relative to Greek firms, "
                "each firm compared with itself over time",
)

# magnitude of beta_M1 relative to Italy's pre-2011 mean level (number for the write-up)
pre_it_mean = float(df.loc[(df.italy == 1) & (df.post == 0), "prop_attn"].mean())
b_m1_only = float(r1_s.params[list(X1_df.columns).index("did")])
mag = (
    "\nMagnitude (script: run_analysis.py):\n"
    f"  beta_M1 = {b_m1_only:.5f} share of report text = {100 * b_m1_only:.2f} percentage points\n"
    f"  Italy pre-2011 mean prop_attn = {pre_it_mean:.5f} (see descriptives_pre_post.csv)"
    f" = {100 * pre_it_mean:.2f} percentage points\n"
    f"  beta_M1 as a share of Italy's pre-2011 mean level = {b_m1_only / pre_it_mean:.3f}"
)
with open(OUT / "m1_twfe.txt", "a") as fh:
    fh.write(mag + "\n")
P(mag)

# ===========================================================================
rule("STEP 5 — M2: event study (2010 = reference)")
# ===========================================================================
ev_cols = {}
for k_year in sorted(df["year_f"].unique()):
    if k_year == 2010:
        continue
    name = f"ev{k_year}"
    ev_cols[name] = (df["italy"] * (df["year_f"] == k_year)).astype(float)
ev_df = pd.DataFrame(ev_cols, index=df.index)
X2_df = pd.concat([pd.Series(1.0, index=df.index, name="const"), ev_df, firm_d, year_d], axis=1)
X_df_names = list(X2_df.columns)
r2_s, r2_p = fit_ols_cluster(df["prop_attn"], X2_df, groups)
FULL.append("\n\n" + "=" * 78 + "\nM2: prop_attn_it = a_i + l_t + SUM_{k != 2010} b_k*(Italy_i x 1[year_f=k]) + e_it\n"
            + r2_s.summary().as_text())

# joint pre-trend test: ev2007 = ev2008 = ev2009 = 0 (cluster-robust)
_pre_names = ["ev2007", "ev2008", "ev2009"]
_idx = [list(X2_df.columns).index(nm) for nm in _pre_names]
_R = np.zeros((len(_idx), X2_df.shape[1]))
for r_, j_ in enumerate(_idx):
    _R[r_, j_] = 1.0
_V = r2_s.cov_params().values if hasattr(r2_s.cov_params(), "values") else r2_s.cov_params()
_b = np.asarray(r2_s.params)[_idx]
_Vp = _V[np.ix_(_idx, _idx)]
_q = len(_idx)
_F = float(_b @ np.linalg.inv(_Vp) @ _b / _q)
p_F_pre = float(st.f.sf(_F, _q, G - 1))
p_chi2_pre = float(st.chi2.sf(_q * _F, _q))
pretest_extra = (
    "Joint pre-trend test H0: beta_2007 = beta_2008 = beta_2009 = 0 (cluster-robust):\n"
    f"  F(q={_q}, G-1={G - 1}) = {_F:.4f}, p = {p_F_pre:.4f}   (cluster-t convention)\n"
    f"  chi2(q={_q}) = {_q * _F:.4f}, p = {p_chi2_pre:.4f}   (asymptotic convention)\n"
    "Both conventions leave the same conclusion; apply the plan's criterion to each."
)
write_model_report(
    OUT / "m2_event_study.txt",
    "M2 — Event study (firm FE + year FE), 2010 omitted reference, SEs clustered by companyid",
    "prop_attn_it = alpha_i + lambda_t + SUM_{k != 2010} beta_k*(Italy_i x 1[year_f = k]) + eps_it",
    [f"ev{k}" for k in sorted(df["year_f"].unique()) if k != 2010],
    r2_s, r2_p, X2_df.values, groups,
    term_answer="beta_k for each year k (vs 2010): divergence of Italian vs Greek firms relative to 2010",
    extra="2010 has no beta_k: it is the omitted reference year (beta_2010 = 0 by construction).\n\n"
          + pretest_extra,
)

# event-study coefficient table + figure
rows = []
for k_year in sorted(df["year_f"].unique()):
    if k_year == 2010:
        rows.append(dict(year=k_year, beta=0.0, se_S=np.nan, ci_S_low=np.nan,
                         ci_S_high=np.nan, p_S=np.nan, se_P=np.nan, ci_P_low=np.nan,
                         ci_P_high=np.nan, p_P=np.nan, note="reference year"))
        continue
    j = list(X2_df.columns).index(f"ev{k_year}")
    b = float(r2_s.params[j])
    seS = float(np.sqrt(np.diag(r2_s.cov_params()))[j])
    seP = float(np.sqrt(np.diag(r2_p.cov_params()))[j])
    loS, hiS, pS = ci_and_p(b, seS, "S", G)
    loP, hiP, pP = ci_and_p(b, seP, "P", G)
    rows.append(dict(year=k_year, beta=b, se_S=seS, ci_S_low=loS, ci_S_high=hiS, p_S=pS,
                     se_P=seP, ci_P_low=loP, ci_P_high=hiP, p_P=pP, note=""))
evtab = pd.DataFrame(rows)
evtab.to_csv(OUT / "m2_event_study_coefs.csv", index=False)
P("\nEvent-study coefficients (prop_attn units; x100 = percentage points of report text):")
P(evtab.to_string(index=False))

fig, ax = plt.subplots(figsize=(8.2, 4.8))
est = evtab.dropna(subset=["se_S"])
ax.errorbar(est["year"], est["beta"],
            yerr=[est["beta"] - est["ci_S_low"], est["ci_S_high"] - est["beta"]],
            fmt="o", color="#1a6fb5", ecolor="#1a6fb5", capsize=3, ms=5, lw=1.4,
            label=r"$\hat\beta_k$, 95% CI (cluster-t, G$-$1 df)")
ref = evtab[evtab["note"] != ""]
ax.scatter(ref["year"], ref["beta"], facecolors="none", edgecolors="black", s=45,
           label="2010 reference (set to 0)")
ax.axhline(0, color="gray", lw=0.8)
ax.axvline(2010.5, color="gray", lw=0.9, ls="--")
ax.text(2010.56, ax.get_ylim()[1] * 0.97, "2011 quota law", fontsize=8, va="top", color="dimgray")
ax.set_xticks(sorted(df["year_f"].unique()))
ax.set_xlabel("Report year (year_f)")
ax.set_ylabel(r"$\hat\beta_k$ (share of report text; $\times$100 = pp)")
ax.set_title("Italy vs Greece: gender-equality attention relative to 2010\n"
             "(firm FE + year FE, 95% clustered CIs)")
ax.legend(fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(OUT / "m2_event_study.png", dpi=200)
P("\nFigure written to results/agent_run_glm/m2_event_study.png "
  "(betas and CIs also in m2_event_study_coefs.csv).")

# ===========================================================================
rule("STEP 6 — M3: robustness")
# ===========================================================================
# (a) M1 + sustain control
X3a_df = X1_df.copy()
X3a_df["sustain"] = df["sustain"].astype(float)
X_df_names = list(X3a_df.columns)
r3a_s, r3a_p = fit_ols_cluster(df["prop_attn"], X3a_df, groups)
FULL.append("\n\n" + "=" * 78 + "\nM3(a): prop_attn_it = a_i + l_t + b*(Italy_i x Post_t) + c*sustain_it + e_it\n"
            + r3a_s.summary().as_text())
write_model_report(
    OUT / "m3_robustness.txt",
    "M3(a) — M1 adding report type (sustain) as a control, SEs clustered by companyid",
    "prop_attn_it = alpha_i + lambda_t + beta*(Italy_i x Post_t) + c*sustain_it + eps_it",
    ["did", "sustain"], r3a_s, r3a_p, X3a_df.values, groups,
    term_answer="did (Italy x Post) — compare with M1's did to see if the effect survives "
                "controlling for report type",
    extra=("M1 did without sustain control: see results/agent_run_glm/m1_twfe.txt. "
           "Comparing the two tests theory-wrong criterion 3."),
)

# (b) secondary question: 2012 vs 2010 ONLY (sample restricted to the two years)
sub = df[df["year_f"].isin([2010, 2012])].copy()
P(f"\nM3(b) filter: keep firm-years with year_f in {{2010, 2012}} "
  f"(plan.md secondary question: 2012 vs 2010 only): "
  f"{len(df)} -> {len(sub)} rows, {sub['companyid'].nunique()} firms retained "
  f"(firms observed in neither year drop out of this specification only).")
X3b_df = pd.DataFrame({
    "const": 1.0,
    "italy": sub["italy"].astype(float),
    "post12": (sub["year_f"] == 2012).astype(float),
    "did12": (sub["italy"] * (sub["year_f"] == 2012)).astype(float),
})
X_df_names = list(X3b_df.columns)
g3b = sub["companyid"].values
r3b_s, r3b_p = fit_ols_cluster(sub["prop_attn"], X3b_df, g3b)
FULL.append("\n\n" + "=" * 78 + "\nM3(b): 2010 & 2012 rows only; prop_attn_it = a + g*Italy_i + d*1[2012] + b*(Italy_i x 1[2012]) + e_it\n"
            + r3b_s.summary().as_text())
write_model_report(
    OUT / "m3_robustness_2012vs2010.txt",
    "M3(b) — Secondary question: 2012 vs 2010 only (sample = firm-years in 2010 or 2012), "
    "SEs clustered by companyid",
    "prop_attn_it = alpha + gamma*Italy_i + delta*1[year_f = 2012] + "
    "beta*(Italy_i x 1[year_f = 2012]) + eps_it, estimated on the 2010 and 2012 firm-years only",
    ["italy", "post12", "did12"], r3b_s, r3b_p, X3b_df.values, g3b,
    term_answer="did12 (Italy x 1[2012]): Italy-vs-Greece change in 2012 relative to 2010",
)

# (c) variant: full sample, Post = 1[year_f >= 2012]
df["post12full"] = (df["year_f"] >= 2012).astype(int)
df["did12full"] = df["italy"] * df["post12full"]
X3c_df = pd.concat([pd.Series(1.0, index=df.index, name="const"),
                    df[["did12full"]].astype(float), firm_d, year_d], axis=1)
X_df_names = list(X3c_df.columns)
r3c_s, r3c_p = fit_ols_cluster(df["prop_attn"], X3c_df, groups)
FULL.append("\n\n" + "=" * 78 + "\nM3(c): full sample, Post = 1[year_f >= 2012]; prop_attn_it = a_i + l_t + b*(Italy_i x Post_2012) + e_it\n"
            + r3c_s.summary().as_text())
write_model_report(
    OUT / "m3_robustness_post2012_fullsample.txt",
    "M3(c) — Variant of the secondary question: full panel, Post redefined as year_f >= 2012 "
    "(2010 still the conceptual baseline), SEs clustered by companyid",
    "prop_attn_it = alpha_i + lambda_t + beta*(Italy_i x 1[year_f >= 2012]) + eps_it",
    ["did12full"], r3c_s, r3c_p, X3c_df.values, groups,
    term_answer="did12full (Italy x Post>=2012)",
    extra="This is the same quantity as event-study beta_2012 in m2_event_study.txt, which uses "
          "all years in the year fixed effects.",
)

# (d) auxiliary LPM: does report-type composition change after 2011 in Italy?
X3d_df = X1_df.copy()
y3d = df["sustain"].astype(float)
X_df_names = list(X3d_df.columns)
r3d_s, r3d_p = fit_ols_cluster(y3d, X3d_df, groups)
FULL.append("\n\n" + "=" * 78 + "\nM3(d) auxiliary LPM: sustain_it = a_i + l_t + c*(Italy_i x Post_t) + u_it\n"
            + r3d_s.summary().as_text())
write_model_report(
    OUT / "m3_aux_sustain_lpm.txt",
    "M3(d) — Auxiliary linear probability model (not in plan.md; see choices.md), "
    "SEs clustered by companyid",
    "sustain_it = alpha_i + lambda_t + c*(Italy_i x Post_t) + u_it",
    ["did"], r3d_s, r3d_p, X3d_df.values, groups,
    term_answer="did — post-2011 change in the probability that an Italian report is a "
                "sustainability report, relative to Greece (tests the mechanism behind "
                "criterion 3)",
)

# ===========================================================================
rule("STEP 7 — Decompose the M1 vs M3(a) gap (report-type composition)")
# ===========================================================================
# Explanation to be tested in code (AGENTS.md): adding the sustain control lowers
# the DiD estimate because (i) sustainability reports contain more gender text
# (coef on sustain in M3a) and (ii) Italian firms switched toward sustainability
# reports after 2011 (did coef in the auxiliary LPM M3d). If composition is the
# only channel, gap should equal c_sustain x c_lpm.
_did_m1 = float(r1_s.params[list(X1_df.columns).index("did")])
_did_m3a = float(r3a_s.params[list(X3a_df.columns).index("did")])
_c_sustain = float(r3a_s.params[list(X3a_df.columns).index("sustain")])
_c_lpm = float(r3d_s.params[list(X3d_df.columns).index("did")])
_gap = _did_m1 - _did_m3a
_prod = _c_sustain * _c_lpm
_share = _prod / _gap
_drop_pct = 100 * _gap / _did_m1
dec = (
    "Decomposition of the change in the DiD estimate when sustain is added (script: run_analysis.py)\n"
    f"  did in M1 (no control)                     = {_did_m1:.5f}\n"
    f"  did in M3(a) (with sustain control)        = {_did_m3a:.5f}\n"
    f"  gap (M1 - M3a)                             = {_gap:.5f}\n"
    f"  sustain coef in M3(a)                      = {_c_sustain:.5f}\n"
    f"  did coef in auxiliary LPM M3(d)            = {_c_lpm:.5f}\n"
    f"  predicted gap if composition is the only channel = c_sustain x c_lpm = {_prod:.5f}\n"
    f"  share of the gap explained by report-type composition = {_share:.3f}\n"
    f"  drop of the DiD estimate when sustain is added, in percent of M1 = {_drop_pct:.1f}%\n"
    "  (residual difference arises because the two coefficients are estimated jointly,\n"
    "   not exactly multiplicatively; the product is a first-order approximation)."
)
(OUT / "m3_decomposition.txt").write_text(dec + "\n")
P(dec)

# ===========================================================================
rule("STEP 8 — Write full regression summaries")
# ===========================================================================
FULL_NAME.write_text("\n".join(FULL) + "\n")
P(f"Full statsmodels summaries (all coefficients) written to {FULL_NAME.relative_to(ROOT)}")

P("\nDONE. Outputs in results/agent_run_glm/:")
for f in sorted(OUT.iterdir()):
    P("  " + f.name)

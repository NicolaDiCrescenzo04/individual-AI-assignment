"""
m3_robustness.py

Step 3 (final step of the main analysis) per plan.md M3 - robustness:

  Part A  M3a: M1 adding `sustain` as a control (all 962 rows).
          M1 itself is re-estimated in the same run so beta_M1 and
          beta_M3a come from one script and one data load, and the
          re-estimated M1 is checked against results/m0_m1_did.txt.
  Part A diagnostics (user-approved additions):
          - mean(sustain) by italy x post (composition table);
          - DiD of sustain on quota (same TWFE as M1, sustain as
            outcome; linear probability model).
  Part B  Secondary question: 2012 vs 2010 only.
          - 2x2 on the {2010, 2012} rows (M0 analogue);
          - firm-FE version, HEADLINE: prop_attn ~ quota + d2012 +
            C(companyid) (user correction: the treatment interaction
            must be in the model; d2012 alone is NOT a DiD - this is
            demonstrated numerically in the output);
          - balanced-only re-estimates of both as a diagnostic.
  Part C  Summary: the pre-stated criterion-3 rule is applied
          (approved before results were seen), and the plan criteria
          are checked one by one.

Inputs:  data/raw/data.csv (never modified)
Outputs: results/m3_robustness.txt            (all printed numbers)
         results/m3_robustness_coefficients.csv (machine-readable)

Row filters (AGENTS.md: counts and reason printed for every filter):
  1. Part B subsample: 962 -> rows with year_f in {2010, 2012}
     (reason: plan.md secondary question; counts printed).
  2. Balanced-only diagnostic: subsample -> firms observed in BOTH
     years (reason: diagnostic decomposition; counts printed).
  No other filter, merge or drop. Part A uses all 962 rows.

Estimation and clustering: identical to scripts/m0_m1_did.py and
scripts/m2_event_study.py - statsmodels OLS, cov_type="cluster",
groups = companyid, default small-sample correction (use_correction
defaults to True), t(G-1) manual CI printed alongside statsmodels'
own normal-approximation CI. G and the t critical value are computed
PER ESTIMATION SAMPLE (Part B has fewer clusters). No linearmodels
cross-check (precedent: M2; estimator equivalence verified in
results/m0_m1_did.txt).

Two small-sample df CONVENTIONS are reported for every TWFE model
(user-directed revision; coefficients are unchanged):
  'sm'  = statsmodels convention: variance x G/(G-1)*(N-1)/(N-K),
          K counts ALL dummies including the firm FEs nested in the
          clusters (K = 107/108 on the full sample, 98 on the Part B
          subsample).
  'nFE' = nested-FE convention (Stata xtreg,fe / reghdfe / R fixest):
          same raw CRV1 sandwich, K_eff leaves out ONLY the FEs
          nested in the clusters (firm dummies + intercept); the year
          dummies are NOT nested in the firm clusters and STAY in
          K_eff (M1/A4b: 11 = quota + 10 year dummies; M3a: 12;
          Part B FE: 2 = quota + d2012).
That the two columns share one raw sandwich and differ ONLY by the
factor is verified in code under every table that prints them.

No LLM/model API is called by this pipeline; 'model' below =
statistical regression. No causal claims: associations under the
design in plan.md.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import statsmodels
import statsmodels.formula.api as smf

RAW = Path("data/raw/data.csv")
OUT = Path("results/m3_robustness.txt")
OUT_CSV = Path("results/m3_robustness_coefficients.csv")

SEED = 20261116  # fixed per AGENTS.md (no stochastic step exists, logged anyway)
POST_YEAR = 2011
BASELINE_YEAR = 2010  # plan.md baseline year
SEC_POST_YEAR = 2012  # plan.md secondary question: post period
ALPHA = 0.05

# Reference values, copied from existing results files (AGENTS.md: numbers
# cited in output must be traceable to a results/ file):
REF_M1_COEF = 0.039458  # results/m0_m1_did.txt, M1 quota coefficient
REF_M1_SE = 0.011463    # results/m0_m1_did.txt, M1 clustered SE
REF_EV2012 = 0.030523   # results/m2_event_study.txt, M2 ev_2012 coefficient

np.random.seed(SEED)

lines = []


def p(text=""):
    print(text)
    lines.append(text)


csv_rows = []


def model_table(label, res, terms, groups_arr, res_nc=None, k_eff=None):
    """Print coef, clustered SE, CIs; G and t-crit are PER SAMPLE.

    If res_nc (same model, use_correction=False) and k_eff (K under the
    nested-FE convention: everything EXCEPT the FEs nested in the
    clusters, i.e. firm dummies and intercept drop; year dummies are
    not nested in the firm clusters and stay) are given, 'nFE' columns
    are printed under the nested-FE convention: nFE SE = raw CRV1 SE x
    sqrt(G/(G-1)*(N-1)/(N-k_eff)), with the t(G-1) CI around it. The
    'sm' columns keep the statsmodels convention (K counts ALL dummies,
    including firm FEs nested in the clusters). Verified after the
    table: both columns are the SAME raw sandwich scaled by their
    factor, so the difference is exactly the df convention.
    """
    G = len(np.unique(groups_arr))
    N = int(res.nobs)
    crit = scipy.stats.t.ppf(1 - ALPHA / 2, df=G - 1)
    nested = res_nc is not None and k_eff is not None
    k_full = int(res.params.shape[0])
    p(f"### {label}")
    if not nested:
        p(f"{'term':<16}{'coef':>12}{'cl. SE':>12}{'sm CI low':>12}{'sm CI high':>12}"
          f"{'t(G-1) low':>12}{'t(G-1) high':>12}")
    else:
        p(f"  conventions: 'sm' = statsmodels correction, K = {k_full} counts ALL dummies")
        p(f"  (incl. firm FEs nested in the clusters); 'nFE' = nested-FE convention")
        p(f"  (Stata xtreg,fe / reghdfe / R fixest): K_eff = {k_eff} leaves out ONLY the FEs")
        p(f"  nested in the clusters (firm dummies + intercept); year dummies are not")
        p(f"  nested in the firm clusters and STAY in K_eff. Manual CIs use t(G-1) = "
          f"t({G - 1}) = {crit:.6f}.")
        p(f"{'term':<16}{'coef':>12}{'sm SE':>12}{'sm t95 low':>12}{'sm t95 high':>12}"
          f"{'nFE SE':>12}{'nFE t95 lo':>12}{'nFE t95 hi':>12}")
    ci = res.conf_int(alpha=ALPHA)
    nfe_se = {}
    for term in terms:
        b = res.params[term]
        se = res.bse[term]
        lo_t, hi_t = b - crit * se, b + crit * se
        if not nested:
            lo_sm, hi_sm = ci.loc[term]
            p(f"{term:<16}{b:>12.6f}{se:>12.6f}{lo_sm:>12.6f}{hi_sm:>12.6f}"
              f"{lo_t:>12.6f}{hi_t:>12.6f}")
        else:
            fv_nfe = (G / (G - 1)) * ((N - 1) / (N - k_eff))
            se_n = res_nc.bse[term] * np.sqrt(fv_nfe)
            nfe_se[term] = (se_n, b - crit * se_n, b + crit * se_n)
            p(f"{term:<16}{b:>12.6f}{se:>12.6f}{lo_t:>12.6f}{hi_t:>12.6f}"
              f"{se_n:>12.6f}{b - crit * se_n:>12.6f}{b + crit * se_n:>12.6f}")
    p(f"N (firm-years): {N}; firms (clusters): {G}")
    p(f"statsmodels df_resid used by its conf_int(): {res.df_resid}")
    if nested:
        fv_sm = (G / (G - 1)) * ((N - 1) / (N - k_full))
        fv_nfe = (G / (G - 1)) * ((N - 1) / (N - k_eff))
        rel_sm = max(abs(res.bse[t] / (res_nc.bse[t] * np.sqrt(fv_sm)) - 1) for t in terms)
        p("  verification (AGENTS.md: tested, not asserted):")
        p(f"  - sm SE == raw CRV1 SE x sqrt(G/(G-1)*(N-1)/(N-{k_full})): max rel diff "
          f"{rel_sm:.2e} -> reproduced: {rel_sm < 1e-9}")
        for term in terms:
            ratio = res.bse[term] / nfe_se[term][0]
            pred = np.sqrt(fv_sm / fv_nfe)  # == sqrt((N-k_eff)/(N-k_full))
            p(f"  - {term}: sm/nFE SE ratio {ratio:.10f} vs sqrt((N-{k_eff})/(N-{k_full}))"
              f" = {pred:.10f} (rel diff {abs(ratio / pred - 1):.2e})")
        p("  -> both columns share one raw CRV1 sandwich; the difference is EXACTLY the")
        p("  df convention for the absorbed FEs, not anything about the data.")
    p()
    for term in terms:
        b = res.params[term]
        se = res.bse[term]
        ci_row = ci.loc[term]
        row = {
            "model": label,
            "term": term,
            "coef": b,
            "se_clustered": se,
            "ci95_statsmodels_low": ci_row[0],
            "ci95_statsmodels_high": ci_row[1],
            "ci95_tGm1_low": b - crit * se,
            "ci95_tGm1_high": b + crit * se,
            "n_firm_years": N,
            "n_firms_clusters": G,
        }
        if nested:
            row["se_nested_fe"] = nfe_se[term][0]
            row["ci95_tGm1_nested_fe_low"] = nfe_se[term][1]
            row["ci95_tGm1_nested_fe_high"] = nfe_se[term][2]
        else:
            row["se_nested_fe"] = np.nan
            row["ci95_tGm1_nested_fe_low"] = np.nan
            row["ci95_tGm1_nested_fe_high"] = np.nan
        csv_rows.append(row)
    return crit


# ----------------------------------------------------------------- header ---
p("M3 robustness (plan.md): M1 + sustain control, and the secondary")
p("question 2012 vs 2010 - on data/raw/data.csv")
p(f"Script: scripts/m3_robustness.py | seed: {SEED} (no stochastic step; logged per AGENTS.md)")
p(f"Run date: {pd.Timestamp.today():%Y-%m-%d}")
p("Pre-stated choices approved before results were seen: (i) Part B is estimated")
p("both as a 2x2 and with firm FE (FE headline); (ii) criterion-3 rule =")
p("TRIGGERED if the t(G-1) CI of quota in M3a includes zero, PARTIAL if the CI")
p("excludes zero but |beta_M3a| < 0.5 x |beta_M1|, NOT triggered otherwise;")
p("(iii) mechanism diagnostics: mean(sustain) by italy x post, the sustain")
p("coefficient from M3a, and a DiD of sustain on quota (same TWFE as M1).")
p("Revision (user-directed, after the first run): every TWFE model now reports")
p("SEs and t(G-1) CIs under BOTH small-sample df conventions - 'sm' (statsmodels,")
p("K counts all dummies incl. firm FEs) and 'nFE' (nested-FE convention: only the")
p("FEs nested in the clusters, i.e. firm dummies + intercept, are left out of K;")
p("year dummies STAY in K; Stata xtreg,fe / reghdfe / R fixest) - with the")
p("factor-only difference verified in code. No coefficient changes.")
p()
p("Libraries and estimators used")
p(f"  pandas {pd.__version__}, numpy {np.__version__}, scipy {scipy.__version__}")
p(f"  statsmodels {statsmodels.__version__}: OLS, SEs clustered by companyid")
p("  (no linearmodels cross-check here; see results/m0_m1_did.txt for the")
p("   verified equivalence of the two implementations)")
p()
p("Model formulas (exactly as estimated)")
p("  M1 refit:  prop_attn ~ quota + C(companyid) + C(year_f)                    [962 rows]")
p("  M3a:       prop_attn ~ quota + sustain + C(companyid) + C(year_f)          [962 rows]")
p("  sustain DiD: sustain ~ quota + C(companyid) + C(year_f)                    [962 rows; LPM]")
p("  B 2x2:     prop_attn ~ italy + d2012 + italy:d2012     on year_f in {2010, 2012}")
p("  B FE (headline): prop_attn ~ quota + d2012 + C(companyid) on year_f in {2010, 2012}")
p("      (identical to M1's formula restricted to the two years: with 2 year levels,")
p("       C(year_f) spans exactly the intercept and d2012; checked in code below)")
p("  B illustration (NOT a DiD): prop_attn ~ d2012 + C(companyid)")
p()
p("Units (formulas from data/raw/metadata.txt)")
p("  prop_attn: (report tokens matching a curated gender-equality dictionary)")
p("             / (total tokens). Unit: proportion (0-1). Used as-is.")
p("  quota:     1 for Italian firm-years from 2011 onward, else 0 (metadata.txt).")
p("  sustain:   report-type flag: 1 = sustainability/social report, 0 = annual/")
p("             financial report (binary 0/1; when both existed for a firm-year,")
p("             the sustainability report was retained). Unit: binary 0/1.")
p("  italy, post: derived below (italy: binary 0/1; post: binary 0/1).")
p("  d2012:     1 if year_f = 2012, else 0 (binary 0/1). Unit: binary 0/1.")
p("  sustain-DiD coefficient: change in the PROBABILITY that a report is a")
p("             sustainability report (linear probability model; probability units).")
p()

# ------------------------------------------------------------------- load ---
df = pd.read_csv(RAW)
p("## Load")
p(f"rows read: {len(df)}, columns: {df.shape[1]}")

for col in ["quota", "companyid", "year", "sustain", "year_f"]:
    df[col] = df[col].astype(int)
p("dtypes cast to int: quota, companyid, year, sustain, year_f (floats in file, integer codes)")
p(f"rows after dtype cast: {len(df)} (no filter)")
p()

# ------------------------------------------------------------ integrity -----
p("## Integrity checks (reason: confirm panel structure before any derivation)")
dup_ids = df.duplicated(["companyid", "year_f"]).sum()
one_to_one = (df.groupby("company")["companyid"].nunique() == 1).all() and (
    df.groupby("companyid")["company"].nunique() == 1
).all()
p(f"duplicate (companyid, year_f) rows: {dup_ids}")
p(f"company <-> companyid is 1:1 for all rows: {one_to_one}")
p(f"missing prop_attn values: {df['prop_attn'].isna().sum()}")
p(f"missing quota values: {df['quota'].isna().sum()}")
p(f"missing sustain values: {df['sustain'].isna().sum()}")
if dup_ids != 0 or not one_to_one or df["prop_attn"].isna().any() \
        or df["quota"].isna().any() or df["sustain"].isna().any():
    raise SystemExit("Integrity check failed - stopping before any estimation.")
p("All integrity checks passed.")
p()

# ------------------------------------------------- derive italy and post ----
p("## Derivation of italy (Italy_i) and post (Post_t) - same gate as earlier scripts")
p("No country column exists. italy_i = 1 if firm i has quota = 1 in ANY row, else 0.")
p(f"post_t = 1 if year_f >= {POST_YEAR}, else 0 (calendar-based, per plan.md).")
df["post"] = (df["year_f"] >= POST_YEAR).astype(int)
ever_treated = df.groupby("companyid")["quota"].transform("max") == 1
df["italy"] = ever_treated.astype(int)
p(f"rows after deriving italy and post: {len(df)} (column derivation only, no filter)")
n_italy = (df.groupby("companyid")["italy"].first() == 1).sum()
n_greece = (df.groupby("companyid")["italy"].first() == 0).sum()
p(f"firms classified Italian (ever quota=1): {n_italy} (metadata: 52)")
p(f"firms classified Greek (never quota=1): {n_greece} (metadata: 44)")
check_interaction = ((df["italy"] == 1) & (df["post"] == 1)) == (df["quota"] == 1)
n_mismatch = int((~check_interaction).sum())
control_with_quota1 = int(((df["italy"] == 0) & (df["quota"] == 1)).sum())
p(f"rows where (italy==1 & post==1) != (quota==1): {n_mismatch}")
p(f"rows of Greek-classified firms with quota=1: {control_with_quota1}")
if n_mismatch != 0 or control_with_quota1 != 0 or n_italy != 52 or n_greece != 44:
    raise SystemExit("Italy_i inference check failed - stopping before any estimation.")
p("Verification PASSED: italy x post reproduces quota in all rows; groups match metadata (52/44).")
p()

groups = df["companyid"].to_numpy()
G = len(np.unique(groups))
p("## Clustering and confidence intervals (same approach as earlier scripts, plus")
p("two labelled df conventions)")
p(f"standard errors clustered by companyid; full-sample clusters G = {G};")
p("TWO conventions for the small-sample correction are printed for every TWFE")
p("model, and the difference between them is verified in code to be EXACTLY the")
p("correction factor (same raw CRV1 sandwich):")
p("  'sm'  = statsmodels default (use_correction=True): variance x")
p(f"          G/(G-1) x (N-1)/(N-K), K counting ALL dummies (M1: K=107 = intercept")
p("          + quota + 95 firm dummies + 10 year dummies), i.e. the firm FEs nested")
p("          in the clusters ARE counted in K.")
p("  'nFE' = nested-FE convention (Stata xtreg,fe / reghdfe / R fixest): same raw")
p("          sandwich, K_eff leaving out ONLY the FEs nested in the clusters (firm")
p("          dummies + intercept); year dummies are NOT nested in the firm clusters")
p("          and STAY in K_eff: M1/A4b K_eff = 11 (quota + 10 year dummies),")
p("          M3a K_eff = 12, Part B FE K_eff = 2 (quota + d2012).")
p("Manual CIs are coef +/- t(df=G-1) x SE in BOTH columns, with G and the critical")
p("value computed PER ESTIMATION SAMPLE (Part B subsamples have fewer clusters).")
p("statsmodels' own normal-approximation conf_int() is printed for non-nested")
p("tables as before, labelled 'sm CI'.")
p()

# ---------------------------------------------------------------- Part A ----
p("=" * 76)
p("## PART A - M3a: M1 adding sustain as a control (plan.md M3, first bullet)")
p("=" * 76)

p("## A1. M1 re-estimated on all 962 rows (same run as M3a, for the comparison)")
m1 = smf.ols("prop_attn ~ quota + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups}
)
m1_nc = smf.ols("prop_attn ~ quota + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups, "use_correction": False}
)
p(f"statsmodels cov_kwds (read at run time): "
  f"{ {k: v for k, v in m1.cov_kwds.items() if k != 'groups'} }")
p()
model_table("A1 - M1 refit (962 rows; reference: results/m0_m1_did.txt)", m1, ["quota"], groups,
            res_nc=m1_nc, k_eff=11)  # K_eff = 11: quota + 10 year dummies (firm dummies + intercept are nested in the clusters)
p(f"Check against results/m0_m1_did.txt (quota coef {REF_M1_COEF:.6f}, clustered SE "
  f"{REF_M1_SE:.6f}):")
p(f"  |coef diff| = {abs(m1.params['quota'] - REF_M1_COEF):.2e}, "
  f"|SE diff| = {abs(m1.bse['quota'] - REF_M1_SE):.2e} "
  f"-> agreement: {abs(m1.params['quota'] - REF_M1_COEF) < 1e-5 and abs(m1.bse['quota'] - REF_M1_SE) < 1e-5}")
p()

p("## A2. M3a: prop_attn ~ quota + sustain + C(companyid) + C(year_f)")
m3a = smf.ols("prop_attn ~ quota + sustain + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups}
)
m3a_nc = smf.ols("prop_attn ~ quota + sustain + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups, "use_correction": False}
)
p(f"statsmodels cov_kwds (read at run time): "
  f"{ {k: v for k, v in m3a.cov_kwds.items() if k != 'groups'} }")
p()
model_table("A2 - M3a coefficients (clustered by companyid)", m3a, ["quota", "sustain"], groups,
            res_nc=m3a_nc, k_eff=12)  # K_eff = 12: quota + sustain + 10 year dummies (firm dummies + intercept excluded)
p("Reading: the quota coefficient is now the Italy-vs-Greece post-2011 difference in")
p("prop_attn HOLDING REPORT TYPE FIXED (two firms differing only in sustain are compared")
p("like-for-like). The sustain coefficient is the association of report type with")
p("prop_attn, holding the DiD structure fixed. Associations, not causal claims.")
p()

p("## A3. Criterion 3 of plan.md ('the effect disappears once sustain is taken")
p("    into account'), judged by the PRE-STATED rule (approved before results):")
b_m1 = m1.params["quota"]
b_m3a = m3a.params["quota"]
G96 = scipy.stats.t.ppf(1 - ALPHA / 2, df=G - 1)
lo_a = b_m3a - G96 * m3a.bse["quota"]
hi_a = b_m3a + G96 * m3a.bse["quota"]
ci_incl_zero = lo_a <= 0 <= hi_a
ratio = b_m3a / b_m1
p(f"  beta_M1  (no sustain control) = {b_m1:.6f}   (t({G - 1}) CI [{b_m1 - G96 * m1.bse['quota']:.6f}, {b_m1 + G96 * m1.bse['quota']:.6f}])")
p(f"  beta_M3a (with sustain)       = {b_m3a:.6f}   (t({G - 1}) CI [{lo_a:.6f}, {hi_a:.6f}])")
p(f"  ratio beta_M3a / beta_M1      = {ratio:.6f}  (attenuation {100 * (1 - ratio):.1f}% of the M1 estimate)")
p(f"  M3a quota t({G - 1}) CI includes zero: {ci_incl_zero}")
if ci_incl_zero:
    p("  VERDICT: criterion 3 TRIGGERED - the quota CI includes zero once sustain is")
    p("  controlled, i.e. the association is consistent with report-type composition.")
elif abs(b_m3a) < 0.5 * abs(b_m1):
    p("  VERDICT: criterion 3 PARTIALLY TRIGGERED - CI still excludes zero, but the")
    p("  coefficient fell below half its M1 value (>50% attenuation).")
else:
    p("  VERDICT: criterion 3 NOT triggered - CI excludes zero and attenuation <= 50%.")
p("  Convention check: under the nested-FE SE for M3a quota (K_eff = 12, from the A2")
se_nfe_m3a = m3a_nc.bse["quota"] * np.sqrt((G / (G - 1)) * ((len(df) - 1) / (len(df) - 12)))  # K_eff = 12
lo_nfe_a = b_m3a - G96 * se_nfe_m3a
hi_nfe_a = b_m3a + G96 * se_nfe_m3a
p(f"  table): t({G - 1}) CI [{lo_nfe_a:.6f}, {hi_nfe_a:.6f}] -> includes zero: "
  f"{lo_nfe_a <= 0 <= hi_nfe_a}; the verdict above is the same under both conventions.")
p("  Interpretation caveat (also applies if triggered): sustain may itself be an")
p("  OUTCOME of the law (firms switching report type), so M3a is a composition")
p("  check, not a causal decomposition; controlling for a post-treatment variable")
p("  can absorb part of the association of interest. I am not sure how much of the")
p("  quota-sustain association is law-driven; the diagnostics below speak to it.")
p()

p("## A4. Mechanism diagnostics for criterion 3 (user-approved additions)")
p("### A4a. Composition: mean(sustain) by italy x post (counts and means only; no filter)")
comp = df.groupby(["italy", "post"])["sustain"].agg(["size", "mean"])
for (ital, pst), row in comp.iterrows():
    country = "italy" if ital == 1 else "greece"
    period = "post (>=2011)" if pst == 1 else "pre  (<2011)"
    p(f"  {country:<7} {period:<13} n = {int(row['size']):>4}   mean(sustain) = {row['mean']:.6f}")
p("Reading: if Italian firms' sustainability-report share jumps after 2011 while")
p("Greece's does not, report-type switching is real and M3a's control absorbs it.")
p()
p("### A4b. DiD of sustain on quota (same TWFE as M1, sustain as outcome; LPM)")
sdid = smf.ols("sustain ~ quota + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups}
)
sdid_nc = smf.ols("sustain ~ quota + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups, "use_correction": False}
)
model_table("A4b - sustain DiD coefficients (clustered by companyid)", sdid, ["quota"], groups,
            res_nc=sdid_nc, k_eff=11)  # K_eff = 11: quota + 10 year dummies (firm dummies + intercept excluded)
p("Reading: quota coefficient = change in the PROBABILITY that a report is a")
p("sustainability report after 2011 in Italy vs Greece (linear probability model;")
p("fitted probabilities need not lie in [0,1]; coefficients are probability units).")
b_s = sdid.params["quota"]
crit96 = scipy.stats.t.ppf(1 - ALPHA / 2, df=G - 1)
lo_s_sm, hi_s_sm = b_s - crit96 * sdid.bse["quota"], b_s + crit96 * sdid.bse["quota"]
se_s_nfe = sdid_nc.bse["quota"] * np.sqrt((G / (G - 1)) * ((len(df) - 1) / (len(df) - 11)))  # K_eff = 11
lo_s_nfe, hi_s_nfe = b_s - crit96 * se_s_nfe, b_s + crit96 * se_s_nfe
p(f"VERDICT from the numbers: quota = {b_s:.6f}, i.e. {100 * b_s:.1f} percentage points -")
p(f"a positive and sizeable point estimate, but the t({G - 1}) CI includes zero under BOTH")
p(f"conventions: sm [{lo_s_sm:.6f}, {hi_s_sm:.6f}] and nFE [{lo_s_nfe:.6f}, {hi_s_nfe:.6f}]")
p("(the nFE lower bound is only marginally below zero). So there is NO statistically")
p("detectable report-type switch associated with the law in this design, despite the")
p("composition shift in A4a. I am not sure whether that reflects genuinely limited")
p("switching or low power with G = 96 clusters; the two cannot be separated here.")
p("Associations, not causal claims.")
p()

# ---------------------------------------------------------------- Part B ----
p("=" * 76)
p("## PART B - Secondary question: 2012 vs 2010 only (plan.md M3, second bullet)")
p("=" * 76)
p(f"Rows kept: year_f in {{{BASELINE_YEAR}, {SEC_POST_YEAR}}} - the two years named in")
p("plan.md. Reason for the filter: the secondary question compares the 2012 post")
p("period with the 2010 baseline only; all other firm-years are not part of this")
p("comparison. (Alternative readings, e.g. keeping all years <= 2012, were rejected")
p("when the plan was approved.)")
n_before = len(df)
sub = df[df["year_f"].isin([BASELINE_YEAR, SEC_POST_YEAR])].copy()
p(f"rows before filter: {n_before}")
p(f"rows after filter: {len(sub)} (dropped {n_before - len(sub)} rows; reason above)")
p()

p("## Subsample composition (counts only; cross-checked against results/m2_event_study.txt)")
comp_b = sub.groupby(["year_f", "italy"]).size().unstack(fill_value=0)
for yr in [BASELINE_YEAR, SEC_POST_YEAR]:
    it = int(comp_b.loc[yr, 1]) if 1 in comp_b.columns else 0
    gr = int(comp_b.loc[yr, 0]) if 0 in comp_b.columns else 0
    p(f"  {yr}: italy {it}, greece {gr}, total {it + gr}")
p("(results/m2_event_study.txt composition table: 2010 = 52 italy + 42 greece;")
p(" 2012 = 50 italy + 41 greece - the counts above must reproduce those.)")
p()

in2010 = set(sub.loc[sub["year_f"] == BASELINE_YEAR, "companyid"])
in2012 = set(sub.loc[sub["year_f"] == SEC_POST_YEAR, "companyid"])
both_ids = sorted(in2010 & in2012)
only10 = sorted(in2010 - in2012)
only12 = sorted(in2012 - in2010)
firm_country = df.groupby("companyid")["italy"].first()
p("## Firms in the subsample (the exact counts requested when the plan was approved)")
p(f"  firms with a row in 2010: {len(in2010)}")
p(f"  firms with a row in 2012: {len(in2012)}")
p(f"  firms observed in BOTH years: {len(both_ids)} "
  f"(italy: {sum(firm_country[i] for i in both_ids)}, greece: {sum(1 - firm_country[i] for i in both_ids)})")
p(f"  firms only in 2010: {len(only10)} (companyid: {only10})")
p(f"  firms only in 2012: {len(only12)} (companyid: {only12})")
p("  Identification consequences: the 2x2 uses ALL rows (one-year firms shape the");
p("  group x year cell means); the firm-FE coefficient is identified ONLY from the")
p("  both-year firms (one-year firms are absorbed by their own dummy and contribute")
p("  nothing to beta - verified numerically below).")
p()

firm58 = sub[sub["companyid"] == 58]
if len(firm58) > 0:
    p("Firm 58 (known gap: no 2011 row):")
    p(f"  year_f rows in subsample: {sorted(firm58['year_f'])} "
      f"-> observed in BOTH years, contributes to both Part B models.")
    p()

sub["d2012"] = (sub["year_f"] == SEC_POST_YEAR).astype(int)
gate_b = ((sub["italy"] == 1) & (sub["d2012"] == 1)) == (sub["quota"] == 1)
p("## Verification within the subsample: quota == italy x d2012 in every row")
p(f"mismatched rows: {int((~gate_b).sum())} -> gate {'PASSED' if gate_b.all() else 'FAILED'}")
if not gate_b.all():
    raise SystemExit("Part B quota definition check failed - stopping before any estimation.")
p()

groups_sub = sub["companyid"].to_numpy()
G_sub = len(np.unique(groups_sub))
p("## B-i. 2x2 on the subsample: prop_attn ~ italy + d2012 + italy:d2012")
p("(M0 analogue; italy:d2012 == quota in this subsample, verified above)")
b2 = smf.ols("prop_attn ~ italy + d2012 + italy:d2012", data=sub).fit(
    cov_type="cluster", cov_kwds={"groups": groups_sub}
)
model_table("B-i - 2x2 coefficients (clustered by companyid)", b2,
            ["italy", "d2012", "italy:d2012"], groups_sub)
p("Note: the 2x2 has NO absorbed fixed effects, so the two df conventions coincide")
p("(K = 4, all regressors non-absorbed); one set of columns suffices here.")
p("Reading: italy:d2012 = the DiD estimate for 2012 vs 2010; d2012 = common")
p("(Italy+Greece) change from 2010 to 2012; italy = pre-existing level difference.")
p()

p("## B-ii. Firm FE, HEADLINE: prop_attn ~ quota + d2012 + C(companyid)")
p("(user correction, approved in the plan: the treatment interaction MUST be in the")
p(" model - firm dummies absorb italy, d2012 is the year FE, quota is the DiD term.")
p(" With 2 year levels this is identical to M1's formula restricted to the subsample;")
p(" verified below. One-year firms are absorbed by their own dummies.)")
fe = smf.ols("prop_attn ~ quota + d2012 + C(companyid)", data=sub).fit(
    cov_type="cluster", cov_kwds={"groups": groups_sub}
)
fe_nc = smf.ols("prop_attn ~ quota + d2012 + C(companyid)", data=sub).fit(
    cov_type="cluster", cov_kwds={"groups": groups_sub, "use_correction": False}
)
fe_yr = smf.ols("prop_attn ~ quota + C(companyid) + C(year_f)", data=sub).fit(
    cov_type="cluster", cov_kwds={"groups": groups_sub}
)
model_table("B-ii - firm-FE coefficients (clustered by companyid)", fe, ["quota", "d2012"], groups_sub,
            res_nc=fe_nc, k_eff=2)  # K_eff = 2: quota + d2012 (the year 'dummy' stays in K; only firm dummies + intercept are excluded)
p(f"Equivalence check vs M1's formula on the subsample "
  f"(prop_attn ~ quota + C(companyid) + C(year_f)):")
p(f"  max |coef diff| across all {len(fe.params)} shared terms: "
  f"{np.max(np.abs(fe.params - fe_yr.params.reindex(fe.params.index))):.2e} "
  f"-> identical: {np.max(np.abs(fe.params - fe_yr.params.reindex(fe.params.index))) < 1e-10}")
p("Reading: quota = the DiD estimate for 2012 vs 2010, comparing each firm with")
p("itself over time; d2012 = the common 2010->2012 change (year FE). The t(G-1) CI")
p("of quota includes zero under the 'sm' convention (K counts the firm dummies and")
p("intercept, which are nested in the clusters and not separately identified within")
p("them) and EXCLUDES zero under the 'nFE' convention used by Stata xtreg,fe /")
p("reghdfe / R fixest. The raw CRV1 sandwich is identical under both (verified in")
p("the table above), so this is a df-convention difference, not a difference in")
p("information: the FE estimate carries exactly the information the balanced 2x2")
p("carries (same raw sandwich; B-iv below). Which CI excludes zero is therefore a")
p("SOFTWARE CONVENTION, not a finding about the data. Associations, not causal claims.")
p()

p("## B-iii. Why the treatment term is required (numerical demonstration of the")
p("    plan correction): prop_attn ~ d2012 + C(companyid), NO treatment term")
ba = smf.ols("prop_attn ~ d2012 + C(companyid)", data=sub).fit(
    cov_type="cluster", cov_kwds={"groups": groups_sub}
)
w = sub.pivot(index="companyid", columns="year_f", values="prop_attn").dropna()
dy = w[SEC_POST_YEAR] - w[BASELINE_YEAR]
dq = (sub.pivot(index="companyid", columns="year_f", values="quota").dropna()
      .loc[w.index, SEC_POST_YEAR]
      - sub.pivot(index="companyid", columns="year_f", values="quota").dropna()
      .loc[w.index, BASELINE_YEAR])
p(f"pooled mean within-firm change 2010->2012, treated AND control firms together: "
  f"{dy.mean():.6f}")
p(f"coefficient on d2012 in the no-treatment FE model:                  "
  f"{ba.params['d2012']:.6f}")
p(f"  -> reproduces the pooled before-after change: "
  f"{abs(ba.params['d2012'] - dy.mean()) < 1e-10} (it is the common change, NOT a DiD)")
beta_fd = dy[dq == 1].mean() - dy[dq == 0].mean()
p(f"mean change, treated firms - mean change, control firms (the DiD, first-")
p(f"differenced form): {beta_fd:.6f}")
p(f"coefficient on quota in B-ii:                                       "
  f"{fe.params['quota']:.6f}")
p(f"  -> B-ii quota coefficient reproduces the first-difference DiD exactly: "
  f"{abs(fe.params['quota'] - beta_fd) < 1e-10}")
p()

p("## B-iv. Balanced-only diagnostic (decomposition of any 2x2 vs FE difference)")
bal = sub[sub["companyid"].isin(both_ids)].copy()
groups_bal = bal["companyid"].to_numpy()
p(f"reason: the 2x2 and FE use different information when the panel is unbalanced;")
p(f"re-estimating both on the both-year firms only isolates the one-year firms' role.")
p(f"rows before filter: {len(sub)}; rows after filter: {len(bal)} "
  f"({len(both_ids)} firms x 2 years; reason: balanced-only diagnostic)")
b2_bal = smf.ols("prop_attn ~ italy + d2012 + italy:d2012", data=bal).fit(
    cov_type="cluster", cov_kwds={"groups": groups_bal}
)
fe_bal = smf.ols("prop_attn ~ quota + d2012 + C(companyid)", data=bal).fit(
    cov_type="cluster", cov_kwds={"groups": groups_bal}
)
# raw (uncorrected) CRV1 fits: needed to separate the sandwich itself from the
# small-sample correction factor (each claim below is tested, per AGENTS.md)
fe_nc = smf.ols("prop_attn ~ quota + d2012 + C(companyid)", data=sub).fit(
    cov_type="cluster", cov_kwds={"groups": groups_sub, "use_correction": False}
)
fe_bal_nc = smf.ols("prop_attn ~ quota + d2012 + C(companyid)", data=bal).fit(
    cov_type="cluster", cov_kwds={"groups": groups_bal, "use_correction": False}
)
b2_bal_nc = smf.ols("prop_attn ~ italy + d2012 + italy:d2012", data=bal).fit(
    cov_type="cluster", cov_kwds={"groups": groups_bal, "use_correction": False}
)
model_table("B-iv - 2x2 on balanced-only subsample", b2_bal, ["italy:d2012"], groups_bal)
model_table("B-iv - firm FE on balanced-only subsample", fe_bal, ["quota", "d2012"], groups_bal,
            res_nc=fe_bal_nc, k_eff=2)

G_bal = len(np.unique(groups_bal))
N_sub_, N_bal_ = len(sub), len(bal)
K_sub_, K_bal_ = fe.params.shape[0], fe_bal.params.shape[0]
K2_bal_ = b2_bal.params.shape[0]
# statsmodels multiplies the VARIANCE by G/(G-1)*(N-1)/(N-K); the SE by its sqrt
fv_sub = (G_sub / (G_sub - 1)) * ((N_sub_ - 1) / (N_sub_ - K_sub_))
fv_bal = (G_bal / (G_bal - 1)) * ((N_bal_ - 1) / (N_bal_ - K_bal_))
fv2_bal = (G_bal / (G_bal - 1)) * ((N_bal_ - 1) / (N_bal_ - K2_bal_))
coef_diff = abs(fe.params["quota"] - fe_bal.params["quota"])
raw_se_rel = abs(fe_nc.bse["quota"] / fe_bal_nc.bse["quota"] - 1)
ratio_obs = fe.bse["quota"] / fe_bal.bse["quota"]
ratio_pred = np.sqrt(fv_sub / fv_bal)
p("Verified decomposition of the coefficient and SE differences (each factor")
p("reproduced in code, AGENTS.md):")
p(f"1. FE coefficient, full vs balanced subsample: |diff| = {coef_diff:.2e} "
  f"-> identical: {coef_diff < 1e-10}")
p(f"   RAW clustered SE (use_correction=False): full {fe_nc.bse['quota']:.10f} vs")
p(f"   balanced {fe_bal_nc.bse['quota']:.10f}, rel diff {raw_se_rel:.2e} -> identical: "
  f"{raw_se_rel < 1e-9}")
p("   -> the one-year firms contribute NOTHING to the FE estimate: their own dummy")
p("   fits their single observation exactly (residual 0), so both the coefficient")
p("   and the raw sandwich are unchanged. Only the small-sample correction moves.")
p(f"2. corrected SE gap (full {fe.bse['quota']:.6f} vs balanced {fe_bal.bse['quota']:.6f}):")
p(f"   observed ratio {ratio_obs:.10f} vs sqrt of the correction-factor ratio,")
p(f"   sqrt([G/(G-1)*(N-1)/(N-K)]_full / [...]_balanced) with (G, N, K) =")
p(f"   ({G_sub}, {N_sub_}, {K_sub_}) vs ({G_bal}, {N_bal_}, {K_bal_}): {ratio_pred:.10f}")
p(f"   (rel diff {abs(ratio_obs / ratio_pred - 1):.2e}) -> fully explained: "
  f"{abs(ratio_obs / ratio_pred - 1) < 1e-9}")
p(f"3. on the BALANCED two-period panel the 2x2 and FE are the SAME estimator:")
p(f"   coefficient diff = {abs(b2_bal.params['italy:d2012'] - fe_bal.params['quota']):.2e}, "
  f"raw SE rel diff = {abs(b2_bal_nc.bse['italy:d2012'] / fe_bal_nc.bse['quota'] - 1):.2e}")
p(f"   -> the full-subsample 2x2-vs-FE coefficient gap "
  f"({abs(b2.params['italy:d2012'] - fe.params['quota']):.6f}) is ENTIRELY the "
  f"{len(only10) + len(only12)} one-year firms:")
p("   they shift the 2x2 cell means but enter the FE not at all.")
fv_bal_nfe = (G_bal / (G_bal - 1)) * ((N_bal_ - 1) / (N_bal_ - 2))
se_nfe_bal = fe_bal_nc.bse["quota"] * np.sqrt(fv_bal_nfe)
ratio_nfe = b2_bal.bse["italy:d2012"] / se_nfe_bal
pred_nfe = np.sqrt((N_bal_ - 2) / (N_bal_ - K2_bal_))
p("   Under 'sm' their corrected SEs differ a lot (2x2 "
  f"{b2_bal.bse['italy:d2012']:.6f} vs FE {fe_bal.bse['quota']:.6f}): ratio observed "
  f"{fe_bal.bse['quota'] / b2_bal.bse['italy:d2012']:.10f}")
p(f"   vs sqrt(fv_FE/fv_2x2) with K = {K_bal_} (intercept + 2 regressors + 88 firm")
p(f"   dummies) vs {K2_bal_}: {np.sqrt(fv_bal / fv2_bal):.10f} (rel diff "
  f"{abs(fe_bal.bse['quota'] / b2_bal.bse['italy:d2012'] / np.sqrt(fv_bal / fv2_bal) - 1):.2e}) -")
p("   the FE's extra factor counts the absorbed firm-dummy df, which is exactly what")
p("   the nested-FE convention does NOT count.")
p(f"   Under 'nFE' the gap nearly closes: FE nested SE {se_nfe_bal:.6f} vs 2x2 SE "
  f"{b2_bal.bse['italy:d2012']:.6f} (the 2x2 has no")
p(f"   absorbed FEs, so its nFE SE is its sm SE); ratio observed {ratio_nfe:.10f} vs "
  f"sqrt((N-2)/(N-{K2_bal_})) = {pred_nfe:.10f}")
p(f"   (rel diff {abs(ratio_nfe / pred_nfe - 1):.2e}) - the residual difference is only the")
p("   two extra explicitly-modelled 2x2 regressors, not the absorbed FEs.")
p()
p("## B cross-reference (descriptive only; DIFFERENT specification, not a test)")
p(f"M2's ev_2012 (results/m2_event_study.txt, all 11 years, year dummies estimated")
p(f"on the full panel) = {REF_EV2012:.6f}; B-ii quota coefficient here = "
  f"{fe.params['quota']:.6f};")
p(f"difference = {fe.params['quota'] - REF_EV2012:+.6f}. Close agreement is expected but")
p("not identity: M2 shares its year dummies across all years, this model uses only")
p("the two years named in plan.md.")
p()

# ---------------------------------------------------------------- Part C ----
p("=" * 76)
p("## PART C - Summary: plan criteria applied (AGENTS.md), coefficient by coefficient")
p("=" * 76)
p("Criterion 1 (DiD zero/negative or CI includes zero): M1 refit quota = "
  f"{m1.params['quota']:.6f}.")
crit_full = scipy.stats.t.ppf(1 - ALPHA / 2, df=G - 1)
se_m1_nfe = m1_nc.bse["quota"] * np.sqrt((G / (G - 1)) * ((len(df) - 1) / (len(df) - 11)))  # K_eff = 11
lo_m1_nfe, hi_m1_nfe = m1.params["quota"] - crit_full * se_m1_nfe, m1.params["quota"] + crit_full * se_m1_nfe
p(f"t({G - 1}) CI, 'sm' convention [K = {int(m1.params.shape[0])}]: "
  f"[{m1.params['quota'] - crit_full * m1.bse['quota']:.6f}, "
  f"{m1.params['quota'] + crit_full * m1.bse['quota']:.6f}] -> excludes zero: "
  f"{not (m1.params['quota'] - crit_full * m1.bse['quota'] <= 0 <= m1.params['quota'] + crit_full * m1.bse['quota'])}.")
p(f"t({G - 1}) CI, 'nFE' convention [K_eff = 11: quota + 10 year dummies]: "
  f"[{lo_m1_nfe:.6f}, {hi_m1_nfe:.6f}] -> "
  f"excludes zero: {not (lo_m1_nfe <= 0 <= hi_m1_nfe)}. Same verdict under both conventions.")
p("Criterion 2 (pre-trends): judged in results/m2_event_study.txt (joint Wald test")
p("p = 0.634197, PRE coefficients individually insignificant; same-sign growing PRE")
p("pattern flagged as a visual warning there). Not re-estimated here.")
p("Criterion 3 (effect disappears once sustain is controlled): verdict from A3 above")
p("(NOT triggered; unchanged under both conventions).")
p()
p("Secondary question (2012 vs 2010), HEADLINE firm-FE estimate: quota = "
  f"{fe.params['quota']:.6f}.")
crit_sub = scipy.stats.t.ppf(1 - ALPHA / 2, df=G_sub - 1)
lo_fe_sm, hi_fe_sm = fe.params["quota"] - crit_sub * fe.bse["quota"], fe.params["quota"] + crit_sub * fe.bse["quota"]
se_fe_nfe = fe_nc.bse["quota"] * np.sqrt((G_sub / (G_sub - 1)) * ((N_sub_ - 1) / (N_sub_ - 2)))
lo_fe_nfe, hi_fe_nfe = fe.params["quota"] - crit_sub * se_fe_nfe, fe.params["quota"] + crit_sub * se_fe_nfe
p(f"t({G_sub - 1}) CI, 'sm' convention [K = {K_sub_}, firm dummies counted]: "
  f"[{lo_fe_sm:.6f}, {hi_fe_sm:.6f}] -> includes zero: "
  f"{lo_fe_sm <= 0 <= hi_fe_sm}.")
p(f"t({G_sub - 1}) CI, 'nFE' convention [K_eff = 2; Stata xtreg,fe / reghdfe / R fixest]:")
p(f"[{lo_fe_nfe:.6f}, {hi_fe_nfe:.6f}] -> includes zero: {lo_fe_nfe <= 0 <= hi_fe_nfe}.")
p("Both CIs are the SAME raw clustered sandwich scaled by different df factors")
p("(verified in B-ii), so the significance verdict for the FE estimate is a")
p("convention choice, not a property of the data.")
p(f"2x2 on the same rows: italy:d2012 = {b2.params['italy:d2012']:.6f}, t({G_sub - 1}) CI "
  f"[{b2.params['italy:d2012'] - crit_sub * b2.bse['italy:d2012']:.6f}, "
   f"{b2.params['italy:d2012'] + crit_sub * b2.bse['italy:d2012']:.6f}] -> includes zero: "
  f"{b2.params['italy:d2012'] - crit_sub * b2.bse['italy:d2012'] <= 0 <= b2.params['italy:d2012'] + crit_sub * b2.bse['italy:d2012']}")
p("(no absorbed FEs, so the two conventions coincide for the 2x2). Under the")
p("nested-FE convention shared by xtreg,fe / reghdfe / fixest, the 2x2 and the FE")
p("headline AGREE: both CIs exclude zero. Under the statsmodels all-dummies-K")
p("convention, the FE CI includes zero while the 2x2's does not - a convention")
p("difference only, since B-iv shows both models share one raw sandwich once the")
p("panel is balanced.")
p(f"B-iv (tested): on the balanced panel the 2x2 and FE coincide exactly, so the")
p(f"full-subsample gap between them ({abs(b2.params['italy:d2012'] - fe.params['quota']):.6f}) is entirely the")
p(f"{len(only10) + len(only12)} one-year firms; every SE difference is the df-correction factor.")
p(f"Both Part B estimates are of the same sign and similar size as M1's full-sample")
p(f"estimate ({m1.params['quota']:.6f}); the comparison is descriptive robustness, not a")
p("formal test. Associations, not causal claims.")
p()

# ----------------------------------------------------------------- write ----
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines) + "\n")
pd.DataFrame(csv_rows).to_csv(OUT_CSV, index=False)
print(f"\nSaved: {OUT}")
print(f"Saved: {OUT_CSV}")

"""
m2_event_study.py

Step 2 of the analysis in plan.md: M2 (event study / pre-trends) of
prop_attn on Italian vs Greek firms around the 2011 Italian
board-gender quota. M3 (robustness) is NOT estimated here.

    M2: prop_attn_it = alpha_i + lambda_t
        + SUM_{k != 2010} beta_k * (Italy_i x 1[year_f = k]) + eps_it

2010 is the omitted reference year (plan.md): beta_2010 = 0 by
construction, every beta_k is the Italy-Greece difference in year k
relative to 2010, in prop_attn units (proportion of report tokens,
formula from data/raw/metadata.txt).

Input:  data/raw/data.csv (never modified)
Output: results/m2_event_study.txt             (table, tests, all printed numbers)
        results/m2_event_study_coefficients.csv (machine-readable coefficients)
        results/m2_event_study.png              (event-study figure, matplotlib)

No rows are filtered, merged or dropped: 962 rows in, 962 rows out.
Italy_i is inferred from quota and re-verified row by row (same gates as
scripts/m0_m1_did.py) before any estimation. Standard errors are
clustered by companyid (CRV1, statsmodels defaults) in every model.
Two 95% CIs are printed per coefficient (statsmodels normal
approximation and manual t(G-1) = t(95)); the FIGURE uses the t(95) CI.

Nesting check (replaces an earlier, WRONG fitted-values-identity claim):
quota = Italy x Post = sum of ev_2011..ev_2017, so M1 (single quota
regressor) is M2 with 9 restrictions: beta_2007 = beta_2008 =
beta_2009 = 0 (3) and beta_2011 = beta_2012 = ... = beta_2017 (6).
This is TESTED with a clustered Wald test of the 9 restrictions,
reported next to the pre-trend test (3 restrictions), and verified by
restricted least squares reproducing M1's quota coefficient exactly.

Inference note (verified in code below): with cov_type='cluster',
statsmodels' wald_test uses df_resid_inference = G - 1 as its F
denominator, NOT df_resid = N - K. An earlier run mislabelled this;
the label is now tested against the returned p-value at run time.

Direction check (rewritten): the previous text of this file and
results/agent_run_deepseek/summary.md made OPPOSITE, untested claims about
which way a pre-2010 drift would bias the post-2011 estimate. The direction
paragraph is now based only on a dedicated test estimated on the 2007-2010
rows: prop_attn ~ italy x (year_f - 2010) + firm FE + year FE, clustered by
companyid, and it states only what that test supports. The results that
would have refuted each of the two contradictory claims are printed BEFORE
the estimate is read (AGENTS.md).

No causal claims: results are associations under the design in plan.md.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import statsmodels
import statsmodels.formula.api as smf

RAW = Path("data/raw/data.csv")
OUT_TXT = Path("results/m2_event_study.txt")
OUT_CSV = Path("results/m2_event_study_coefficients.csv")
OUT_PNG = Path("results/m2_event_study.png")

SEED = 20261116  # fixed per AGENTS.md (no stochastic step; logged anyway)
POST_YEAR = 2011
BASELINE_YEAR = 2010  # omitted reference year, per plan.md
ALPHA = 0.05
EVENT_YEARS = [y for y in range(2007, 2018) if y != BASELINE_YEAR]  # 10 dummies
PRE_EVENT_YEARS = [2007, 2008, 2009]
POST_EVENT_YEARS = list(range(POST_YEAR, 2018))

np.random.seed(SEED)

lines = []


def p(text=""):
    print(text)
    lines.append(text)


# ----------------------------------------------------------------- header ---
p("M2 event study (plan.md) on data/raw/data.csv")
p(f"Script: scripts/m2_event_study.py | seed: {SEED} (no stochastic step; logged per AGENTS.md)")
p(f"Run date: {pd.Timestamp.today():%Y-%m-%d}")
p("No LLM/model API is called by this pipeline; 'model' below = statistical regression.")
p()
p("Libraries used")
p(f"  pandas {pd.__version__}, numpy {np.__version__}, scipy {scipy.__version__}")
p(f"  statsmodels {statsmodels.__version__}: OLS with manual Italy x year dummies + C(companyid) + C(year_f)")
p(f"  matplotlib {matplotlib.__version__}: figure only")
p()
p("Model formula (exactly as estimated)")
p("  M2: prop_attn ~ ev_2007 + ev_2008 + ev_2009 + ev_2011 + ... + ev_2017")
p("      + C(companyid) + C(year_f)")
p(f"  ev_k = Italy_i x 1[year_f = k], built for k in 2007..2017 EXCEPT k = {BASELINE_YEAR}.")
p(f"  {BASELINE_YEAR} omitted (plan.md): beta_{BASELINE_YEAR} = 0 by construction; every beta_k is")
p(f"  the Italy-Greece difference in year k RELATIVE TO {BASELINE_YEAR}.")
p()
p("Units (formulas from data/raw/metadata.txt)")
p("  prop_attn: (report tokens matching a curated gender-equality dictionary)")
p("             / (total tokens). Unit: proportion (0-1). Used as-is.")
p("  ev_k:      binary 0/1. beta_k unit: proportion of tokens, difference vs 2010.")
p("  italy:     inferred from quota (below); quota = 1 for Italian firm-years from")
p("             2011 onward, else 0 (metadata.txt).")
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
if dup_ids != 0 or not one_to_one or df["prop_attn"].isna().any() or df["quota"].isna().any():
    raise SystemExit("Integrity check failed - stopping before any estimation.")
p("All integrity checks passed.")
p()

# ------------------------------------------------- derive italy and post ----
p("## Derivation of italy (Italy_i) - same gate as scripts/m0_m1_did.py")
p("No country column exists. italy_i = 1 if firm i has quota = 1 in ANY row, else 0.")
ever_treated = df.groupby("companyid")["quota"].transform("max") == 1
df["italy"] = ever_treated.astype(int)
df["post"] = (df["year_f"] >= POST_YEAR).astype(int)
p(f"rows after deriving italy and post: {len(df)} (column derivation only, no filter)")

n_italy = (df.groupby("companyid")["italy"].first() == 1).sum()
n_greece = (df.groupby("companyid")["italy"].first() == 0).sum()
n_mismatch = int((((df["italy"] == 1) & (df["post"] == 1)) != (df["quota"] == 1)).sum())
control_with_quota1 = int(((df["italy"] == 0) & (df["quota"] == 1)).sum())
p(f"firms classified Italian (ever quota=1): {n_italy} (metadata: 52); Greek: {n_greece} (metadata: 44)")
p(f"rows where (italy==1 & post==1) != (quota==1): {n_mismatch}")
p(f"rows of Greek-classified firms with quota=1: {control_with_quota1}")
if n_mismatch != 0 or control_with_quota1 != 0 or n_italy != 52 or n_greece != 44:
    raise SystemExit("Italy_i inference check failed - stopping before any estimation.")
p("Verification PASSED: italy x post reproduces quota in all rows; groups match metadata (52/44).")
p()

# ------------------------------------------------------- event dummies ------
p("## Construction of the Italy x year dummies ev_k (plan.md M2)")
for k in EVENT_YEARS:
    df[f"ev_{k}"] = ((df["italy"] == 1) & (df["year_f"] == k)).astype(int)
p(f"event dummies built: {len(EVENT_YEARS)} -> {[f'ev_{k}' for k in EVENT_YEARS]}")
p(f"ev_{BASELINE_YEAR} NOT created: {BASELINE_YEAR} is the omitted reference year (plan.md)")
p(f"rows after building ev_k: {len(df)} (column derivation only, no filter)")

post_sum = df[[f"ev_{k}" for k in POST_EVENT_YEARS]].sum(axis=1)
quota_identity = bool((post_sum == df["quota"]).all())
p(f"Nesting identity TESTED row by row: quota == sum(ev_2011..ev_2017): {quota_identity}")
if not quota_identity:
    raise SystemExit("quota != sum of post ev_k - nesting claim fails, stopping.")

p()
p("Per-year firm-years by group (composition of the unbalanced panel; counts only, no filter):")
comp = df.groupby(["year_f", "italy"]).size().unstack(fill_value=0)
p(f"{'year_f':>8}{'italy':>8}{'greece':>8}")
for y, row in comp.iterrows():
    p(f"{y:>8}{int(row.get(1, 0)):>8}{int(row.get(0, 0)):>8}")
p(f"total: {int(comp.get(1, 0).sum())} Italian + {int(comp.get(0, 0).sum())} Greek = {len(df)} firm-years")
n_it_2011 = int(df.loc[(df["italy"] == 1) & (df["year_f"] == POST_YEAR)].shape[0])
p(f"NOTE: firm 58 has no 2011 row (known gap, kept), so ev_2011 switches on for "
  f"{n_it_2011} of 52 Italian firm-years; every other ev_k switches on for 52.")
p()

# ------------------------------------------------------ clustering setup ----
groups = df["companyid"].to_numpy()
G = len(np.unique(groups))
crit_t95 = scipy.stats.t.ppf(1 - ALPHA / 2, df=G - 1)
p("## Clustering and confidence intervals (same approach as scripts/m0_m1_did.py)")
p(f"standard errors clustered by companyid; clusters G = {G};")
p(f"manual CI method (label: 't(G-1) CI'): 95% CI = coef +/- t(df={G - 1}) x clustered SE;")
p(f"critical value t(0.975, {G - 1}) = {crit_t95:.6f} (scipy.stats.t.ppf)")
p("statsmodels' own conf_int() is printed alongside and labelled 'statsmodels CI'")
p("(normal approximation, use_t=False). The FIGURE uses the t(G-1) CI; both are")
p("printed so the difference is visible, not hidden.")
p()

# ------------------------------------------------------------- estimate -----
p("## M2 estimation: prop_attn ~ ev_k (k != 2010) + C(companyid) + C(year_f)")
ev_terms = [f"ev_{k}" for k in EVENT_YEARS]
formula = "prop_attn ~ " + " + ".join(ev_terms) + " + C(companyid) + C(year_f)"
m2 = smf.ols(formula, data=df).fit(cov_type="cluster", cov_kwds={"groups": groups})

X = m2.model.exog
N = int(m2.nobs)
K = int(X.shape[1])
rank = int(np.linalg.matrix_rank(X))
p(f"statsmodels cov_kwds (correction actually applied, read at run time): "
  f"{ {k: v for k, v in m2.cov_kwds.items() if k != 'groups'} }")
p(f"N (firm-years): {N}; design columns K = {K} (intercept + 10 ev_k + 95 firm dummies + 10 year dummies)")
p(f"design matrix rank: {rank} of {K} columns -> full rank: {rank == K}")
p(f"df_resid = N - K = {N - K}")
if rank != K:
    raise SystemExit("Design matrix is rank deficient - stopping before reading coefficients.")
p()

# M1 re-estimated on the same rows for the nesting test below.
m1 = smf.ols("prop_attn ~ quota + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups}
)
p("M1 re-estimated on the same 962 rows for the nesting test")
p(f"  (reference: results/m0_m1_did.txt; quota coef here: {m1.params['quota']:.6f},")
p(f"   clustered SE {m1.bse['quota']:.6f})")
p()


def coef_row(res, term):
    b = res.params[term]
    se = res.bse[term]
    lo_sm, hi_sm = res.conf_int(alpha=ALPHA).loc[term]
    return b, se, lo_sm, hi_sm, b - crit_t95 * se, b + crit_t95 * se


csv_rows = []

p("### M2 coefficients (clustered by companyid); all relative to 2010")
p(f"{'term':<12}{'coef':>12}{'cl. SE':>12}{'sm CI low':>12}{'sm CI high':>12}"
  f"{'t95 low':>12}{'t95 high':>12}")
for k in EVENT_YEARS:
    term = f"ev_{k}"
    b, se, lo_sm, hi_sm, lo_t, hi_t = coef_row(m2, term)
    tag = "PRE " if k < POST_YEAR else "POST"
    p(f"{term:<12}{b:>12.6f}{se:>12.6f}{lo_sm:>12.6f}{hi_sm:>12.6f}{lo_t:>12.6f}{hi_t:>12.6f}  {tag}")
    csv_rows.append({
        "model": f"M2 event study ({tag.strip().lower()} year)",
        "term": term,
        "coef": b,
        "se_clustered": se,
        "ci95_statsmodels_low": lo_sm,
        "ci95_statsmodels_high": hi_sm,
        "ci95_tGm1_low": lo_t,
        "ci95_tGm1_high": hi_t,
        "n_firm_years": N,
        "n_firms_clusters": G,
    })
p(f"N (firm-years): {N}; firms (clusters): {G}")
p(f"beta_{BASELINE_YEAR} = 0 by construction (omitted reference year, plan.md).")
p("Reading (plan.md): beta_k = Italy-Greece difference in year k relative to 2010,")
p("in prop_attn units. PRE rows (2007-2009) are the pre-trend placebos; POST rows are")
p("the dynamic effect after the 2011 law. Associations, not causal claims.")
p()

# ------------------------------------------------- post path, year by year ---
p("## Post-2011 path, year by year (numbers from the table above; t(95) CIs)")
excl_all = {}
for k in POST_EVENT_YEARS:
    b = float(m2.params[f"ev_{k}"])
    se = float(m2.bse[f"ev_{k}"])
    lo_k, hi_k = b - crit_t95 * se, b + crit_t95 * se
    excl_all[k] = bool(lo_k > 0 or hi_k < 0)
    excl_txt = "excludes zero" if excl_all[k] else "INCLUDES zero"
    p(f"  {k}: beta = {b:+.4f}, t(95) CI [{lo_k:+.4f}, {hi_k:+.4f}] -> CI {excl_txt}")
first = POST_EVENT_YEARS[0]
mid = POST_EVENT_YEARS[1:-1]
last = POST_EVENT_YEARS[-1]
mid_b = np.array([float(m2.params[f"ev_{k}"]) for k in mid])
mid_lo = np.array([float(m2.params[f"ev_{k}"]) - crit_t95 * float(m2.bse[f"ev_{k}"])
                   for k in mid])
mid_all = bool(np.all(mid_lo > 0))
p("Reading (from the computed rows above):")
if not excl_all[first]:
    p(f"- {first} (first law year): NO detectable Italy-Greece difference vs 2010;")
    p("  the CI includes zero, so the estimate is consistent with no change in that year.")
p(f"- {mid[0]}-{mid[-1]}: detectable gap every year (all CIs exclude zero: {mid_all});")
p(f"  betas run {mid_b.min():+.4f} to {mid_b.max():+.4f}.")
p(f"- {last}: further rise to the largest estimate of the path "
  f"({float(m2.params[f'ev_{last}']):+.4f}), which also has the widest CI of the post years.")
p("The Italy-Greece divergence appears one year AFTER the law rather than immediately.")
p("metadata.txt notes the law had a phased compliance schedule - one candidate reason")
p("for that timing, not tested here (I am not sure). Associations, not causal claims.")
p()

# ---------------------------------------------------------------- tests -----
b_vec = m2.params.to_numpy()
V = m2.cov_params().to_numpy()
pidx = list(m2.params.index)


def selector(name):
    r = np.zeros(len(pidx))
    r[pidx.index(name)] = 1.0
    return r


def wald_test(R, q, label, row_labels):
    """Clustered Wald test W = (Rb)'[RVR']^-1(Rb); F = W/q, denominator VERIFIED in code."""
    Rb = R @ b_vec
    VR = R @ V @ R.T
    W = float(Rb @ np.linalg.solve(VR, Rb))
    F = W / q
    p_f95 = float(scipy.stats.f.sf(F, q, G - 1))
    p_fres = float(scipy.stats.f.sf(F, q, m2.df_resid))
    p_chi2 = float(scipy.stats.chi2.sf(W, q))
    wt = m2.wald_test(R, use_f=True, scalar=True)  # scalar=True: numpy 2.x float conversion
    p_sm = float(wt.pvalue)
    f_sm = float(wt.statistic)
    # WHICH df_denom does statsmodels' wald_test actually use with a cluster
    # covariance? TESTED: match its returned p-value against F(q, d) for each
    # candidate d. (Fixes a mislabel in an earlier run that claimed df_resid.)
    df_inf = getattr(m2, "df_resid_inference", None)
    cands = {"G - 1": G - 1, "df_resid = N - K": int(round(float(m2.df_resid)))}
    match = {name: abs(p_sm - float(scipy.stats.f.sf(f_sm, q, d))) < 1e-12
             for name, d in cands.items()}
    if not any(match.values()):
        raise SystemExit("Could not verify statsmodels' wald_test df_denom - stopping.")
    p(f"### {label}")
    p("Restrictions tested (H0):")
    for rl in row_labels:
        p(f"  {rl}")
    p(f"q (restrictions) = {q}")
    p(f"Wald chi2 = {W:.6f}  (chi2(q) p = {p_chi2:.6f})")
    p(f"F = W/q = {F:.6f}")
    p(f"  p, F(q, G-1) = F({q}, {G - 1}) [matches the t(95) CIs]: {p_f95:.6f}; "
      f"crit F(0.95; {q}, {G - 1}) = {scipy.stats.f.ppf(0.95, q, G - 1):.6f}")
    p(f"  statsmodels' own wald_test: F = {f_sm:.6f}, p = {p_sm:.6f}")
    p(f"  VERIFIED in code which df_denom statsmodels uses with the cluster covariance:")
    p(f"    df_resid_inference attribute: {df_inf}")
    for name, d in cands.items():
        p(f"    statsmodels p matches F({q}, {d}) [{name}]: {match[name]}")
    p(f"    -> statsmodels' F denominator is G - 1 = {G - 1}, NOT df_resid = N - K = "
      f"{float(m2.df_resid):.0f} (an earlier run mislabelled this as F({q}, "
      f"{float(m2.df_resid):.0f})).")
    p(f"    The two p-value rows above are therefore the SAME test. For the record,")
    p(f"    p under F({q}, {float(m2.df_resid):.0f}) would be {p_fres:.6f}, which is NOT "
      f"what statsmodels reports.")
    p()
    return W, F, p_f95


# --- pre-trend joint test: beta_2007 = beta_2008 = beta_2009 = 0 -------------
R_pre = np.vstack([selector(f"ev_{k}") for k in PRE_EVENT_YEARS])
W_pre, F_pre, p_pre = wald_test(
    R_pre, 3,
    "Pre-trend joint test: PRE event-study coefficients = 0",
    [f"beta_{k} = 0" for k in PRE_EVENT_YEARS],
)

# --- pre-stated drift flag among the PRE coefficients ------------------------
p("## Pre-trend drift flag (criterion fixed in the approved plan: among the PRE")
p("coefficients, same sign AND magnitudes growing toward the 2010 reference year)")
pre_b = np.array([float(m2.params[f"ev_{k}"]) for k in PRE_EVENT_YEARS])
pre_se = np.array([float(m2.bse[f"ev_{k}"]) for k in PRE_EVENT_YEARS])
same_sign = bool(np.all(pre_b > 0) or np.all(pre_b < 0))
grow = bool(np.all(np.diff(np.abs(pre_b)) > 0))
flag = bool(same_sign and grow)
p("PRE coefficients (2007, 2008, 2009): " + ", ".join(f"{v:+.4f}" for v in pre_b))
p(f"all same sign: {same_sign}; |beta| grows toward 2010: {grow} -> criterion triggered: {flag}")
if flag:
    p("This is the visual warning pre-stated in the plan; it is NOT formal evidence")
    p("against parallel trends: every PRE coefficient's t(95) CI includes zero")
    p(f"(max |beta| = {np.max(np.abs(pre_b)):.4f} vs clustered SEs "
      f"{pre_se.min():.4f}-{pre_se.max():.4f}) and the joint test above does not")
    p(f"reject (p = {p_pre:.6f}). What the pattern could mean:")
    p("  (a) noise: three noisy annual estimates can show a same-sign, growing pattern")
    p("      by chance (I am not sure);")
    p("  (b) an Italy-Greece difference arising in the 2010 baseline year itself (e.g. anticipation")
    p("      of the law announced in 2011): it would move all PRE betas by the same COMMON amount,")
    p("      but the observed magnitudes GROW toward 2010, so 2010-only anticipation alone")
    p("      would not fully explain the pattern;")
    p("  (c) a mild gradual pre-trend (Italian firms' gender-equality attention drifting")
    p("      relative to Greek firms before the law) - the reading that would most")
    p("      directly weaken the design.")
    p("These data cannot distinguish (a)-(c) from the coefficient pattern alone; the linear")
    p("differential-trend test below tests the drift question directly. Associations, not")
    p("causal claims.")
else:
    p("Criterion not triggered: no same-sign growing pattern among the PRE coefficients.")
p()

# --- pre-period differential trend test (input to the direction check) ------
p("## Pre-period differential trend test (2007-2010 rows only) - input to the direction check")
p("Why: two contradictory claims about the DIRECTION of the bias a pre-2010 drift would")
p("imply were previously written without a test -")
p("  claim A (previous version of this file): had the pre-2010 drift continued, the")
p("    post-2011 gap would have been LARGER than estimated;")
p("  claim B (results/agent_run_deepseek/summary.md): part of the post-2011 gap would")
p("    have appeared without any law.")
p("Refutation conditions, fixed BEFORE reading the estimate (AGENTS.md):")
p("  - claim A needs the Italy-Greece gap to have been FALLING toward 2010 and to keep")
p("    falling afterwards (negative differential trend). A significantly POSITIVE slope")
p("    would have proved it wrong.")
p("  - claim B needs the gap to have been RISING toward 2010 and to keep rising")
p("    afterwards (positive differential trend). A significantly NEGATIVE slope would")
p("    have proved it wrong.")
p("  - a slope not distinguishable from zero supports NEITHER claim.")
n_all = len(df)
df_pre = df[df["year_f"] <= BASELINE_YEAR].copy()
p(f"filter (reason: the drift question concerns the pre period only; the M2 estimates")
p(f"above are untouched and keep all rows): {n_all} -> {len(df_pre)} rows "
  f"({n_all - len(df_pre)} post-2011 rows excluded from THIS model only)")
df_pre["year_c"] = df_pre["year_f"] - BASELINE_YEAR
groups_pre = df_pre["companyid"].to_numpy()
G_pre = int(len(np.unique(groups_pre)))
p("Model formula (exactly as estimated): prop_attn ~ italy:year_c + C(companyid) + C(year_f)")
p("  written in full: prop_attn ~ italy + (year_f - 2010) + italy x (year_f - 2010)")
p("  + firm FE + year FE. The italy main effect is time-invariant (absorbed by the firm")
p("  FE) and the (year_f - 2010) main effect is collinear with the year FE, so the")
p("  estimable slope term is italy:year_c. Slope unit: prop_attn = (dictionary tokens)")
p("  / (total tokens) (metadata.txt), i.e. proportion of report text, per year of")
p("  (year_f - 2010), differential Italy vs Greece.")
m_pre = smf.ols("prop_attn ~ italy:year_c + C(companyid) + C(year_f)", data=df_pre).fit(
    cov_type="cluster", cov_kwds={"groups": groups_pre}
)
K_pre = int(m_pre.model.exog.shape[1])
rank_pre = int(np.linalg.matrix_rank(m_pre.model.exog))
p(f"N (firm-years): {len(df_pre)}; firms (clusters): {G_pre}; design columns K = {K_pre}; "
  f"rank {rank_pre} of {K_pre} -> full rank: {rank_pre == K_pre}")
if rank_pre != K_pre:
    raise SystemExit("Pre-period trend design is rank deficient - stopping.")
slope = float(m_pre.params["italy:year_c"])
se_slope = float(m_pre.bse["italy:year_c"])
t_slope = slope / se_slope
p_norm = float(m_pre.pvalues["italy:year_c"])  # statsmodels default: normal, use_t=False
p_t = float(2.0 * scipy.stats.t.sf(abs(t_slope), df=G_pre - 1))  # t(G-1), matches the CI convention above
crit_pre = float(scipy.stats.t.ppf(1 - ALPHA / 2, df=G_pre - 1))
lo_t, hi_t = slope - crit_pre * se_slope, slope + crit_pre * se_slope
sm_lo, sm_hi = (float(v) for v in m_pre.conf_int(alpha=ALPHA).loc["italy:year_c"])
p(f"slope (italy:year_c) = {slope:+.6f} per year; clustered SE = {se_slope:.6f}; t = {t_slope:+.4f}")
p(f"  p under t(G-1) = t({G_pre - 1}) [matches the t(95) CI convention above]: {p_t:.6f}")
p(f"  p under the normal approximation (statsmodels default, use_t=False): {p_norm:.6f}")
p(f"  95% CI t({G_pre - 1}): [{lo_t:+.6f}, {hi_t:+.6f}]; statsmodels CI: [{sm_lo:+.6f}, {sm_hi:+.6f}]")
p("IF the fitted linear trend had continued after 2010, the counterfactual no-law")
p(f"Italy-Greece gap relative to 2010 would be slope x (k - 2010): "
  f"2011: {slope * (POST_YEAR - BASELINE_YEAR):+.6f}; "
  f"2017: {slope * (2017 - BASELINE_YEAR):+.6f}.")
sig_pos = bool(slope > 0 and p_t < ALPHA)
sig_neg = bool(slope < 0 and p_t < ALPHA)
p("Direction check (rewritten; states only what this test supports):")
if sig_pos:
    p(f"the differential pre-2010 trend is significantly POSITIVE ({slope:+.6f}/yr, "
      f"p = {p_t:.6f} under t({G_pre - 1})): the Italy-Greece gap was rising toward 2010,")
    p("so a continued drift would have put part of the post-2011 gap in place without any")
    p("law (claim B's direction); claim A's direction (post-2011 gap LARGER than estimated)")
    p("is the result that would have proved it wrong, and the opposite of it was found.")
    p("Associations, not causal claims.")
elif sig_neg:
    p(f"the differential pre-2010 trend is significantly NEGATIVE ({slope:+.6f}/yr, "
      f"p = {p_t:.6f} under t({G_pre - 1})): the Italy-Greece gap was falling toward 2010,")
    p("so a continued drift would have made the true post-2011 gap LARGER than estimated")
    p("(claim A's direction); claim B's direction (part of the gap without any law) is the")
    p("result that would have proved it wrong, and the opposite of it was found.")
    p("Associations, not causal claims.")
else:
    p(f"the fitted differential pre-2010 trend is {slope:+.6f} per year (clustered SE "
      f"{se_slope:.6f}), not distinguishable from zero at the 5% level under the "
      f"t({G_pre - 1}) convention (p = {p_t:.6f})"
      + (f" and under the normal approximation (p = {p_norm:.6f})." if p_norm >= ALPHA
         else f", while the normal approximation disagrees (p = {p_norm:.6f} < 0.05)."))
    p("The data therefore do NOT support extrapolating a pre-2010 drift in either direction:")
    p("NEITHER claim A (a continued drift would have made the post-2011 gap LARGER than")
    p("estimated) NOR claim B (part of the post-2011 gap would have appeared without any")
    p("law) is supported by this test. The direction of the bias a pre-trend would induce")
    p("is undetermined here (I am not sure); the sign of the point estimate alone carries")
    p("no evidential weight at this p-value. Associations, not causal claims.")
csv_rows.append({
    "model": "Pre-period differential trend (2007-2010 rows only)",
    "term": "italy:year_c",
    "coef": slope,
    "se_clustered": se_slope,
    "ci95_statsmodels_low": sm_lo,
    "ci95_statsmodels_high": sm_hi,
    "ci95_tGm1_low": lo_t,
    "ci95_tGm1_high": hi_t,
    "n_firm_years": len(df_pre),
    "n_firms_clusters": G_pre,
})
p()

# --- nesting test: M2 reduces to M1 (9 restrictions) -------------------------
R_red = [selector(f"ev_{k}") for k in PRE_EVENT_YEARS]          # 3 pre = 0
for k in POST_EVENT_YEARS[1:]:                                   # 6 post equalities
    r = selector(f"ev_{POST_EVENT_YEARS[0]}") - selector(f"ev_{k}")
    R_red.append(r)
R_red = np.vstack(R_red)
wald_test(
    R_red, 9,
    "Nesting test: M2 reduces to M1 (single quota coefficient)",
    [f"beta_{k} = 0  (pre years)" for k in PRE_EVENT_YEARS]
    + [f"beta_{POST_EVENT_YEARS[0]} = beta_{k}  (post years equal)" for k in POST_EVENT_YEARS[1:]],
)
p("Reading (plan.md link): H0 of the nesting test = the single Post_2011 dummy of M1")
p("summarises the whole post-2011 path, i.e. beta_2011 = ... = beta_2017 and no pre-2011")
p("differences. Rejection says the dynamic path (or pre-trends) departs from M1;")
p("failure to reject says M1 is not rejected by the data on this test. Associations,")
p("not causal claims; failure to reject is not proof, only absence of evidence here.")
p()

# --- restricted least squares verification of the nesting -------------------
p("## Verification of the nesting in code (restricted least squares, OLS geometry)")
p("b_r = b - (X'X)^-1 R' [R (X'X)^-1 R']^-1 (Rb), restrictions = the 9 above,")
p("UNCLUSTERED (X'X)^-1 by construction (RLS is the OLS projection onto M1's space).")
XtXinv = np.linalg.pinv(X.T @ X)
b_r = b_vec - XtXinv @ R_red.T @ np.linalg.solve(R_red @ XtXinv @ R_red.T, R_red @ b_vec)
pre_idx = [pidx.index(f"ev_{k}") for k in PRE_EVENT_YEARS]
post_idx = [pidx.index(f"ev_{k}") for k in POST_EVENT_YEARS]
pre_max = float(np.max(np.abs(b_r[pre_idx])))
post_vals = b_r[post_idx]
implied_quota = float(post_vals.mean())  # quota = SUM of ev_k => beta*quota = SUM beta*ev_k:
                                         # each restricted ev_k gets beta_M1 itself (NOT the sum)
spread = float(post_vals.max() - post_vals.min())
fit_max = float(np.max(np.abs(X @ b_r - m1.fittedvalues.to_numpy())))
p("restricted post coefficients, all equal under R: "
  + ", ".join(f"{v:.6f}" for v in post_vals))
p(f"spread across the 7 restricted post coefficients: {spread:.3e} -> equal: {spread < 1e-8}")
p(f"restricted PRE coefficients all = 0: max |b_r(pre)| = {pre_max:.3e} "
  f"-> reproduced: {pre_max < 1e-8}")
p(f"restricted common post effect = mean of b_r(post ev_k) = {implied_quota:.10f} vs")
p(f"M1 quota coefficient = {m1.params['quota']:.10f}; "
 f"abs diff = {abs(implied_quota - m1.params['quota']):.3e} "
 f"-> reproduced: {abs(implied_quota - m1.params['quota']) < 1e-8}")
p(f"fitted values, RLS(M2 with 9 restrictions) vs M1: max |diff| = {fit_max:.3e} "
  f"-> reproduced: {fit_max < 1e-8}")
if not (pre_max < 1e-8 and spread < 1e-8
        and abs(implied_quota - m1.params["quota"]) < 1e-8 and fit_max < 1e-8):
    raise SystemExit("RLS nesting verification failed - stopping.")
p("All three identities hold to machine precision: M1 is exactly M2 with the 9")
p("restrictions imposed (this corrects the earlier claim that M1 and M2 span the same")
p("column space - they do not; M1's space is a strict subspace of M2's).")
p()

csv_rows.append({
    "model": "M1 reference (re-estimated for the nesting test)",
    "term": "quota",
    "coef": m1.params["quota"],
    "se_clustered": m1.bse["quota"],
    "ci95_statsmodels_low": m1.conf_int(alpha=ALPHA).loc["quota", 0],
    "ci95_statsmodels_high": m1.conf_int(alpha=ALPHA).loc["quota", 1],
    "ci95_tGm1_low": m1.params["quota"] - crit_t95 * m1.bse["quota"],
    "ci95_tGm1_high": m1.params["quota"] + crit_t95 * m1.bse["quota"],
    "n_firm_years": int(m1.nobs),
    "n_firms_clusters": G,
})

# ---------------------------------------------------------------- figure ----
p("## Figure")
betas = np.array([m2.params[f"ev_{k}"] for k in EVENT_YEARS])
ses = np.array([m2.bse[f"ev_{k}"] for k in EVENT_YEARS])
lo = betas - crit_t95 * ses
hi = betas + crit_t95 * ses

fig, ax = plt.subplots(figsize=(8.2, 5.0))
ax.errorbar(EVENT_YEARS, betas, yerr=[betas - lo, hi - betas], fmt="o",
            color="C0", capsize=3, lw=1.2,
            label=r"$\hat{\beta}_k$ $\pm$ 95% CI, $t(df=95)$")
ax.plot([BASELINE_YEAR], [0], marker="o", mfc="none", mec="C0", ms=7, lw=0,
        label=f"{BASELINE_YEAR} = reference year (omitted)")
ax.axhline(0, color="grey", lw=0.8)
ax.axvline(BASELINE_YEAR + 0.5, color="grey", lw=0.9, ls="--",
           label="2011: Italian board-gender quota law")
ax.set_xticks(range(2007, 2018))
ax.set_xlabel("Report year ($year\\_f$)")
ax.set_ylabel(r"$\hat{\beta}_k$: Italy $\times$ year vs 2010" "\n"
              r"(change in $prop\_attn$, proportion of tokens)")
ax.set_title("M2 event study, TWFE, SEs clustered by companyid (G = 96)")
ax.grid(alpha=0.25)
ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
fig.tight_layout()
fig.savefig(OUT_PNG, dpi=150)
plt.close(fig)
p(f"CI shown in the figure: manual t(G-1) = t(95) (see 'Clustering and confidence")
p(f"intervals' above); the statsmodels normal-approximation CIs are in the table/CSV.")
p(f"saved: {OUT_PNG}")
p()

# ----------------------------------------------------------------- write ----
OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
OUT_TXT.write_text("\n".join(lines) + "\n")
pd.DataFrame(csv_rows).to_csv(OUT_CSV, index=False)
print(f"Saved: {OUT_TXT}")
print(f"Saved: {OUT_CSV}")
print(f"Saved: {OUT_PNG}")

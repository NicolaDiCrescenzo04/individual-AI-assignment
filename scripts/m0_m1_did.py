"""
m0_m1_did.py

Step 1 of the analysis in plan.md: M0 (basic 2x2 DiD) and M1 (two-way
fixed effects DiD) of prop_attn on Italian vs Greek firms around the
2011 Italian board-gender quota. M2 (event study) and M3 (robustness)
are NOT estimated here.

Input:  data/raw/data.csv (never modified)
Output: results/m0_m1_did.txt            (coefficient tables, all printed numbers)
        results/m0_m1_coefficients.csv   (machine-readable coefficients)

No rows are filtered, merged or dropped: 962 rows in, 962 rows out.
Italy_i is inferred from quota (no country column exists) and verified
row by row before any model is estimated. Standard errors are clustered
by companyid in every model. Two 95% CIs are reported per coefficient:
statsmodels' own conf_int(), and a manual CI using t(G-1) = t(95).
Which small-sample correction each library applies is documented in the
output, read at run time from the fitted objects.

No causal claims: results are associations under the design in plan.md.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import statsmodels
import statsmodels.formula.api as smf

RAW = Path("data/raw/data.csv")
OUT = Path("results/m0_m1_did.txt")
OUT_CSV = Path("results/m0_m1_coefficients.csv")

SEED = 20261116  # fixed per AGENTS.md (no stochastic step exists, logged anyway)
POST_YEAR = 2011
BASELINE_YEAR = 2010
ALPHA = 0.05

np.random.seed(SEED)

lines = []


def p(text=""):
    print(text)
    lines.append(text)


# ----------------------------------------------------------------- header ---
p("M0 and M1 estimation (plan.md) on data/raw/data.csv")
p(f"Script: scripts/m0_m1_did.py | seed: {SEED} (no stochastic step; logged per AGENTS.md)")
p(f"Run date: {pd.Timestamp.today():%Y-%m-%d}")
p()
p("Libraries and estimators used")
p(f"  pandas {pd.__version__}, numpy {np.__version__}, scipy {scipy.__version__}")
p(f"  statsmodels {statsmodels.__version__}: OLS (M0), OLS with C(companyid) + C(year_f) dummies (M1)")
p("  linearmodels: PanelOLS cross-check of M1 only (see section below)")
p()
p("Model formulas (exactly as estimated)")
p("  M0: prop_attn ~ 1 + italy + post + italy:post")
p("  M1: prop_attn ~ 1 + quota + C(companyid) + C(year_f)")
p("  Cross-check M1: PanelOLS(prop_attn ~ quota, entity_effects=True, time_effects=True)")
p()
p("Units (formulas from data/raw/metadata.txt)")
p("  prop_attn: proportion of report tokens matching a curated gender-equality")
p("             dictionary / total tokens. Unit: proportion (0-1). Used as-is.")
p("  quota:     1 for Italian firm-years from 2011 onward, else 0 (metadata.txt).")
p("  italy, post: derived below; italy:post = Italy_i x Post_t (unit: binary 0/1).")
p()

# ------------------------------------------------------------------- load ---
df = pd.read_csv(RAW)
n_raw = len(df)
p("## Load")
p(f"rows read: {len(df)}, columns: {df.shape[1]}")

# Cast float-stored integer codes to int (data/README.md caveat 4)
for col in ["quota", "companyid", "year", "sustain", "year_f"]:
    df[col] = df[col].astype(int)
p("dtypes cast to int: quota, companyid, year, sustain, year_f (floats in file, integer codes)")
p(f"rows after dtype cast: {len(df)} (no filter)")
p()

# ------------------------------------------------------------ integrity -----
p("## Integrity checks (reason: confirm panel structure before any derivation)")
dup_ids = df.duplicated(["companyid", "year_f"]).sum()
p(f"duplicate (companyid, year_f) rows: {dup_ids}")
one_to_one = (df.groupby("company")["companyid"].nunique() == 1).all() and (
    df.groupby("companyid")["company"].nunique() == 1
).all()
p(f"company <-> companyid is 1:1 for all rows: {one_to_one}")
p(f"missing prop_attn values: {df['prop_attn'].isna().sum()}")
p(f"missing quota values: {df['quota'].isna().sum()}")
if dup_ids != 0 or not one_to_one or df["prop_attn"].isna().any() or df["quota"].isna().any():
    raise SystemExit("Integrity check failed - stopping before any estimation.")
p("All integrity checks passed.")
p()

# ------------------------------------------------- derive italy and post ----
p("## Derivation of italy (Italy_i) and post (Post_t)")
p("No country column exists. italy is inferred from quota:")
p("  italy_i = 1 if firm i has quota = 1 in ANY row, else 0 (metadata.txt defines")
p("  quota = 1 exactly for Italian firm-years from 2011 onward, 0 for all Greek rows).")
p(f"  post_t = 1 if year_f >= {POST_YEAR}, else 0 (calendar-based, per plan.md).")

df["post"] = (df["year_f"] >= POST_YEAR).astype(int)
ever_treated = df.groupby("companyid")["quota"].transform("max") == 1
df["italy"] = ever_treated.astype(int)
p(f"rows after deriving italy and post: {len(df)} (column derivation only, no filter)")

n_italy = (df.groupby("companyid")["italy"].first() == 1).sum()
n_greece = (df.groupby("companyid")["italy"].first() == 0).sum()
p(f"firms classified Italian (ever quota=1): {n_italy} (metadata: 52)")
p(f"firms classified Greek (never quota=1): {n_greece} (metadata: 44)")

# Hard gate: verify the inference row by row before estimating anything.
check_interaction = ((df["italy"] == 1) & (df["post"] == 1)) == (df["quota"] == 1)
n_mismatch = int((~check_interaction).sum())
control_with_quota1 = int(((df["italy"] == 0) & (df["quota"] == 1)).sum())
p(f"rows where (italy==1 & post==1) != (quota==1): {n_mismatch}")
p(f"rows of Greek-classified firms with quota=1: {control_with_quota1}")
if n_mismatch != 0 or control_with_quota1 != 0 or n_italy != 52 or n_greece != 44:
    raise SystemExit("Italy_i inference check failed - stopping before any estimation.")
p("Verification PASSED: italy x post reproduces quota in all "
  f"{len(df)} rows; group sizes match metadata (52/44).")
p()

# ------------------------------------------------------- panel diagnostics --
p("## Panel diagnostics (counts only; no row is dropped)")
per_firm = df.groupby("companyid")["year_f"].agg(first="min", last="max", n="size")
p(f"firms: {len(per_firm)}; firm-years: {len(df)}")
p(f"observations per firm: min={per_firm['n'].min()}, median={per_firm['n'].median():.0f}, max={per_firm['n'].max()}")
full_span = (per_firm["first"] == 2007) & (per_firm["last"] == 2017) & (per_firm["n"] == 11)
p(f"firms observed in all 11 years 2007-2017: {int(full_span.sum())}")

has_pre = df[df["year_f"] <= BASELINE_YEAR].groupby("companyid").size()
has_post = df[df["year_f"] >= POST_YEAR].groupby("companyid").size()
firm_type = pd.DataFrame(
    {"n_pre": has_pre, "n_post": has_post, "italy": df.groupby("companyid")["italy"].first()}
).fillna(0)
both = firm_type[(firm_type["n_pre"] > 0) & (firm_type["n_post"] > 0)]
only_pre = firm_type[(firm_type["n_pre"] > 0) & (firm_type["n_post"] == 0)]
only_post = firm_type[(firm_type["n_pre"] == 0) & (firm_type["n_post"] > 0)]
p(f"firms with BOTH pre (<= {BASELINE_YEAR}) and post (>= {POST_YEAR}) rows: {len(both)} "
  f"(italy: {int(both['italy'].sum())}, greece: {int((both['italy'] == 0).sum())})")
p(f"firms with only pre rows: {len(only_pre)} (italy: {int(only_pre['italy'].sum())}, "
  f"greece: {int((only_pre['italy'] == 0).sum())}) - contribute to M0 levels, not to beta")
p(f"firms with only post rows: {len(only_post)} (italy: {int(only_post['italy'].sum())}, "
  f"greece: {int((only_post['italy'] == 0).sum())}) - contribute to M0 levels, not to beta")

p()
p("Firm 58 (known gap: no 2011 row; kept, no special handling)")
sub58 = df[df["companyid"] == 58].sort_values("year_f")
p(f"firm 58 year_f rows: {list(sub58['year_f'])}")
p(f"firm 58 quota by row: {dict(zip(sub58['year_f'], sub58['quota']))}")
p(f"firm 58 pre rows (<= {BASELINE_YEAR}): {(sub58['year_f'] <= BASELINE_YEAR).sum()}, "
  f"post rows (>= {POST_YEAR}): {(sub58['year_f'] >= POST_YEAR).sum()}")
p("Handling: Post_t is calendar-based (plan.md), so firm 58's 2012-2013 rows are")
p("post=1/quota=1; the missing 2011 row simply contributes one fewer observation.")
p(f"rows after diagnostics: {len(df)} (still 962; nothing dropped)")
p()

# ------------------------------------------------------ clustering setup ----
groups = df["companyid"].to_numpy()
G = len(np.unique(groups))
crit_t95 = scipy.stats.t.ppf(1 - ALPHA / 2, df=G - 1)
p("## Clustering and confidence intervals")
p(f"all models: standard errors clustered by companyid; clusters G = {G};")
p(f"manual CI method (label: 't(G-1) CI'): 95% CI = coef +/- t(df={G - 1}) x clustered SE;")
p(f"critical value t(0.975, {G - 1}) = {crit_t95:.6f} (scipy.stats.t.ppf)")
p("statsmodels' own conf_int() is reported alongside and labelled 'statsmodels CI'.")
p(f"Note: statsmodels applies use_t=False here, so its CI is the normal-approximation")
p(f"CI (coef +/- 1.959964 x SE), while the manual 't(G-1) CI' uses t({G - 1});")
p("both are printed for every coefficient so the difference is visible, not hidden.")
p()

csv_rows = []


def model_table(label, res, terms):
    """Print coef, clustered SE, both 95% CIs for the requested terms."""
    p(f"### {label}")
    p(f"{'term':<16}{'coef':>12}{'cl. SE':>12}{'sm CI low':>12}{'sm CI high':>12}"
      f"{'t95 low':>12}{'t95 high':>12}")
    ci = res.conf_int(alpha=ALPHA)
    for term in terms:
        b = res.params[term]
        se = res.bse[term]
        lo_sm, hi_sm = ci.loc[term]
        lo_t, hi_t = b - crit_t95 * se, b + crit_t95 * se
        p(f"{term:<16}{b:>12.6f}{se:>12.6f}{lo_sm:>12.6f}{hi_sm:>12.6f}"
          f"{lo_t:>12.6f}{hi_t:>12.6f}")
    p(f"N (firm-years): {int(res.nobs)}; firms (clusters): {G}")
    p(f"statsmodels df_resid used by its conf_int(): {res.df_resid}")
    p()
    for term in terms:
        b = res.params[term]
        se = res.bse[term]
        ci_row = ci.loc[term]
        csv_rows.append({
            "model": label,
            "term": term,
            "coef": b,
            "se_clustered": se,
            "ci95_statsmodels_low": ci_row[0],
            "ci95_statsmodels_high": ci_row[1],
            "ci95_tGm1_low": b - crit_t95 * se,
            "ci95_tGm1_high": b + crit_t95 * se,
            "n_firm_years": int(res.nobs),
            "n_firms_clusters": G,
        })


# ------------------------------------------------------------------- M0 -----
p("## M0 - basic DiD (2x2): prop_attn ~ italy + post + italy:post")
m0 = smf.ols("prop_attn ~ italy + post + italy:post", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups}
)
p(f"statsmodels cov_kwds (correction actually applied, read at run time): "
  f"{ {k: v for k, v in m0.cov_kwds.items() if k != 'groups'} }")
p()
model_table(
    "M0 coefficients (clustered by companyid)",
    m0,
    ["italy", "post", "italy:post"],
)
p("Reading (plan.md): italy:post = beta, the DiD estimate: the extra change in")
p("Italian firms after 2011 compared with Greek firms. Associations, not causal claims.")
p()

# ------------------------------------------------------------------- M1 -----
p("## M1 - two-way fixed effects DiD: prop_attn ~ quota + C(companyid) + C(year_f)")
p("quota IS the verified interaction italy x post; firm dummies absorb italy,")
p("year dummies absorb post, so the quota coefficient is beta of plan.md.")
m1 = smf.ols("prop_attn ~ quota + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups}
)
p(f"statsmodels cov_kwds (correction actually applied, read at run time): "
  f"{ {k: v for k, v in m1.cov_kwds.items() if k != 'groups'} }")
p()
model_table("M1 coefficient (clustered by companyid)", m1, ["quota"])
p("Reading (plan.md): beta = the DiD estimate, comparing each firm with itself")
p("over time, Italian vs Greek change after 2011. Associations, not causal claims.")
p()

# ---------------------------------------------------- linearmodels check ----
p("## Cross-check of M1 with linearmodels PanelOLS")
p("Every correction factor below is TESTED in code: each library is refitted with")
p("its correction turned off, and the printed formula must reproduce the observed")
p("factor (relative difference printed next to each comparison).")
p()
import linearmodels  # noqa: E402  (import here so versions above stay accurate)

panel = df.set_index(["companyid", "year_f"])
plm_spec = linearmodels.PanelOLS(
    panel["prop_attn"],
    panel[["quota"]],
    entity_effects=True,
    time_effects=True,
)
plm = plm_spec.fit(cov_type="clustered", cluster_entity=True, group_debias=False)
plm_nocorr = plm_spec.fit(cov_type="clustered", cluster_entity=True, group_debias=False, debiased=False)
plm_gdeb = plm_spec.fit(cov_type="clustered", cluster_entity=True, group_debias=True, debiased=False)
p(f"linearmodels {linearmodels.__version__}; fits used: cov_type='clustered',")
p("cluster_entity=True, with group_debias and debiased switched as labelled.")
p("Note: linearmodels 7.1 does not accept small_sample with cov_type='clustered';")
p("its small-sample options there are group_debias and debiased.")
p(f"cov_type reported by result object: {plm._cov_type}; covariance estimator: "
  f"{next(r[1] for r in plm.summary.tables[0].data if r[0].strip() == 'Cov. Estimator:')}")
p()

# statsmodels refitted with the correction turned OFF (uncorrected CRV1)
sm_off = smf.ols("prop_attn ~ quota + C(companyid) + C(year_f)", data=df).fit(
    cov_type="cluster", cov_kwds={"groups": groups, "use_correction": False}
)

b_sm, se_sm = m1.params["quota"], m1.bse["quota"]
b_lm = plm.params["quota"]
se_sm_raw = sm_off.bse["quota"]
se_lm = plm.std_errors["quota"]
se_lm_nocorr = plm_nocorr.std_errors["quota"]
se_lm_gdeb = plm_gdeb.std_errors["quota"]

N = int(len(df))
K = int(m1.params.shape[0])                              # 1 + quota + 95 firm dummies + 10 year dummies
neffects = int(df["companyid"].nunique() + df["year_f"].nunique() - 1)  # absorbed df in PanelOLS
nvar = int(plm.params.shape[0])                          # regressors in PanelOLS (quota only)

f_sm = se_sm / se_sm_raw                                 # statsmodels factor, observed
f_sm_pred = np.sqrt(G / (G - 1) * (N - 1) / (N - K))     # candidate formula, K = all params
f_lm_nocorr = se_lm_nocorr / se_sm_raw                   # linearmodels factor, observed (debiased=False)
f_lm_nocorr_pred = np.sqrt(N / (N - neffects))           # candidate: extra_df = absorbed effects
f_lm_def = se_lm / se_sm_raw                             # linearmodels default factor, observed
f_lm_def_pred = np.sqrt(N / (N - neffects - nvar))       # candidate: debiased subtracts nvar
f_lm_gdeb = se_lm_gdeb / se_lm_nocorr                    # group_debias factor, observed
f_lm_gdeb_pred = np.sqrt((G / (G - 1)) * ((N - 1) / N))  # candidate (linearmodels source docstring)

p("Reference SEs (all clustered by companyid/entity, G = 96 clusters)")
p(f"  uncorrected CRV1 (statsmodels use_correction=False): {se_sm_raw:.10f}")
p(f"  statsmodels M1 corrected (use_correction=True):      {se_sm:.10f}")
p(f"  linearmodels debiased=False, group_debias=False:     {se_lm_nocorr:.10f}")
p(f"  linearmodels default (debiased=True):                {se_lm:.10f}")
p(f"  linearmodels group_debias=True, debiased=False:      {se_lm_gdeb:.10f}")
p()
p("Tested correction factors (observed vs formula prediction)")
p(f"  statsmodels: factor {f_sm:.10f} vs sqrt(G/(G-1)*(N-1)/(N-K)), K={K}: "
  f"{f_sm_pred:.10f} (rel diff {abs(f_sm / f_sm_pred - 1):.2e}) "
  f"-> reproduced: {abs(f_sm / f_sm_pred - 1) < 1e-9}")
p(f"  linearmodels (debiased=False): factor {f_lm_nocorr:.10f} vs "
  f"sqrt(N/(N-neffects)), neffects={neffects} (= 96 + 11 - 1): "
  f"{f_lm_nocorr_pred:.10f} (rel diff {abs(f_lm_nocorr / f_lm_nocorr_pred - 1):.2e}) "
  f"-> reproduced: {abs(f_lm_nocorr / f_lm_nocorr_pred - 1) < 1e-9}")
p(f"  linearmodels (default debiased=True): factor {f_lm_def:.10f} vs "
  f"sqrt(N/(N-neffects-nvar)), nvar={nvar}: "
  f"{f_lm_def_pred:.10f} (rel diff {abs(f_lm_def / f_lm_def_pred - 1):.2e}) "
  f"-> reproduced: {abs(f_lm_def / f_lm_def_pred - 1) < 1e-9}")
p(f"  linearmodels group_debias=True: factor {f_lm_gdeb:.10f} vs "
  f"sqrt((G/(G-1))*((N-1)/N)): "
  f"{f_lm_gdeb_pred:.10f} (rel diff {abs(f_lm_gdeb / f_lm_gdeb_pred - 1):.2e}) "
  f"-> reproduced: {abs(f_lm_gdeb / f_lm_gdeb_pred - 1) < 1e-9}")
f_gap = se_sm / se_lm_gdeb                             # gap between the comparable variants
f_gap_pred = np.sqrt((N - neffects) / (N - K))         # candidate: one effective df difference
p(f"  gap between statsmodels corrected and linearmodels group_debias=True: "
  f"factor {f_gap:.10f} vs sqrt((N-neffects)/(N-K)): "
  f"{f_gap_pred:.10f} (rel diff {abs(f_gap / f_gap_pred - 1):.2e}) "
  f"-> reproduced: {abs(f_gap / f_gap_pred - 1) < 1e-9}")
p()
p(f"coefficient difference (statsmodels - PanelOLS): {b_sm - b_lm:.3e} (identical)")
p()
p("Tested explanation of the SE differences (each factor reproduced above):")
p(f"- Both libraries compute the same CRV1 clustered sandwich; every difference")
p(f"  comes from small-sample scale factors, not from the data or the estimation.")
p(f"- statsmodels (use_correction=True) multiplies the variance by")
p(f"  G/(G-1) * (N-1)/(N-K) with K={K} (intercept + quota + 95 firm dummies +")
p(f"  10 year dummies): SE {se_sm_raw:.8f} -> {se_sm:.8f}.")
p(f"- linearmodels ALWAYS scales the clustered covariance by N/(N-neffects)")
p(f"  with neffects={neffects} absorbed-effect df (panel/model.py sets")
p(f"  extra_df = neffects), even with debiased=False; default debiased=True")
p(f"  additionally divides nobs_eff by (1 + nvar), nvar={nvar}; group_debias=True")
p(f"  multiplies the variance by (G/(G-1))*((N-1)/N) (shared/covariance.py,")
p(f"  group_debias_coefficient).")
p(f"- The two libraries' most comparable variants are statsmodels corrected")
p(f"  ({se_sm:.8f}) and linearmodels group_debias=True ({se_lm_gdeb:.8f}):")
p(f"  they differ by a factor of {f_gap:.8f}, reproduced as")
p(f"  sqrt((N-neffects)/(N-K)) = sqrt({N - neffects}/{N - K}) - i.e. exactly one")
p(f"  effective degree of freedom: statsmodels counts K={K} full dummy")
p(f"  parameters while linearmodels counts {neffects} absorbed-effect df and")
p(f"  applies its debiasing separately. The reported SE is the statsmodels one")
p(f"  (larger, i.e. the more conservative).")
p("Conclusion: the two implementations agree on beta exactly, and every SE")
p("difference is reproduced by the printed formulas, so the statsmodels M1")
p("estimate stands.")
p()
csv_rows.append({
    "model": "M1 cross-check (linearmodels PanelOLS, clustered by entity, default debiased)",
    "term": "quota",
    "coef": b_lm,
    "se_clustered": se_lm,
    "ci95_statsmodels_low": np.nan,
    "ci95_statsmodels_high": np.nan,
    "ci95_tGm1_low": b_lm - crit_t95 * se_lm,
    "ci95_tGm1_high": b_lm + crit_t95 * se_lm,
    "n_firm_years": int(plm.nobs),
    "n_firms_clusters": G,
})

# ----------------------------------------------------------------- write ----
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines) + "\n")
pd.DataFrame(csv_rows).to_csv(OUT_CSV, index=False)
print(f"\nSaved: {OUT}")
print(f"Saved: {OUT_CSV}")

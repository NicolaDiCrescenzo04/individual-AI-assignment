"""Shared loading/estimation helpers for the agent_run_deepseek analysis.

Independent of every other script in scripts/: reads only data/raw/data.csv,
writes only to results/agent_run_deepseek/.

Units (from data/raw/metadata.txt):
  prop_attn = (# dictionary tokens on gender-equality themes) / (total tokens in report)
  sustain   = 1 if sustainability/social-responsibility report, 0 if annual/financial report
  pct_rev_change = 100 * (Rev_t - Rev_{t-1}) / Rev_{t-1}      (not used in this analysis)
"""

import os
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data/raw/data.csv")
OUT = os.path.join(ROOT, "results/agent_run_deepseek")
SEED = 20261116  # fixed; no procedure in this run is stochastic, but the seed is set anyway

np.random.seed(SEED)
os.makedirs(OUT, exist_ok=True)


def load():
    """Load the raw file, infer country, build the DiD terms. No rows dropped."""
    df = pd.read_csv(DATA)
    n0, ncol0 = len(df), df.shape[1]

    # Country is not a column. metadata.txt says 52 Italian + 44 Greek firms and
    # that quota = 1 only for Italian firm-years from 2011 on. So: Italy = firm
    # with at least one quota == 1. Checked in 00_descriptives.py.
    df["italy"] = df.groupby("companyid")["quota"].transform("max").astype(int)
    df["post"] = (df["year_f"] >= 2011).astype(int)          # plan: Post_t = 1[year_f >= 2011]
    df["post2012"] = (df["year_f"] >= 2012).astype(int)      # alternative post period
    df["did"] = df["italy"] * df["post"]
    df["did2012"] = df["italy"] * df["post2012"]
    df["did_quota"] = df["italy"] * df["quota"]              # uses the firm-specific quota dates
    df["sustain"] = df["sustain"].astype(int)
    df["companyid"] = df["companyid"].astype(int)
    df["year_f"] = df["year_f"].astype(int)
    df["year"] = df["year"].astype(int)
    df["quota"] = df["quota"].astype(int)
    df.attrs["n_cols_raw"] = ncol0

    # cfg row so the log is self-describing
    with open(os.path.join(OUT, "run_log.txt"), "a") as fh:
        fh.write(
            f"load(): rows in={n0}, rows out={len(df)}, dropped=0 "
            f"(no filter applied); italy firms={df.loc[df.italy == 1, 'companyid'].nunique()}, "
            f"greece firms={df.loc[df.italy == 0, 'companyid'].nunique()}\n"
        )
    return df


def _k(model):
    return int(round(model.nobs - model.df_resid))


def fit(formula, df, cluster="companyid"):
    """OLS (dummies written explicitly in `formula`), cluster-robust by companyid.

    Returns a dict with the two standard conventions used in this literature:
      cr1 : V * G/(G-1) * (N-1)/(N-k)      (Stata vce(cluster) default; used for the main CI)
      cr0 : V (no small-sample factor)     (asymptotic; CI with the normal)
    Both use the same clustered sandwich V before correction.
    """
    d = df.dropna(subset=[cluster])
    model = smf.ols(formula, data=d).fit()
    G = d[cluster].nunique()
    N = int(model.nobs)
    k = _k(model)

    r0 = model.get_robustcov_results(cov_type="cluster", groups=d[cluster],
                                     use_correction=False)
    V0 = np.asarray(r0.cov_params())
    r1 = model.get_robustcov_results(cov_type="cluster", groups=d[cluster],
                                     use_correction=True)
    V1 = np.asarray(r1.cov_params())

    b = pd.Series(np.asarray(model.params), index=model.params.index)
    V0 = pd.DataFrame(V0, index=b.index, columns=b.index)
    V1 = pd.DataFrame(V1, index=b.index, columns=b.index)

    # verify that the "correction on" path is exactly CR1, so the label is not a guess
    f = G / (G - 1) * (N - 1) / (N - k)
    ratio = float(np.median(np.diag(V1) / np.diag(V0)))
    assert abs(ratio / f - 1) < 1e-8, (ratio, f)

    return dict(model=model, b=b, V0=V0, V1=V1, G=G, N=N, k=k, f=f,
                formula=formula, data=d)


def row(fitres, term, label=""):
    """One tidy coefficient row under both conventions."""
    b, V0, V1, G = fitres["b"], fitres["V0"], fitres["V1"], fitres["G"]
    est = float(b[term])
    se1 = float(np.sqrt(V1.loc[term, term]))
    se0 = float(np.sqrt(V0.loc[term, term]))
    t = est / se1
    p1 = float(2 * stats.t.sf(abs(t), G - 1))
    z = est / se0
    p0 = float(2 * stats.norm.sf(abs(z)))
    tc = float(stats.t.ppf(0.975, G - 1))
    zc = float(stats.norm.ppf(0.975))
    return {
        "model": label,
        "term": term,
        "coef": est,
        "se_cr1": se1,
        "ci_lo_cr1": est - tc * se1,
        "ci_hi_cr1": est + tc * se1,
        "p_cr1_tG1": p1,
        "se_cr0": se0,
        "ci_lo_cr0": est - zc * se0,
        "ci_hi_cr0": est + zc * se0,
        "p_cr0_normal": p0,
        "N": fitres["N"],
        "clusters": G,
        "k_params": fitres["k"],
        "ss_factor": fitres["f"],
        "formula": fitres["formula"],
    }


def wald(fitres, terms, label=""):
    """Cluster-robust Wald F test of 'all coefficients in terms are zero' (CR1, df=(q, G-1))."""
    b, V, G = fitres["b"], fitres["V1"], fitres["G"]
    idx = [list(b.index).index(t) for t in terms]
    bb = b.iloc[idx].to_numpy()
    VV = V.iloc[idx, idx].to_numpy()
    q = len(idx)
    stat = float(bb @ np.linalg.solve(VV, bb) / q)
    p = float(stats.f.sf(stat, q, G - 1))
    return {"test": label, "terms": ";".join(terms), "F": stat, "df1": q,
            "df2": G - 1, "p": p, "q": q}


def fmt_row(r):
    return (
        f"{r['model']:<34} {r['term']:<26} b={r['coef']:+.5f}  "
        f"se(CR1)={r['se_cr1']:.5f}  95%CI[{r['ci_lo_cr1']:+.5f},{r['ci_hi_cr1']:+.5f}]  "
        f"p={r['p_cr1_tG1']:.3f}  | se(CR0)={r['se_cr0']:.5f} p={r['p_cr0_normal']:.3f}  "
        f"N={r['N']} G={r['clusters']}"
    )


def save(rows, name, notes=""):
    t = pd.DataFrame(rows)
    path = os.path.join(OUT, name)
    t.to_csv(path, index=False, float_format="%.10g")
    with open(path.replace(".csv", ".txt"), "w") as fh:
        fh.write(notes + "\n\n")
        fh.write("Columns: coef; se_cr1 = cluster SE with small-sample factor "
                 "G/(G-1)*(N-1)/(N-k), t(G-1) inference (main); "
                 "se_cr0 = same sandwich without that factor, normal inference (sensitivity).\n\n")
        for r in rows:
            fh.write(fmt_row(r) + "\n")
    return t

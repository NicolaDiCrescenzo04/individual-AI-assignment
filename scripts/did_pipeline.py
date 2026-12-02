"""
did_pipeline.py

Config-driven difference-in-differences pipeline.  Every dataset-specific
name comes from the JSON config; this file contains no dataset column name.

Usage:
    uv run python scripts/did_pipeline.py --config config/original.json

The pipeline follows plan_template.md.
It writes results/generic/<config-stem>/report.txt, coefficients.csv,
tests.csv, m2_event_study.png and config_used.json.

No LLM/model API is called: "model" below means a statistical regression.
No causal claims are generated.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import scipy.stats
import statsmodels
import statsmodels.formula.api as smf

REPO_ROOT = Path(__file__).resolve().parents[1]
SEED = 20261116
ALPHA = 0.05
Z = float(scipy.stats.norm.ppf(1 - ALPHA / 2))

LOG: list[str] = []
COEF_ROWS: list[dict] = []
TEST_ROWS: list[dict] = []
MODEL_RESULTS: dict[str, dict] = {}
OUTCOME_UNIT = "not specified"


class PipelineError(Exception):
    """A hard error: report is written, no coefficient files, exit code 2."""


def p(text: str = "") -> None:
    print(text)
    LOG.append(text)


def log_rows(before: int, after: int, step: str, reason: str) -> None:
    p(f"[rows] {before} -> {after} | {step} | {reason}")


def rel_to_repo(path) -> str:
    """Print/store a path relative to the repo root; never an absolute path."""
    resolved = Path(path).resolve()
    try:
        return str(resolved.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def fmt_value(value) -> str:
    if isinstance(value, (bool, np.bool_)):
        return "True" if bool(value) else "False"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.17g}"
    return str(value)


def add_test(check: str, value, model: str = "", detail: str = "") -> None:
    TEST_ROWS.append(
        {
            "config": CURRENT_STEM,
            "check": check,
            "model": model,
            "value": fmt_value(value),
            "detail": detail,
        }
    )


# --------------------------------------------------------------------- config
def load_config(path: Path) -> dict:
    try:
        cfg = json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001
        raise PipelineError(f"cannot read config {path}: {exc}") from exc
    if not isinstance(cfg, dict):
        raise PipelineError("config must be a JSON object")

    required = [
        "data_path",
        "unit_col",
        "time_col",
        "outcome_col",
        "treated",
        "treatment_start",
        "reference_year",
        "cluster_col",
        "controls",
        "notes",
    ]
    allowed = set(required) | {"outcome_unit"}
    unknown = sorted(set(cfg) - allowed)
    if unknown:
        raise PipelineError(f"unknown config keys: {unknown}")
    missing = [k for k in required if k not in cfg]
    if missing:
        raise PipelineError(f"missing required config keys: {missing}")

    for key in ["data_path", "unit_col", "time_col", "outcome_col", "notes"]:
        if not isinstance(cfg[key], str) or not cfg[key]:
            raise PipelineError(f"{key} must be a non-empty string")
    for key in ["treatment_start", "reference_year"]:
        if isinstance(cfg[key], bool) or not isinstance(cfg[key], int):
            raise PipelineError(f"{key} must be an integer")
    if cfg["cluster_col"] is not None and (
        not isinstance(cfg["cluster_col"], str) or not cfg["cluster_col"]
    ):
        raise PipelineError("cluster_col must be a non-empty string or null")
    if not isinstance(cfg["controls"], list) or not all(
        isinstance(c, str) and c for c in cfg["controls"]
    ):
        raise PipelineError("controls must be a list of non-empty strings")
    if "outcome_unit" in cfg and not isinstance(cfg["outcome_unit"], str):
        raise PipelineError("outcome_unit must be a string")

    treated = cfg["treated"]
    if not isinstance(treated, dict):
        raise PipelineError("treated must be an object")
    forms = [k for k in ("column", "from_indicator", "units") if k in treated]
    if len(forms) != 1:
        raise PipelineError(
            "treated must contain exactly one of column, from_indicator, units"
        )
    form = forms[0]
    allowed_treated = {form, "expected_counts"}
    if form == "column":
        allowed_treated.add("value")
    extra = sorted(set(treated) - allowed_treated)
    if extra:
        raise PipelineError(f"unknown keys in treated: {extra}")

    if form == "column":
        if "value" not in treated:
            raise PipelineError("treated.column requires treated.value")
        if not isinstance(treated["column"], str) or not treated["column"]:
            raise PipelineError("treated.column must be a non-empty string")
    elif form == "from_indicator":
        if not isinstance(treated["from_indicator"], str) or not treated[
            "from_indicator"
        ]:
            raise PipelineError("treated.from_indicator must be a non-empty string")
    else:
        units = treated["units"]
        if not isinstance(units, list) or not units:
            raise PipelineError("treated.units must be a non-empty list")
        if not all(
            isinstance(u, (int, str, float)) and not isinstance(u, bool) for u in units
        ):
            raise PipelineError("treated.units must contain scalar identifiers")
        if len(set(map(str, units))) != len(units):
            raise PipelineError("treated.units contains duplicates")

    if "expected_counts" in treated:
        ec = treated["expected_counts"]
        if not isinstance(ec, dict) or set(ec) != {"treated", "control"}:
            raise PipelineError(
                "treated.expected_counts must have exactly treated and control"
            )
        for key in ("treated", "control"):
            if (
                isinstance(ec[key], bool)
                or not isinstance(ec[key], int)
                or ec[key] < 0
            ):
                raise PipelineError(
                    "treated.expected_counts values must be non-negative integers"
                )
    return cfg


# --------------------------------------------------------------------- helpers
def term_type(term: str, controls: list[str]) -> str:
    if term == "Intercept":
        return "other"
    if term.startswith("C(unit)") or term.startswith("C(time)"):
        return "fe"
    if term.startswith("ctrl_"):
        return "control"
    if term in {
        "treated",
        "post",
        "treated:post",
        "treated_post",
        "treated:year_c",
    } or term.startswith("ev_"):
        return "key"
    return "other"


def term_label(term: str, controls: list[str]) -> str:
    if term.startswith("ctrl_"):
        j = int(term.split("_")[1]) - 1
        return controls[j]
    return term


def event_year(term: str):
    if term.startswith("ev_"):
        try:
            return int(term.split("_")[1])
        except ValueError:
            return None
    return None


def estimate(
    label: str,
    formula: str,
    translated: str,
    data: pd.DataFrame,
    sample_label: str,
    controls: list[str],
) -> "smf.ols":
    groups = data["cluster"].to_numpy()
    res = smf.ols(formula, data=data).fit(
        cov_type="cluster", cov_kwds={"groups": groups}
    )
    X = np.asarray(res.model.exog)
    K = int(X.shape[1])
    N = int(res.nobs)
    G = int(len(np.unique(groups)))
    rank = int(np.linalg.matrix_rank(X))

    p(f"### {label}")
    p(f"Internal formula: {formula}")
    p(f"Translated formula: {translated}")
    p(f"Outcome unit: {OUTCOME_UNIT}")
    p(f"Sample: {sample_label}")
    p(f"N = {N}; G = {G}; K = {K}; design rank = {rank} of {K}")
    p(
        "cov_kwds (runtime): "
        f"{ {k: v for k, v in res.cov_kwds.items() if k != 'groups'} }"
    )

    if G < 2:
        raise PipelineError(f"{label}: fewer than 2 clusters (G={G})")
    if N <= K:
        raise PipelineError(f"{label}: N={N} <= K={K}")
    if rank != K:
        bad = []
        for j, name in enumerate(res.model.exog_names):
            if int(np.linalg.matrix_rank(np.delete(X, j, axis=1))) == rank:
                bad.append(name)
        raise PipelineError(
            f"{label}: rank-deficient design (rank {rank} of {K}); "
            f"collinear terms: {bad}"
        )

    # The small-sample correction is verified, not asserted.
    res_nc = smf.ols(formula, data=data).fit(
        cov_type="cluster",
        cov_kwds={"groups": groups, "use_correction": False},
    )
    factor = float(np.sqrt(G / (G - 1) * (N - 1) / (N - K)))
    ratio = res.bse.to_numpy() / res_nc.bse.to_numpy()
    rel = float(np.nanmax(np.abs(ratio / factor - 1)))
    p(
        f"Correction factor: {factor:.10f} = sqrt(G/(G-1)*(N-1)/(N-K)); "
        f"max relative difference {rel:.2e}; {'PASS' if rel < 1e-9 else 'FAIL'}"
    )
    if not (rel < 1e-9):
        raise PipelineError(
            f"{label}: clustered correction verification failed "
            f"(relative difference {rel:.2e})"
        )

    # statsmodels' conf_int() must be the normal convention (use_t=False).
    b = res.params.to_numpy()
    se = res.bse.to_numpy()
    ci_norm = np.column_stack([b - Z * se, b + Z * se])
    ci_sm = res.conf_int(alpha=ALPHA).to_numpy()
    max_ci = float(np.max(np.abs(ci_sm - ci_norm)))
    p(
        "conf_int() matches b +/- 1.959964*SE: "
        f"max |difference| {max_ci:.2e}; "
        f"{'PASS' if max_ci < 1e-10 else 'FAIL'}"
    )
    if max_ci >= 1e-10:
        raise PipelineError(
            f"{label}: statsmodels conf_int() is not the normal convention"
        )

    tstat = b / se
    p_norm = 2 * scipy.stats.norm.sf(np.abs(tstat))
    p_t = 2 * scipy.stats.t.sf(np.abs(tstat), G - 1)
    crit = float(scipy.stats.t.ppf(1 - ALPHA / 2, G - 1))

    n_units = int(data["unit"].nunique())
    n_treated_units = int(data.loc[data["treated"] == 1, "unit"].nunique())
    n_control_units = int(data.loc[data["treated"] == 0, "unit"].nunique())
    df_resid_inference = getattr(res, "df_resid_inference", None)

    for i, term in enumerate(res.params.index):
        coef = float(b[i])
        se_i = float(se[i])
        t_i = float(tstat[i])
        COEF_ROWS.append(
            {
                "config": CURRENT_STEM,
                "model": label,
                "sample": sample_label,
                "term": term,
                "term_label": term_label(term, controls),
                "term_type": term_type(term, controls),
                "event_year": event_year(term),
                "coef": coef,
                "se_cluster": se_i,
                "t_stat": t_i,
                "p_normal": float(p_norm[i]),
                "p_tGm1": float(p_t[i]),
                "ci95_normal_low": coef - Z * se_i,
                "ci95_normal_high": coef + Z * se_i,
                "ci95_tGm1_low": coef - crit * se_i,
                "ci95_tGm1_high": coef + crit * se_i,
                "n_obs": N,
                "n_clusters": G,
                "n_units": n_units,
                "n_treated_units": n_treated_units,
                "n_control_units": n_control_units,
                "k_params": K,
                "df_resid": float(res.df_resid),
                "df_resid_inference": df_resid_inference,
            }
        )

    MODEL_RESULTS[label] = {
        "res": res,
        "formula": formula,
        "N": N,
        "G": G,
        "K": K,
        "crit": crit,
        "sample": sample_label,
    }
    add_test("rank_full", True, label, f"rank {rank} of {K}")
    add_test("correction_verified", True, label, f"factor {factor:.17g}; rel diff {rel:.2e}")
    add_test("normal_ci_verified", True, label, f"max |diff| {max_ci:.2e}")
    add_test("n_obs", N, label)
    add_test("n_clusters", G, label)

    table = pd.DataFrame(
        [r for r in COEF_ROWS if r["model"] == label and r["term_type"] != "fe"]
    )
    if not table.empty:
        p(
            table[
                [
                    "term",
                    "coef",
                    "se_cluster",
                    "t_stat",
                    "p_normal",
                    "p_tGm1",
                    "ci95_normal_low",
                    "ci95_normal_high",
                    "ci95_tGm1_low",
                    "ci95_tGm1_high",
                ]
            ].to_string(index=False, float_format=lambda x: f"{x:.6f}")
        )
    p()
    return res


def joint_pre_test(res, pre_terms: list[str], G: int) -> dict:
    idx = list(res.params.index)
    q = len(pre_terms)
    R = np.zeros((q, len(idx)))
    for i, term in enumerate(pre_terms):
        R[i, idx.index(term)] = 1
    b = res.params.to_numpy()
    V = res.cov_params().to_numpy()
    Rb = R @ b
    W = float(Rb @ np.linalg.solve(R @ V @ R.T, Rb))
    p_chi2 = float(scipy.stats.chi2.sf(W, q))
    F = W / q
    N = int(res.nobs)
    K = int(res.params.shape[0])
    p_G = float(scipy.stats.f.sf(F, q, G - 1))
    p_N = float(scipy.stats.f.sf(F, q, N - K))
    wt = res.wald_test(R, use_f=True)
    sm_F = float(wt.statistic)
    sm_p = float(wt.pvalue)
    sm_df = int(wt.df_denom)
    match_G = abs(sm_p - p_G) < 1e-9
    match_N = abs(sm_p - p_N) < 1e-9
    if not (match_G or match_N):
        raise PipelineError(
            "statsmodels wald_test matches neither F(q, G-1) nor F(q, N-K): "
            f"p={sm_p:.17g}, F(q,G-1) p={p_G:.17g}, F(q,N-K) p={p_N:.17g}"
        )
    convention = "F(q, G-1)" if match_G else "F(q, N-K)"
    p("### Joint pre-treatment Wald test (M2 pre coefficients = 0)")
    p(f"Restrictions: {', '.join(t + ' = 0' for t in pre_terms)}")
    p(f"q = {q}; W = {W:.10f}; chi2(q) p = {p_chi2:.10f}")
    p(f"F = W/q = {F:.10f}")
    p(f"  p under F(q, G-1) = F({q}, {G - 1}): {p_G:.10f} (primary, matches t(G-1) CIs)")
    p(f"  p under F(q, N-K) = F({q}, {N - K}): {p_N:.10f}")
    p(
        f"  statsmodels wald_test(use_f=True): F = {sm_F:.10f}, p = {sm_p:.10f}, "
        f"df_denom = {sm_df} -> matches {convention}"
    )
    p()
    add_test("joint_pre_q", q, "M2")
    add_test("joint_pre_chi2", W, "M2")
    add_test("joint_pre_p_chi2", p_chi2, "M2")
    add_test("joint_pre_F", F, "M2")
    add_test("joint_pre_p_F_Gm1", p_G, "M2")
    add_test("joint_pre_p_F_NmK", p_N, "M2")
    add_test("joint_pre_statsmodels_convention", convention, "M2")
    return {
        "q": q,
        "W": W,
        "p_chi2": p_chi2,
        "F": F,
        "p_G": p_G,
        "p_N": p_N,
        "convention": convention,
    }


def drift_check(res, pre_terms: list[str], reference_year: int) -> tuple[bool, list]:
    if len(pre_terms) < 2:
        return False, []
    order = sorted(
        pre_terms,
        key=lambda t: abs(int(t.split("_")[1]) - reference_year),
        reverse=True,
    )
    vals = [float(res.params[t]) for t in order]
    same_sign = all(v > 0 for v in vals) or all(v < 0 for v in vals)
    growing = all(abs(vals[i]) < abs(vals[i + 1]) for i in range(len(vals) - 1))
    flag = bool(same_sign and growing)
    p("### Drift warning (mechanical plan.md §6 criterion)")
    p(
        "Order: decreasing |year - reference_year| (approaching the reference year). "
        "Flag requires >= 2 coefficients, all strictly the same sign, and |beta| "
        "strictly increasing along this order; zeros break it."
    )
    for term, val in zip(order, vals):
        p(f"  {term}: beta = {val:+.6f}")
    p(
        f"  same sign: {same_sign}; |beta| strictly increasing: {growing}; "
        f"criterion triggered: {flag}"
    )
    p("  This is a warning, not proof. Associations, not causal claims.")
    p()
    add_test("drift_flag", flag, "M2", "; ".join(f"{t}={v:+.6f}" for t, v in zip(order, vals)))
    return flag, list(zip(order, vals))


def ci_excludes_zero(res, term: str, crit: float) -> tuple[bool, bool]:
    b = float(res.params[term])
    se = float(res.bse[term])
    normal = (b - Z * se) * (b + Z * se) > 0
    tci = (b - crit * se) * (b + crit * se) > 0
    return bool(normal), bool(tci)


# --------------------------------------------------------------------- pipeline
def run(cfg: dict, cfg_path: Path, outdir: Path) -> None:
    global OUTCOME_UNIT
    OUTCOME_UNIT = cfg.get("outcome_unit", "not specified")
    data_path = (REPO_ROOT / cfg["data_path"]).resolve()
    if not data_path.exists():
        raise PipelineError(f"data_path does not exist: {data_path}")
    sha = hashlib.sha256(data_path.read_bytes()).hexdigest()
    p(f"Data sha256: {sha}")
    p()

    p("## Config (resolved, exactly as used)")
    p(json.dumps(cfg, indent=2))
    p()
    p(f"## Data\n{cfg['data_path']} (sha256 {sha})")
    p()

    unit = cfg["unit_col"]
    time = cfg["time_col"]
    outcome = cfg["outcome_col"]
    cluster = cfg["cluster_col"] or unit
    start = cfg["treatment_start"]
    ref = cfg["reference_year"]
    controls = list(cfg["controls"])
    treated = cfg["treated"]
    log_rows(0, 0, "config", "schema validated; no data loaded yet")

    # ------------------------------------------------------------- load
    df = pd.read_csv(data_path)
    n_loaded = len(df)
    log_rows(0, n_loaded, "load", f"read_csv {cfg['data_path']}; {df.shape[1]} columns")

    needed = [unit, time, outcome] + controls + [cluster]
    if "column" in treated:
        needed.append(treated["column"])
    elif "from_indicator" in treated:
        needed.append(treated["from_indicator"])
    missing_cols = [c for c in dict.fromkeys(needed) if c not in df.columns]
    if missing_cols:
        raise PipelineError(f"missing columns in data: {missing_cols}")

    # ------------------------------------------------------------- cast
    cast_cols = [unit, time, cluster]
    if "column" in treated:
        cast_cols.append(treated["column"])
    elif "from_indicator" in treated:
        cast_cols.append(treated["from_indicator"])
    p("## Cast")
    for col in dict.fromkeys(cast_cols):
        old = str(df[col].dtype)
        if pd.api.types.is_numeric_dtype(df[col]) and df[col].notna().all():
            vals = df[col].to_numpy()
            if np.all(np.equal(np.mod(vals, 1), 0)):
                df[col] = df[col].astype("int64")
        p(f"  {col}: {old} -> {df[col].dtype}")
    log_rows(len(df), len(df), "cast", "integer codes cast where integral; no rows dropped")
    if not pd.api.types.is_integer_dtype(df[time]):
        raise PipelineError(f"time_col {time} must be integer-valued")

    # ------------------------------------------------------------- duplicates
    dup = df.duplicated([unit, time], keep=False)
    n_dup = int(dup.sum())
    if n_dup:
        raise PipelineError(
            f"{n_dup} duplicate (unit, time) rows; examples:\n"
            f"{df.loc[dup].head(5).to_string()}"
        )
    log_rows(len(df), len(df), "duplicates", "0 duplicate (unit, time) pairs")

    # ------------------------------------------------------------- derive
    if ("column" in treated and treated["column"] == outcome) or (
        "from_indicator" in treated and treated["from_indicator"] == outcome
    ):
        raise PipelineError("treated source must not be the outcome column")
    df["post"] = (df[time] >= start).astype(int)
    if "from_indicator" in treated:
        ind = treated["from_indicator"]
        vals = set(df[ind].dropna().unique().tolist())
        if not vals <= {0, 1}:
            raise PipelineError(f"indicator {ind} must be binary 0/1; found {sorted(vals)}")
        ever = df.groupby(unit)[ind].transform("max")
        df["treated"] = (ever == 1).astype(int)
    elif "column" in treated:
        col = treated["column"]
        val = treated["value"]
        nun = df.groupby(unit)[col].nunique(dropna=False)
        bad = nun[nun > 1]
        if len(bad):
            raise PipelineError(
                f"treated.column {col} varies within unit for {len(bad)} units: "
                f"{list(bad.index[:5])}"
            )
        df["treated"] = (df[col] == val).astype(int)
    else:
        units = treated["units"]
        present = set(df[unit].unique().tolist())
        missing_units = [u for u in units if u not in present]
        if missing_units:
            raise PipelineError(
                f"treated.units not found in data: {missing_units[:5]}"
            )
        df["treated"] = df[unit].isin(units).astype(int)
    log_rows(len(df), len(df), "derive", "treated and post derived; no rows dropped")

    unit_tab = df.groupby(unit)["treated"].first()
    n_t = int((unit_tab == 1).sum())
    n_c = int((unit_tab == 0).sum())
    p("## Treated definition")
    if "from_indicator" in treated:
        p(f"Source: from_indicator {treated['from_indicator']}")
        p(f"Rule: D_i=1 if unit i has {treated['from_indicator']}==1 in any row")
    elif "column" in treated:
        p(f"Source: column {treated['column']} == {treated['value']!r}")
        p("Rule: D_i=1 if the unit's constant value equals the configured value")
    else:
        p(f"Source: explicit units list ({len(treated['units'])} ids)")
    p(f"Treated units: {n_t}; control units: {n_c}")
    if n_t == 0 or n_c == 0:
        raise PipelineError("one of the two groups is empty")
    if "expected_counts" in treated:
        ec = treated["expected_counts"]
        ok = n_t == ec["treated"] and n_c == ec["control"]
        p(
            f"Expected counts: {ec['treated']} treated / {ec['control']} control: "
            f"{'PASS' if ok else 'FAIL'}"
        )
        if not ok:
            raise PipelineError(
                f"group counts differ from expected: treated {n_t} vs {ec['treated']}, "
                f"control {n_c} vs {ec['control']}"
            )
    add_test("treated_units", n_t)
    add_test("control_units", n_c)

    if "from_indicator" in treated:
        ind = treated["from_indicator"]
        lhs = (df["treated"] == 1) & (df["post"] == 1)
        rhs = df[ind] == 1
        mism = int((lhs != rhs).sum())
        p(
            f"Indicator identity (D & post) == {ind} on every row: "
            f"{'PASS' if mism == 0 else 'FAIL'} ({mism} mismatches)"
        )
        p("Confusion table (rows: treated, post; columns: indicator):")
        p(pd.crosstab([df["treated"], df["post"]], df[ind], dropna=False).to_string())
        if mism:
            raise PipelineError(f"indicator identity failed on {mism} rows")
        add_test("indicator_identity_mismatches", mism)

        first1 = df[df[ind] == 1].groupby(unit)[time].min()
        late = first1[first1 > start]
        p(
            f"Units whose first {ind}==1 is later than treatment_start {start}: "
            f"{len(late)}"
        )
        for u, f1 in late.items():
            observed = set(df.loc[df[unit] == u, time].tolist())
            gap_years = [y for y in range(start, int(f1)) if y not in observed]
            status = (
                f"panel gap (missing {gap_years})"
                if gap_years
                else "different adoption date (no gap)"
            )
            p(f"  unit {u}: first {ind}==1 at {int(f1)}; {status}")
    p()

    # ------------------------------------------------------------- missing audit
    p("## Missing-value audit")
    required_cols = [unit, time, cluster]
    if "from_indicator" in treated:
        required_cols.append(treated["from_indicator"])
    elif "column" in treated:
        required_cols.append(treated["column"])
    for col in dict.fromkeys(required_cols):
        nm = int(df[col].isna().sum())
        p(f"  {col}: {nm} missing")
        if nm:
            raise PipelineError(f"missing values in required column {col}")

    p(
        "  all columns missing counts: "
        + ", ".join(f"{c}={int(df[c].isna().sum())}" for c in df.columns)
    )
    check_cols = [outcome] + controls
    miss = df[check_cols].isna().sum()
    p(
        "  outcome/controls missing counts: "
        + ", ".join(f"{c}={int(miss[c])}" for c in check_cols)
    )
    before = len(df)
    units_before = int(df[unit].nunique())
    G_before = int(df[cluster].nunique())
    if int(miss.sum()) > 0:
        keep = ~df[check_cols].isna().any(axis=1)
        df = df.loc[keep].copy()
        after = len(df)
        units_after = int(df[unit].nunique())
        log_rows(
            before,
            after,
            "missing audit",
            "listwise deletion of rows missing the outcome or a control; "
            f"N {before}->{after}, G {G_before}->{int(df[cluster].nunique())}, "
            f"units {units_before}->{units_after} "
            f"(lost {units_before - units_after})",
        )
    else:
        log_rows(before, before, "missing audit", "no missing outcome/control values; no rows dropped")

    # ------------------------------------------------------------- internal frame
    p("## Internal analysis frame")
    dfa = pd.DataFrame(
        {
            "Y": df[outcome].astype(float),
            "unit": df[unit],
            "time": df[time],
            "cluster": df[cluster],
            "treated": df["treated"].astype(int),
            "post": df["post"].astype(int),
        }
    )
    dfa["treated_post"] = dfa["treated"] * dfa["post"]
    dfa["year_c"] = dfa["time"] - ref
    years = sorted(int(y) for y in dfa["time"].unique().tolist())
    event_years_all = [y for y in years if y != ref]
    for y in event_years_all:
        dfa[f"ev_{y}"] = ((dfa["treated"] == 1) & (dfa["time"] == y)).astype(int)
    for j, col in enumerate(controls, 1):
        dfa[f"ctrl_{j}"] = df[col].astype(float)
    log_rows(len(df), len(dfa), "internal frame", "safe internal names built; no rows dropped")
    p()

    # ------------------------------------------------------------- identification gates
    p("## Group x period table (rows)")
    p(pd.crosstab(dfa["treated"], dfa["post"], margins=True, margins_name="total").to_string())
    cells = {
        "treated-pre": int(((dfa["treated"] == 1) & (dfa["post"] == 0)).sum()),
        "treated-post": int(((dfa["treated"] == 1) & (dfa["post"] == 1)).sum()),
        "control-pre": int(((dfa["treated"] == 0) & (dfa["post"] == 0)).sum()),
        "control-post": int(((dfa["treated"] == 0) & (dfa["post"] == 1)).sum()),
    }
    for cell, count in cells.items():
        if count == 0:
            raise PipelineError(f"empty group-period cell: {cell}")
    both = dfa[dfa["treated"] == 1].groupby("unit")["post"].nunique()
    n_both = int((both == 2).sum())
    p(f"Treated units observed in both periods: {n_both}")
    if n_both == 0:
        raise PipelineError(
            "no treated unit is observed in both periods; treated_post is absorbed "
            "by the unit fixed effects"
        )
    G = int(dfa["cluster"].nunique())
    p(f"Clusters (G): {G}")
    if G < 2:
        raise PipelineError("fewer than 2 clusters")
    log_rows(len(dfa), len(dfa), "identification gates", "group-period cells, both-period treated units, G >= 2")
    p()

    # ------------------------------------------------------------- time gates
    p("## Time gates")
    pre_years = [y for y in years if y < start]
    post_years = [y for y in years if y >= start]
    p(f"Time range: {min(years)}..{max(years)}")
    p(
        f"Pre years (< {start}): {pre_years} "
        f"({int((dfa['time'] < start).sum())} rows, "
        f"{dfa.loc[dfa['time'] < start, 'unit'].nunique()} units)"
    )
    p(
        f"Post years (>= {start}): {post_years} "
        f"({int((dfa['time'] >= start).sum())} rows, "
        f"{dfa.loc[dfa['time'] >= start, 'unit'].nunique()} units)"
    )
    if not pre_years:
        raise PipelineError("no pre-treatment rows")
    if not post_years:
        raise PipelineError("no post-treatment rows")
    if ref not in years:
        raise PipelineError(f"reference_year {ref} is not observed in the data")
    if not ref < start:
        raise PipelineError(
            f"reference_year {ref} must be < treatment_start {start}"
        )
    log_rows(len(dfa), len(dfa), "time gates", "pre/post present; reference year observed and pre-treatment")
    p()

    # ------------------------------------------------------------- models
    p("## Models")
    p(
        "All models use statsmodels OLS with cov_type='cluster' and "
        "cov_kwds={'groups': cluster}: CRV1 with use_correction=True, use_t=False."
    )
    p(
        "Normal convention: SE from statsmodels; CI b +/- 1.959964*SE; "
        "p = 2*Phi(-|t|)."
    )
    p(
        "t(G-1) convention: CI b +/- t(0.975, G-1)*SE; p = 2*t.sf(|t|, G-1)."
    )
    p()

    m0 = estimate(
        "M0",
        "Y ~ treated + post + treated:post",
        f"{outcome} ~ 1 + treated + post + treated:post",
        dfa,
        "all analysis rows",
        controls,
    )
    m1 = estimate(
        "M1",
        "Y ~ treated_post + C(unit) + C(time)",
        f"{outcome} ~ 1 + treated_post + C({unit}) + C({time})",
        dfa,
        "all analysis rows",
        controls,
    )

    # M2 event-year construction
    p("## M2 event-year construction")
    event_years: list[int] = []
    excluded: list[tuple[int, str, int, int]] = []
    for y in event_years_all:
        nt = int(((dfa["treated"] == 1) & (dfa["time"] == y)).sum())
        nc = int(((dfa["treated"] == 0) & (dfa["time"] == y)).sum())
        if nt == 0 or nc == 0:
            excluded.append((y, "no treated rows" if nt == 0 else "no control rows", nt, nc))
        else:
            event_years.append(y)
    per_year_rows = []
    for y in years:
        sub = dfa[dfa["time"] == y]
        per_year_rows.append(
            {
                "year": y,
                "treated_units": int(sub.loc[sub["treated"] == 1, "unit"].nunique()),
                "control_units": int(sub.loc[sub["treated"] == 0, "unit"].nunique()),
                "treated_rows": int((sub["treated"] == 1).sum()),
                "control_rows": int((sub["treated"] == 0).sum()),
                "m2_dummy": (
                    "reference"
                    if y == ref
                    else ("included" if y in event_years else "excluded")
                ),
            }
        )
    p(pd.DataFrame(per_year_rows).to_string(index=False))
    for y, reason, nt, nc in excluded:
        p(
            f"  ev_{y} excluded from M2: {reason} "
            f"(treated rows {nt}, control rows {nc}); rows kept and feed the FEs"
        )
    if not event_years:
        raise PipelineError("M2: no estimable event year")
    m2_formula = (
        "Y ~ " + " + ".join(f"ev_{y}" for y in event_years) + " + C(unit) + C(time)"
    )
    m2_translated = (
        f"{outcome} ~ 1 + "
        + " + ".join(f"ev_{y}" for y in event_years)
        + f" + C({unit}) + C({time})"
    )
    m2 = estimate(
        "M2", m2_formula, m2_translated, dfa, "all analysis rows", controls
    )
    p(
        f"M2 coefficients are differences relative to the omitted reference year "
        f"{ref}; they are not level differences between groups."
    )
    p()

    # Pre-trend
    p("## Pre-trend model")
    pre = dfa[dfa["time"] <= ref].copy()
    log_rows(
        len(dfa),
        len(pre),
        "pre-trend sample",
        f"rows with time <= {ref}; reason: pre-period differential-trend model",
    )
    pre_distinct = sorted(int(y) for y in pre["time"].unique().tolist())
    pre_res = None
    if len(pre_distinct) < 2:
        p("Pre-trend rho: NOT ESTIMABLE (fewer than two distinct years <= reference_year)")
        p()
    else:
        pre_res = estimate(
            "pre-trend",
            "Y ~ treated:year_c + C(unit) + C(time)",
            f"{outcome} ~ 1 + treated:year_c + C({unit}) + C({time})",
            pre,
            f"rows with time <= {ref}",
            controls,
        )

    # M3
    if controls:
        m3_formula = (
            "Y ~ treated_post + C(unit) + C(time) + "
            + " + ".join(f"ctrl_{j}" for j in range(1, len(controls) + 1))
        )
        m3_translated = (
            f"{outcome} ~ 1 + treated_post + C({unit}) + C({time}) + "
            + " + ".join(controls)
        )
        m3 = estimate(
            "M3", m3_formula, m3_translated, dfa, "all analysis rows", controls
        )
        p(
            "Bad-control caveat (plan.md): the control may itself respond to the "
            "reform, so M3 does not identify a causal mechanism or a direct effect. "
            "Predeterminedness of the control is not checkable here."
        )
        p()
    else:
        p("## M3")
        p("M3: not estimated (controls = [])")
        p()
        m3 = None

    # ------------------------------------------------------------- joint pre test
    pre_terms = [f"ev_{y}" for y in event_years if y < start]
    joint = None
    if pre_terms:
        joint = joint_pre_test(m2, pre_terms, MODEL_RESULTS["M2"]["G"])
    else:
        p("### Joint pre-treatment Wald test")
        p("Not estimable: no pre-treatment event coefficients were included in M2.")
        p()

    # ------------------------------------------------------------- drift
    drift_flag, drift_seq = drift_check(m2, pre_terms, ref)

    # ------------------------------------------------------------- figure
    p("## Figure")
    crit_m2 = MODEL_RESULTS["M2"]["crit"]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    xs, ys, los, his = [], [], [], []
    for y in years:
        if y == ref:
            xs.append(y)
            ys.append(0.0)
            los.append(0.0)
            his.append(0.0)
        elif f"ev_{y}" in m2.params.index:
            b = float(m2.params[f"ev_{y}"])
            se = float(m2.bse[f"ev_{y}"])
            xs.append(y)
            ys.append(b)
            los.append(b - crit_m2 * se)
            his.append(b + crit_m2 * se)
    ax.errorbar(
        xs,
        ys,
        yerr=[np.array(ys) - np.array(los), np.array(his) - np.array(ys)],
        fmt="o",
        capsize=3,
        color="black",
    )
    ax.axhline(0, color="grey", lw=0.8)
    ax.axvline(start - 0.5, color="red", ls="--", lw=0.8)
    ax.set_xlabel("year")
    ax.set_ylabel("beta_k (relative to reference year)")
    ax.set_title(f"M2 event study: beta_k relative to {ref}")
    fig.tight_layout()
    fig.savefig(outdir / "m2_event_study.png", dpi=150)
    plt.close(fig)
    p(
        f"Figure saved: {rel_to_repo(outdir / 'm2_event_study.png')} "
        "(beta_k +/- 95% CI, t(G-1))"
    )
    p()

    # ------------------------------------------------------------- mechanical checklist
    p("## Mechanical plan.md §6 checklist (labels only; no interpretation)")
    ex1_n, ex1_t = ci_excludes_zero(m1, "treated_post", MODEL_RESULTS["M1"]["crit"])
    b1 = float(m1.params["treated_post"])
    p(
        f"- M1 treated_post = {b1:+.6f}; sign: "
        f"{'positive' if b1 > 0 else 'negative' if b1 < 0 else 'zero'}"
    )
    p(
        f"  CI excludes zero: normal convention {'met' if ex1_n else 'not met'}; "
        f"t(G-1) convention {'met' if ex1_t else 'not met'}"
    )
    add_test("m1_beta_sign", "positive" if b1 > 0 else "negative" if b1 < 0 else "zero", "M1")
    add_test("m1_ci_excludes_zero_normal", ex1_n, "M1")
    add_test("m1_ci_excludes_zero_tGm1", ex1_t, "M1")

    if joint is not None:
        p(
            f"- Joint pre test: chi2 p = {joint['p_chi2']:.6f} "
            f"({'met' if joint['p_chi2'] < ALPHA else 'not met'} at 5%); "
            f"F(q,G-1) p = {joint['p_G']:.6f} "
            f"({'met' if joint['p_G'] < ALPHA else 'not met'} at 5%); "
            f"F(q,N-K) p = {joint['p_N']:.6f} "
            f"({'met' if joint['p_N'] < ALPHA else 'not met'} at 5%)"
        )
    else:
        p("- Joint pre test: not estimable")

    if pre_res is not None:
        rho = float(pre_res.params["treated:year_c"])
        p_rho_n = float(pre_res.pvalues["treated:year_c"])
        se_rho = float(pre_res.bse["treated:year_c"])
        p_rho_t = float(2 * scipy.stats.t.sf(abs(rho / se_rho), MODEL_RESULTS["pre-trend"]["G"] - 1))
        p(
            f"- Pre-trend rho = {rho:+.6f}; p normal = {p_rho_n:.6f} "
            f"({'met' if p_rho_n < ALPHA else 'not met'} at 5%); "
            f"p t(G-1) = {p_rho_t:.6f} "
            f"({'met' if p_rho_t < ALPHA else 'not met'} at 5%)"
        )
        add_test("pre_trend_rho", rho, "pre-trend")
        add_test("pre_trend_p_normal", p_rho_n, "pre-trend")
        add_test("pre_trend_p_tGm1", p_rho_t, "pre-trend")
    else:
        p("- Pre-trend rho: NOT ESTIMABLE")

    p(f"- Drift flag: {'met' if drift_flag else 'not met'}")

    if m3 is not None:
        ex3_n, ex3_t = ci_excludes_zero(m3, "treated_post", MODEL_RESULTS["M3"]["crit"])
        p(
            "- M3 treated_post CI includes zero while M1 CI excludes zero: "
            f"normal convention {'met' if (not ex3_n and ex1_n) else 'not met'}; "
            f"t(G-1) convention {'met' if (not ex3_t and ex1_t) else 'not met'}"
        )
        add_test("m3_ci_includes_zero_normal", not ex3_n, "M3")
        add_test("m3_ci_includes_zero_tGm1", not ex3_t, "M3")
    p("These are mechanical labels from the pre-specified checklist, not conclusions.")
    p()

    # ------------------------------------------------------------- appendix
    p("## Appendix: all fixed-effect terms (coefficients.csv has every term)")
    p(
        "Note: with clustering at the same level as the unit fixed effects, the "
        "cluster score for a unit dummy can be numerically zero; its clustered SE "
        "is then a numerical artifact, not an estimate, and no t-statistic is shown "
        "here. The key coefficients above are unaffected. This appendix is for "
        "completeness only."
    )
    fe_rows = [r for r in COEF_ROWS if r["term_type"] == "fe"]
    if fe_rows:
        p(
            pd.DataFrame(fe_rows)[["model", "term", "coef", "se_cluster"]].to_string(
                index=False, float_format=lambda x: f"{x:.6f}"
            )
        )
    p()

    # ------------------------------------------------------------- write outputs
    coef_df = pd.DataFrame(COEF_ROWS)
    coef_df.to_csv(outdir / "coefficients.csv", index=False)
    test_df = pd.DataFrame(TEST_ROWS, columns=["config", "check", "model", "value", "detail"])
    test_df.to_csv(outdir / "tests.csv", index=False)
    config_used = {
        "config": cfg,
        "metadata": {
            "config_path": rel_to_repo(cfg_path),
            "data_path": rel_to_repo(data_path),
            "data_sha256": sha,
            "seed": SEED,
            "run_timestamp": pd.Timestamp.now().isoformat(timespec="seconds"),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "statsmodels": statsmodels.__version__,
            "matplotlib": matplotlib.__version__,
        },
    }
    (outdir / "config_used.json").write_text(json.dumps(config_used, indent=2) + "\n")

    n_final = len(dfa)
    n_dropped = n_loaded - n_final
    p("## Outputs")
    p(f"Saved: {rel_to_repo(outdir / 'coefficients.csv')}")
    p(f"Saved: {rel_to_repo(outdir / 'tests.csv')}")
    p(f"Saved: {rel_to_repo(outdir / 'config_used.json')}")
    p(f"Saved: {rel_to_repo(outdir / 'm2_event_study.png')}")
    p(f"Saved: {rel_to_repo(outdir / 'report.txt')}")
    p()
    p("## Final row ledger")
    p(f"{n_loaded} loaded, {n_dropped} dropped")
    (outdir / "report.txt").write_text("\n".join(LOG) + "\n")


# --------------------------------------------------------------------- main
def main() -> None:
    parser = argparse.ArgumentParser(description="Config-driven DiD pipeline")
    parser.add_argument("--config", required=True, help="path to the JSON config")
    args = parser.parse_args()

    global CURRENT_STEM
    cfg_path = Path(args.config)
    CURRENT_STEM = cfg_path.stem
    outdir = REPO_ROOT / "results" / "generic" / CURRENT_STEM
    outdir.mkdir(parents=True, exist_ok=True)
    for name in ["coefficients.csv", "tests.csv", "m2_event_study.png"]:
        (outdir / name).unlink(missing_ok=True)

    p("=" * 72)
    p("DiD pipeline report")
    p("Script: scripts/did_pipeline.py")
    p(f"Config: {rel_to_repo(cfg_path)}")
    p(f"Seed: {SEED} (fixed; no stochastic step)")
    p(f"Run timestamp: {pd.Timestamp.now().isoformat(timespec='seconds')}")
    p(
        f"pandas {pd.__version__}; numpy {np.__version__}; "
        f"scipy {scipy.__version__}; statsmodels {statsmodels.__version__}; "
        f"matplotlib {matplotlib.__version__}"
    )
    p("No LLM/model API is called by this pipeline; 'model' below = statistical regression.")
    p("=" * 72)
    p()

    try:
        cfg = load_config(cfg_path)
        run(cfg, cfg_path, outdir)
    except PipelineError as exc:
        p(f"ERROR: {exc}")
        (outdir / "report.txt").write_text("\n".join(LOG) + "\n")
        for name in ["coefficients.csv", "tests.csv", "m2_event_study.png"]:
            (outdir / name).unlink(missing_ok=True)
        raise SystemExit(2)


if __name__ == "__main__":
    main()

"""
placebo_original.py

Randomly reassign the treated status across firms in data/raw/data.csv
(52 of 96 firms, fixed seed), write the placebo panel and a pipeline config,
then run the M1 specification directly for 200 permutations.

The permutation p-value is the share of the 200 permutations whose |beta| is
at least as large as the original M1 beta (0.039458).  The written placebo
panel is a separate random assignment and is not one of the 200 permutations.

Run from the repo root:
    uv run python verification/placebo_original.py
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import did_pipeline  # noqa: E402

RAW_PATH = REPO_ROOT / "data" / "raw" / "data.csv"
DATA_DIR = REPO_ROOT / "data" / "simulated"
CONFIG_DIR = REPO_ROOT / "config"
RESULTS_DIR = REPO_ROOT / "results" / "verification"
ORIGINAL_CONFIG = REPO_ROOT / "config" / "original.json"
ORIGINAL_COEFS = REPO_ROOT / "results" / "generic" / "original" / "coefficients.csv"

PLACEBO_SEED = 20261203
N_PERM = 200
N_TREATED = 52
UNIT_COL = "companyid"
TIME_COL = "year_f"
OUTCOME_COL = "prop_attn"
CLUSTER_COL = "companyid"
CONTROLS = ["sustain"]
TREATMENT_START = 2011
REFERENCE_YEAR = 2010
EXPECTED_ORIGINAL_BETA = 0.039458


def load_outcome_unit() -> str:
    if ORIGINAL_CONFIG.exists():
        cfg = json.loads(ORIGINAL_CONFIG.read_text())
        return str(cfg.get("outcome_unit", "not specified"))
    return "not specified"


def fit_m1(dfa: pd.DataFrame, label: str) -> "object":
    """Call the pipeline's own M1 estimation function."""
    did_pipeline.CURRENT_STEM = "placebo_permutations"
    did_pipeline.OUTCOME_UNIT = OUTCOME_UNIT
    did_pipeline.LOG.clear()
    did_pipeline.COEF_ROWS.clear()
    did_pipeline.TEST_ROWS.clear()
    did_pipeline.MODEL_RESULTS.clear()

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = did_pipeline.estimate(
            label,
            "Y ~ treated_post + C(unit) + C(time)",
            "prop_attn ~ 1 + treated_post + C(companyid) + C(year_f)",
            dfa,
            "all analysis rows",
            [],
        )

    did_pipeline.LOG.clear()
    did_pipeline.COEF_ROWS.clear()
    did_pipeline.TEST_ROWS.clear()
    did_pipeline.MODEL_RESULTS.clear()
    return res


def build_base(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Y": df[OUTCOME_COL].astype(float),
            "unit": df[UNIT_COL].astype(int),
            "time": df[TIME_COL].astype(int),
            "cluster": df[CLUSTER_COL].astype(int),
            "post": (df[TIME_COL].astype(int) >= TREATMENT_START).astype(int),
        }
    )


def build_dfa(base: pd.DataFrame, treated: np.ndarray) -> pd.DataFrame:
    dfa = base.copy()
    dfa["treated"] = np.asarray(treated, dtype=int)
    dfa["treated_post"] = dfa["treated"] * dfa["post"]
    return dfa


def main() -> None:
    global OUTCOME_UNIT
    OUTCOME_UNIT = load_outcome_unit()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("verification/placebo_original.py")
    print(f"PLACEBO_SEED = {PLACEBO_SEED}")
    print(f"N_PERM = {N_PERM}")
    print(f"N_TREATED = {N_TREATED} of 96 firms")
    print(f"TREATMENT_START = {TREATMENT_START}")
    print(f"REFERENCE_YEAR = {REFERENCE_YEAR}")
    print(f"OUTCOME_COL = {OUTCOME_COL}")
    print(f"UNIT_COL = {UNIT_COL}; CLUSTER_COL = {CLUSTER_COL}")
    print(f"CONTROLS = {CONTROLS}")
    print("=" * 72)

    df = pd.read_csv(RAW_PATH)
    df[UNIT_COL] = df[UNIT_COL].astype(int)
    df[TIME_COL] = df[TIME_COL].astype(int)
    df["quota"] = df["quota"].astype(int)
    n_loaded = len(df)

    n_firms = int(df[UNIT_COL].nunique())
    unit_tab = df.groupby(UNIT_COL)["quota"].max()
    orig_treated_units = np.sort(unit_tab[unit_tab == 1].index.to_numpy())
    n_orig_treated = len(orig_treated_units)
    n_orig_control = n_firms - n_orig_treated
    print(f"[rows] 0 -> {n_loaded} | load | data/raw/data.csv (read only)")
    print(f"Firms: {n_firms}; original treated: {n_orig_treated}; control: {n_orig_control}")
    if n_firms != 96 or n_orig_treated != N_TREATED:
        raise SystemExit(
            f"expected 96 firms and {N_TREATED} originally treated; "
            f"found {n_firms} and {n_orig_treated}"
        )
    if int(df.duplicated([UNIT_COL, TIME_COL]).sum()) != 0:
        raise SystemExit("duplicate (companyid, year_f) rows in data/raw/data.csv")

    base = build_base(df)
    firm_ids = np.sort(df[UNIT_COL].unique())
    rng = np.random.default_rng(PLACEBO_SEED)

    # The written placebo panel is a separate draw, not one of the 200 permutations.
    written_units = rng.choice(firm_ids, size=N_TREATED, replace=False)
    df_out = df.copy()
    df_out["placebo_group"] = df_out[UNIT_COL].isin(written_units).astype(int)
    n_written_treated = int(df_out.groupby(UNIT_COL)["placebo_group"].max().sum())
    n_written_control = n_firms - n_written_treated
    print(
        f"[rows] {n_loaded} -> {len(df_out)} | write placebo panel | "
        "membership reassigned at firm level; no rows dropped"
    )
    print(f"Written panel: treated {n_written_treated}; control {n_written_control}")
    if n_written_treated != N_TREATED or n_written_control != n_firms - N_TREATED:
        raise SystemExit("written placebo panel has the wrong group counts")
    if int(df_out.groupby(UNIT_COL)["placebo_group"].nunique().max()) != 1:
        raise SystemExit("placebo_group varies within a firm")

    data_path = DATA_DIR / "placebo_original.csv"
    df_out.to_csv(data_path, index=False)
    print(f"Saved: {data_path}")

    # Written-panel M1, for the pipeline report later.
    dfa_written = build_dfa(base, df_out["placebo_group"].to_numpy())
    res_written = fit_m1(dfa_written, "written_placebo")
    written_beta = float(res_written.params["treated_post"])
    written_se = float(res_written.bse["treated_post"])
    print(f"Written-panel M1 beta = {written_beta:.10f}; clustered SE = {written_se:.10f}")

    # Self-check: the same function on the original assignment must reproduce 0.039458.
    orig_treated_row = df[UNIT_COL].isin(orig_treated_units).astype(int).to_numpy()
    dfa_orig = build_dfa(base, orig_treated_row)
    res_orig = fit_m1(dfa_orig, "original_self_check")
    self_check_beta = float(res_orig.params["treated_post"])
    self_check_se = float(res_orig.bse["treated_post"])

    if not ORIGINAL_COEFS.exists():
        raise SystemExit(f"missing {ORIGINAL_COEFS}; run the original pipeline first")
    coefs = pd.read_csv(ORIGINAL_COEFS)
    row = coefs[
        (coefs["config"] == "original")
        & (coefs["model"] == "M1")
        & (coefs["term"] == "treated_post")
    ]
    if len(row) != 1:
        raise SystemExit(f"could not find exactly one original M1 treated_post row in {ORIGINAL_COEFS}")
    beta_orig = float(row["coef"].iloc[0])
    self_check_diff = abs(self_check_beta - beta_orig)
    self_check_pass = self_check_diff < 1e-9
    print(
        f"Self-check: original-assignment beta = {self_check_beta:.17g}; "
        f"results-file beta = {beta_orig:.17g}; |difference| = {self_check_diff:.2e}; "
        f"{'PASS' if self_check_pass else 'FAIL'}"
    )
    if not self_check_pass:
        raise SystemExit("self-check failed: the permutation M1 does not reproduce the original M1")

    # 200 permutations.
    betas: list[float] = []
    ses: list[float] = []
    for b in range(1, N_PERM + 1):
        firms_b = rng.choice(firm_ids, size=N_TREATED, replace=False)
        treated_b = df[UNIT_COL].isin(firms_b).astype(int).to_numpy()
        res_b = fit_m1(build_dfa(base, treated_b), f"perm_{b}")
        betas.append(float(res_b.params["treated_post"]))
        ses.append(float(res_b.bse["treated_post"]))
        if b % 25 == 0:
            print(f"  permutation {b}/{N_PERM}")

    betas_arr = np.asarray(betas, dtype=float)
    if not np.isfinite(betas_arr).all():
        raise SystemExit("non-finite permutation beta")
    threshold = abs(beta_orig)
    count = int(np.sum(np.abs(betas_arr) >= threshold))
    p_perm = count / N_PERM
    p_perm_plus1 = (1 + count) / (1 + N_PERM)
    perm_mean = float(betas_arr.mean())
    perm_sd = float(betas_arr.std(ddof=1))
    perm_min = float(betas_arr.min())
    perm_max = float(betas_arr.max())
    perm_q025 = float(np.quantile(betas_arr, 0.025))
    perm_q975 = float(np.quantile(betas_arr, 0.975))

    print("=" * 72)
    print(f"Original M1 beta (results file) = {beta_orig:.17g} (printed {EXPECTED_ORIGINAL_BETA:.6f})")
    print(f"Permutation beta mean = {perm_mean:.10f}; sd = {perm_sd:.10f}")
    print(f"Permutation beta min = {perm_min:.10f}; max = {perm_max:.10f}")
    print(f"Permutation beta 2.5% = {perm_q025:.10f}; 97.5% = {perm_q975:.10f}")
    print(f"Count |beta_perm| >= |beta_orig| = {count} / {N_PERM}")
    print(f"p_perm = count/200 = {p_perm:.10f}")
    print(f"p_perm with +1 correction = (1+count)/(1+200) = {p_perm_plus1:.10f}")

    perm_df = pd.DataFrame(
        {"perm": np.arange(1, N_PERM + 1), "beta": betas_arr, "se": np.asarray(ses)}
    )
    perm_path = RESULTS_DIR / "placebo_permutation.csv"
    perm_df.to_csv(perm_path, index=False)

    summary_path = RESULTS_DIR / "placebo_permutation.txt"
    summary_lines = [
        "Placebo permutation check",
        "Script: verification/placebo_original.py",
        f"PLACEBO_SEED = {PLACEBO_SEED}",
        f"N_PERM = {N_PERM}",
        f"N_FIRMS = {n_firms}",
        f"N_TREATED = {N_TREATED}",
        f"TREATMENT_START = {TREATMENT_START}",
        f"REFERENCE_YEAR = {REFERENCE_YEAR}",
        f"ORIGINAL_BETA = {beta_orig:.17g}",
        f"SELF_CHECK_BETA = {self_check_beta:.17g}",
        f"SELF_CHECK_ABS_DIFF = {self_check_diff:.3e}",
        f"SELF_CHECK_PASS = {self_check_pass}",
        f"WRITTEN_BETA = {written_beta:.17g}",
        f"WRITTEN_SE = {written_se:.17g}",
        f"PERM_MEAN = {perm_mean:.17g}",
        f"PERM_SD = {perm_sd:.17g}",
        f"PERM_MIN = {perm_min:.17g}",
        f"PERM_MAX = {perm_max:.17g}",
        f"PERM_Q025 = {perm_q025:.17g}",
        f"PERM_Q975 = {perm_q975:.17g}",
        f"COUNT_ABS_GE_ORIG = {count}",
        f"P_PERM = {p_perm:.17g}",
        f"P_PERM_PLUS1 = {p_perm_plus1:.17g}",
        "Note: the written placebo panel is a separate draw and is not one of the 200 permutations.",
    ]
    summary_path.write_text("\n".join(summary_lines) + "\n")
    print(f"Saved: {perm_path}")
    print(f"Saved: {summary_path}")

    notes_params = {
        "seed": PLACEBO_SEED,
        "n_firms": n_firms,
        "n_treated": N_TREATED,
        "n_control": n_firms - N_TREATED,
        "treatment_start": TREATMENT_START,
        "reference_year": REFERENCE_YEAR,
        "original_m1_beta": beta_orig,
        "self_check_beta": self_check_beta,
        "self_check_abs_diff": self_check_diff,
        "written_treated_firms": sorted(int(u) for u in written_units),
        "written_beta": written_beta,
        "written_se": written_se,
        "n_perm": N_PERM,
        "perm_mean": perm_mean,
        "perm_sd": perm_sd,
        "count_abs_ge_orig": count,
        "p_perm": p_perm,
        "p_perm_plus1": p_perm_plus1,
        "note": (
            "Membership placebo: 52 of 96 firms randomly assigned; quota is the "
            "original policy indicator retained for provenance and is not used by "
            "this config. The written panel is separate from the 200 permutations."
        ),
    }
    notes = "PLACEBO PANEL. " + json.dumps(notes_params, sort_keys=True)
    cfg = {
        "data_path": "data/simulated/placebo_original.csv",
        "unit_col": UNIT_COL,
        "time_col": TIME_COL,
        "outcome_col": OUTCOME_COL,
        "treated": {
            "column": "placebo_group",
            "value": 1,
            "expected_counts": {"treated": N_TREATED, "control": n_firms - N_TREATED},
        },
        "treatment_start": TREATMENT_START,
        "reference_year": REFERENCE_YEAR,
        "cluster_col": CLUSTER_COL,
        "controls": CONTROLS,
        "outcome_unit": OUTCOME_UNIT,
        "notes": notes,
    }
    config_path = CONFIG_DIR / "placebo_original.json"
    config_path.write_text(json.dumps(cfg, indent=2) + "\n")
    print(f"Saved: {config_path}")


if __name__ == "__main__":
    main()

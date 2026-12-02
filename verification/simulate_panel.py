"""
simulate_panel.py

Generate three synthetic panels for verifying scripts/did_pipeline.py:

    sim_parallel  parallel trends, true effect +0.05 in every post year
    sim_pretrend  same, plus a +0.01 per-year treated linear trend in all years
    sim_null      parallel trends, true effect 0

Each panel has 120 units, years 2008-2021, treatment start 2015, reference
year 2014, 48 treated units, a unit effect, a common year effect, noise, an
independent control x1, and 42 randomly dropped unit-years.

The script writes data/simulated/<panel>.csv, config/<panel>.json and
results/verification/simulated_dgp.csv.  It never writes to data/raw/.

Run from the repo root:
    uv run python verification/simulate_panel.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data" / "simulated"
CONFIG_DIR = REPO_ROOT / "config"
RESULTS_DIR = REPO_ROOT / "results" / "verification"

SIM_SEED = 20261202
N_UNITS = 120
YEARS = list(range(2008, 2022))
TREATMENT_START = 2015
REFERENCE_YEAR = 2014
N_TREATED = 48
MU = 0.10
SIGMA_ALPHA = 0.05
SIGMA_LAMBDA = 0.02
SIGMA = 0.08
DROP_COUNT = 42

PANELS = [
    {"name": "sim_parallel", "seed": [SIM_SEED, 1], "tau": 0.05, "pretrend": 0.00},
    {"name": "sim_pretrend", "seed": [SIM_SEED, 2], "tau": 0.05, "pretrend": 0.01},
    {"name": "sim_null", "seed": [SIM_SEED, 3], "tau": 0.00, "pretrend": 0.00},
]


def make_full_panel(spec: dict, rng: np.random.Generator) -> pd.DataFrame:
    """Draw one independent panel, before the random unit-year drops."""
    units = np.arange(1, N_UNITS + 1)
    years = np.asarray(YEARS)
    treated_units = rng.choice(units, size=N_TREATED, replace=False)
    d = np.isin(units, treated_units).astype(int)

    alpha = rng.normal(0.0, SIGMA_ALPHA, N_UNITS)
    lam = rng.normal(0.0, SIGMA_LAMBDA, len(YEARS))
    eps = rng.normal(0.0, SIGMA, (N_UNITS, len(YEARS)))
    x1 = rng.normal(0.0, 1.0, (N_UNITS, len(YEARS)))
    region = rng.integers(1, 5, N_UNITS)

    unit_idx = np.repeat(np.arange(N_UNITS), len(YEARS))
    year_idx = np.tile(np.arange(len(YEARS)), N_UNITS)
    post = (years >= TREATMENT_START).astype(int)

    score = (
        MU
        + alpha[unit_idx]
        + lam[year_idx]
        + spec["tau"] * d[unit_idx] * post[year_idx]
        + spec["pretrend"] * d[unit_idx] * (years[year_idx] - REFERENCE_YEAR)
        + eps.ravel()
    )

    return pd.DataFrame(
        {
            "region_code": region[unit_idx],
            "school_id": units[unit_idx],
            "period": years[year_idx],
            "score": score,
            "group_flag": d[unit_idx],
            "x1": x1.ravel(),
        }
    )


def drop_unit_years(df: pd.DataFrame, rng: np.random.Generator) -> tuple[pd.DataFrame, int]:
    """Drop exactly DROP_COUNT unit-years, keeping the panel usable."""
    n = len(df)
    for attempt in range(1, 10001):
        drop_pos = rng.choice(n, size=DROP_COUNT, replace=False)
        keep = np.ones(n, dtype=bool)
        keep[drop_pos] = False
        cand = df.loc[keep].reset_index(drop=True)

        ok = True
        for _, g in cand.groupby("school_id", sort=False):
            if not ((g["period"] < TREATMENT_START).any() and (g["period"] >= TREATMENT_START).any()):
                ok = False
                break
        if not ok:
            continue

        tab = pd.crosstab(cand["period"], cand["group_flag"])
        if set(tab.columns) != {0, 1} or set(tab.index) != set(YEARS) or (tab == 0).any().any():
            continue
        return cand, attempt
    raise RuntimeError("could not draw a drop pattern satisfying the panel constraints")


def trend_to_post_coef(df: pd.DataFrame) -> float:
    """Coefficient of D*Post when D*(period - reference) is the outcome.

    This is the design quantity c in expected M1 beta = tau + pretrend * c.
    """
    d = df.copy()
    d["trend"] = d["group_flag"] * (d["period"] - REFERENCE_YEAR)
    d["treated_post"] = d["group_flag"] * (d["period"] >= TREATMENT_START).astype(int)
    res = smf.ols("trend ~ treated_post + C(school_id) + C(period)", data=d).fit()
    return float(res.params["treated_post"])


def check_panel(df: pd.DataFrame, spec: dict) -> None:
    checks = [
        ("120 unique school_id", df["school_id"].nunique() == N_UNITS),
        ("14 unique periods 2008-2021", set(df["period"].unique()) == set(YEARS)),
        ("48 treated units", int(df.groupby("school_id")["group_flag"].first().sum()) == N_TREATED),
        ("72 control units", int((df.groupby("school_id")["group_flag"].first() == 0).sum()) == N_UNITS - N_TREATED),
        ("group_flag constant within unit", int(df.groupby("school_id")["group_flag"].nunique().max()) == 1),
        ("region_code constant within unit", int(df.groupby("school_id")["region_code"].nunique().max()) == 1),
        ("no duplicate (school_id, period)", int(df.duplicated(["school_id", "period"]).sum()) == 0),
        ("no missing values", int(df.isna().sum().sum()) == 0),
        ("score finite", bool(np.isfinite(df["score"]).all())),
        ("x1 varies within every unit", float(df.groupby("school_id")["x1"].var(ddof=0).min()) > 0),
        ("every unit has pre and post rows",
         all(((g["period"] < TREATMENT_START).any() and (g["period"] >= TREATMENT_START).any())
             for _, g in df.groupby("school_id", sort=False))),
        ("every year has treated and control rows",
         all(set(g["group_flag"].unique()) == {0, 1} for _, g in df.groupby("period", sort=False))),
        ("reference year has both groups",
         set(df.loc[df["period"] == REFERENCE_YEAR, "group_flag"].unique()) == {0, 1}),
    ]
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    if not all(ok for _, ok in checks):
        raise SystemExit(f"panel integrity check failed for {spec['name']}")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("verification/simulate_panel.py")
    print(f"SIM_SEED = {SIM_SEED}")
    print(f"N_UNITS = {N_UNITS}")
    print(f"YEARS = {YEARS[0]}-{YEARS[-1]}")
    print(f"TREATMENT_START = {TREATMENT_START}")
    print(f"REFERENCE_YEAR = {REFERENCE_YEAR}")
    print(f"N_TREATED = {N_TREATED}; N_CONTROL = {N_UNITS - N_TREATED}")
    print(f"MU = {MU}")
    print(f"SIGMA_ALPHA = {SIGMA_ALPHA}")
    print(f"SIGMA_LAMBDA = {SIGMA_LAMBDA}")
    print(f"SIGMA = {SIGMA}")
    print(f"DROP_COUNT = {DROP_COUNT} of {N_UNITS * len(YEARS)} unit-years "
          f"({DROP_COUNT / (N_UNITS * len(YEARS)):.4%})")
    print("Draw order per panel: treated set, alpha, lambda, epsilon, x1, region_code, drop set")
    print("=" * 72)

    manifest_rows = []
    for spec in PANELS:
        print()
        print("=" * 72)
        print(
            f"Panel {spec['name']}: seed={spec['seed']}, tau={spec['tau']}, "
            f"pretrend_per_year={spec['pretrend']}"
        )
        rng = np.random.default_rng(spec["seed"])
        full = make_full_panel(spec, rng)
        n_before = len(full)
        panel, attempt = drop_unit_years(full, rng)
        n_after = len(panel)
        print(
            f"[rows] {n_before} -> {n_after} | random unit-year drop | "
            f"induce an unbalanced panel with {DROP_COUNT} absent unit-years "
            f"({DROP_COUNT / n_before:.2%}); constraint-satisfying attempt {attempt}"
        )
        check_panel(panel, spec)

        c = trend_to_post_coef(panel)
        expected_beta = spec["tau"] + spec["pretrend"] * c
        n_obs = len(panel)
        q = N_TREATED / N_UNITS
        p = (len(YEARS) - (TREATMENT_START - YEARS[0])) / len(YEARS)
        se_approx = SIGMA / np.sqrt(n_obs * q * (1 - q) * p * (1 - p))
        print(f"  trend-to-post design coefficient c = {c:.10f}")
        print(f"  expected M1 beta = tau + pretrend*c = {expected_beta:.10f}")
        print(f"  approximate design SE = {se_approx:.10f}")

        params = {
            "panel": spec["name"],
            "seed": spec["seed"],
            "n_units": N_UNITS,
            "n_treated": N_TREATED,
            "n_control": N_UNITS - N_TREATED,
            "years": f"{YEARS[0]}-{YEARS[-1]}",
            "treatment_start": TREATMENT_START,
            "reference_year": REFERENCE_YEAR,
            "intercept_mu": MU,
            "unit_effect_sd": SIGMA_ALPHA,
            "year_effect_sd": SIGMA_LAMBDA,
            "noise_sd": SIGMA,
            "true_tau": spec["tau"],
            "pretrend_per_year": spec["pretrend"],
            "drop_count": DROP_COUNT,
            "drop_fraction": DROP_COUNT / n_before,
            "n_rows_before": n_before,
            "n_rows_after": n_after,
            "c_trend_to_post": c,
            "expected_m1_beta": expected_beta,
            "expected_m1_beta_formula": "tau + pretrend_per_year * c_trend_to_post",
            "columns": {
                "unit": "school_id",
                "time": "period",
                "outcome": "score",
                "membership": "group_flag",
                "control": "x1",
                "descriptive": "region_code",
            },
            "dgp": (
                "score = mu + alpha_i + lambda_t + tau*group_flag*1[period>=2015] "
                "+ pretrend_per_year*group_flag*(period-2014) + eps_it"
            ),
            "outcome_unit": "simulated score points (linear index; not a proportion)",
        }
        notes = "SIMULATED PANEL. " + json.dumps(params, sort_keys=True)

        cfg = {
            "data_path": f"data/simulated/{spec['name']}.csv",
            "unit_col": "school_id",
            "time_col": "period",
            "outcome_col": "score",
            "treated": {
                "column": "group_flag",
                "value": 1,
                "expected_counts": {"treated": N_TREATED, "control": N_UNITS - N_TREATED},
            },
            "treatment_start": TREATMENT_START,
            "reference_year": REFERENCE_YEAR,
            "cluster_col": "school_id",
            "controls": ["x1"],
            "outcome_unit": params["outcome_unit"],
            "notes": notes,
        }

        data_path = DATA_DIR / f"{spec['name']}.csv"
        config_path = CONFIG_DIR / f"{spec['name']}.json"
        panel.to_csv(data_path, index=False)
        config_path.write_text(json.dumps(cfg, indent=2) + "\n")
        print(f"  Saved: {data_path}")
        print(f"  Saved: {config_path}")

        manifest_rows.append(
            {
                "panel": spec["name"],
                "data_path": f"data/simulated/{spec['name']}.csv",
                "config_path": f"config/{spec['name']}.json",
                "seed": json.dumps(spec["seed"]),
                "n_units": N_UNITS,
                "n_treated": N_TREATED,
                "n_control": N_UNITS - N_TREATED,
                "treatment_start": TREATMENT_START,
                "reference_year": REFERENCE_YEAR,
                "mu": MU,
                "sigma_alpha": SIGMA_ALPHA,
                "sigma_lambda": SIGMA_LAMBDA,
                "sigma": SIGMA,
                "tau": spec["tau"],
                "pretrend_per_year": spec["pretrend"],
                "drop_count": DROP_COUNT,
                "n_rows_before": n_before,
                "n_rows_after": n_after,
                "c_trend_to_post": c,
                "expected_m1_beta": expected_beta,
                "notes": notes,
            }
        )

    manifest_path = RESULTS_DIR / "simulated_dgp.csv"
    pd.DataFrame(manifest_rows).to_csv(manifest_path, index=False)
    print()
    print(f"Saved: {manifest_path}")
    print("Done. Run did_pipeline.py on each config to compare with the manifest.")


if __name__ == "__main__":
    main()

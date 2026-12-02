"""
check_generic_vs_reference.py

Dataset-specific check of the generic pipeline against the existing
results/ files.  This file is the only place that knows the reference
values and the reference term names.

It reads:
  results/generic/original/coefficients.csv
  results/generic/original/tests.csv
  results/generic/original/config_used.json
and compares them with:
  results/m0_m1_coefficients.csv
  results/m2_event_study_coefficients.csv
  results/m3_robustness_coefficients.csv
  results/m2_event_study.txt  (joint pre p and drift flag)

Tolerance: |delta coef| and |delta SE| <= 1e-8; N and G exactly equal;
joint p equal at 6 dp; drift flag equal; the three headline numbers
reproduced at 6 dp.

Writes results/generic/original/reference_check.txt.
Exit 0 = PASS, 1 = FAIL.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
GEN = REPO / "results" / "generic" / "original"
REF_M0M1 = REPO / "results" / "m0_m1_coefficients.csv"
REF_M2 = REPO / "results" / "m2_event_study_coefficients.csv"
REF_M3 = REPO / "results" / "m3_robustness_coefficients.csv"
REF_M2_TXT = REPO / "results" / "m2_event_study.txt"
OUT = GEN / "reference_check.txt"
TOL = 1e-8

LINES: list[str] = []
FAILURES: list[str] = []


def p(text: str = "") -> None:
    print(text)
    LINES.append(text)


def fail(message: str) -> None:
    FAILURES.append(message)
    p(f"FAIL: {message}")


def ref_row(df: pd.DataFrame, model_contains: str, term: str) -> pd.Series:
    sub = df[df["model"].str.contains(model_contains, regex=False) & (df["term"] == term)]
    if sub.empty:
        raise SystemExit(f"reference row not found: model~{model_contains!r}, term={term!r}")
    return sub.iloc[0]


def gen_row(model: str, term: str, term_label: str | None = None) -> pd.Series:
    sub = GEN_COEF[(GEN_COEF["model"] == model) & (GEN_COEF["term"] == term)]
    if term_label is not None:
        sub = sub[sub["term_label"] == term_label]
    if len(sub) != 1:
        raise SystemExit(f"generated row not unique: model={model!r}, term={term!r}, label={term_label!r}")
    return sub.iloc[0]


def test_value(check: str, model: str | None = None) -> str | None:
    sub = GEN_TESTS[GEN_TESTS["check"] == check]
    if model is not None:
        sub = sub[sub["model"] == model]
    if sub.empty:
        return None
    return str(sub.iloc[0]["value"])


def compare(label: str, gen: pd.Series, ref: pd.Series) -> None:
    gc, gs = float(gen["coef"]), float(gen["se_cluster"])
    rc, rs = float(ref["coef"]), float(ref["se_clustered"])
    dc, ds = abs(gc - rc), abs(gs - rs)
    gn, gg = int(gen["n_obs"]), int(gen["n_clusters"])
    rn, rg = int(ref["n_firm_years"]), int(ref["n_firms_clusters"])
    ok = dc <= TOL and ds <= TOL and gn == rn and gg == rg
    status = "PASS" if ok else "FAIL"
    p(
        f"  {status} {label}: coef {gc:.12f} vs {rc:.12f} (|d|={dc:.2e}); "
        f"SE {gs:.12f} vs {rs:.12f} (|d|={ds:.2e}); N {gn}/{rn}; G {gg}/{rg}"
    )
    if not ok:
        fail(
            f"{label}: coef |d|={dc:.2e}, SE |d|={ds:.2e}, N {gn}/{rn}, G {gg}/{rg}"
        )


# --------------------------------------------------------------------- read
GEN_COEF = pd.read_csv(GEN / "coefficients.csv")
GEN_TESTS = pd.read_csv(GEN / "tests.csv", dtype=str)
CFG_USED = json.loads((GEN / "config_used.json").read_text())
CFG = CFG_USED["config"]

REF_M0M1_DF = pd.read_csv(REF_M0M1)
REF_M2_DF = pd.read_csv(REF_M2)
REF_M3_DF = pd.read_csv(REF_M3)
REF_TXT = REF_M2_TXT.read_text()

p("Reference check: generic pipeline vs existing results/")
p(f"Generated: {GEN.relative_to(REPO)}")
p(f"Tolerance: |delta coef| and |delta SE| <= {TOL:g}; N and G exact")
p()

# ------------------------------------------------------------- config checks
p("## Config assertions (agreement must not come from a different specification)")
expected_cfg = {
    "data_path": "data/raw/data.csv",
    "unit_col": "companyid",
    "time_col": "year_f",
    "outcome_col": "prop_attn",
    "treatment_start": 2011,
    "reference_year": 2010,
    "cluster_col": "companyid",
    "controls": ["sustain"],
}
for key, expected in expected_cfg.items():
    actual = CFG.get(key)
    ok = actual == expected
    p(f"  {'PASS' if ok else 'FAIL'} {key}: {actual!r} == {expected!r}")
    if not ok:
        fail(f"config {key}: {actual!r} != {expected!r}")
ok = CFG.get("treated", {}).get("from_indicator") == "quota"
p(f"  {'PASS' if ok else 'FAIL'} treated.from_indicator: {CFG.get('treated', {}).get('from_indicator')!r} == 'quota'")
if not ok:
    fail("config treated.from_indicator is not quota")
p()

# ------------------------------------------------------------- coefficient checks
p("## Coefficient comparisons")
compare("M0 treated:post vs italy:post", gen_row("M0", "treated:post"), ref_row(REF_M0M1_DF, "M0", "italy:post"))
compare("M0 treated vs italy", gen_row("M0", "treated"), ref_row(REF_M0M1_DF, "M0", "italy"))
compare("M0 post vs post", gen_row("M0", "post"), ref_row(REF_M0M1_DF, "M0", "post"))
compare(
    "M1 treated_post vs quota",
    gen_row("M1", "treated_post"),
    ref_row(REF_M0M1_DF, "M1 coefficient", "quota"),
)

ev_ref = REF_M2_DF[REF_M2_DF["term"].str.startswith("ev_")].sort_values("term")
for _, ref in ev_ref.iterrows():
    compare(f"M2 {ref['term']}", gen_row("M2", ref["term"]), ref)

compare(
    "pre-trend treated:year_c vs italy:year_c",
    gen_row("pre-trend", "treated:year_c"),
    ref_row(REF_M2_DF, "Pre-period differential trend", "italy:year_c"),
)

m3_ref = REF_M3_DF[REF_M3_DF["model"].str.startswith("A2")]
compare(
    "M3 treated_post vs quota",
    gen_row("M3", "treated_post"),
    m3_ref[m3_ref["term"] == "quota"].iloc[0],
)
compare(
    "M3 sustain vs sustain",
    gen_row("M3", "ctrl_1", term_label="sustain"),
    m3_ref[m3_ref["term"] == "sustain"].iloc[0],
)
p()

# ------------------------------------------------------------- N / G checks
p("## Sample-size checks")
m1_gen = gen_row("M1", "treated_post")
for label, gen in [("M1", m1_gen), ("M2", gen_row("M2", "ev_2011"))]:
    ok = int(gen["n_obs"]) == 962 and int(gen["n_clusters"]) == 96
    p(f"  {'PASS' if ok else 'FAIL'} {label}: N={int(gen['n_obs'])}, G={int(gen['n_clusters'])} (expected 962, 96)")
    if not ok:
        fail(f"{label}: N/G mismatch")
p()

# ------------------------------------------------------------- joint pre / drift
p("## Joint pre test and drift flag")
m = re.search(r"p, F\(q, G-1\).*?:\s*([0-9.]+)", REF_TXT)
if not m:
    raise SystemExit("could not parse the joint pre p from results/m2_event_study.txt")
ref_joint_p = float(m.group(1))
gen_joint_p_raw = test_value("joint_pre_p_F_Gm1", "M2")
if gen_joint_p_raw is None:
    fail("tests.csv has no joint_pre_p_F_Gm1 row for M2")
else:
    gen_joint_p = float(gen_joint_p_raw)
    ok = round(gen_joint_p, 6) == round(ref_joint_p, 6)
    p(
        f"  {'PASS' if ok else 'FAIL'} joint pre p (F(q,G-1)): "
        f"{gen_joint_p:.10f} vs {ref_joint_p:.10f}; "
        f"6 dp {round(gen_joint_p, 6):.6f} vs {round(ref_joint_p, 6):.6f}"
    )
    if not ok:
        fail(f"joint pre p differs: {gen_joint_p:.10f} vs {ref_joint_p:.10f}")

m = re.search(r"criterion triggered:\s*(True|False)", REF_TXT)
if not m:
    raise SystemExit("could not parse the drift flag from results/m2_event_study.txt")
ref_drift = m.group(1) == "True"
gen_drift_raw = test_value("drift_flag", "M2")
if gen_drift_raw is None:
    fail("tests.csv has no drift_flag row for M2")
else:
    gen_drift = str(gen_drift_raw).strip() == "True"
    ok = gen_drift == ref_drift
    p(f"  {'PASS' if ok else 'FAIL'} drift flag: {gen_drift} vs {ref_drift}")
    if not ok:
        fail(f"drift flag differs: {gen_drift} vs {ref_drift}")
p()

# ------------------------------------------------------------- headlines
p("## Headline numbers at 6 dp")
headlines = [
    ("M0 treated:post coef", float(gen_row("M0", "treated:post")["coef"]), 0.038785),
    ("M1 treated_post coef", float(gen_row("M1", "treated_post")["coef"]), 0.039458),
    ("M1 treated_post SE", float(gen_row("M1", "treated_post")["se_cluster"]), 0.011463),
]
for label, value, expected in headlines:
    ok = round(value, 6) == expected
    p(f"  {'PASS' if ok else 'FAIL'} {label}: {value:.10f} -> {round(value, 6):.6f} (expected {expected:.6f})")
    if not ok:
        fail(f"{label} at 6 dp: {round(value, 6):.6f} != {expected:.6f}")
p()

# ------------------------------------------------------------- result
if FAILURES:
    p(f"RESULT: FAIL ({len(FAILURES)} checks failed)")
    OUT.write_text("\n".join(LINES) + "\n")
    raise SystemExit(1)

p("RESULT: PASS")
OUT.write_text("\n".join(LINES) + "\n")
raise SystemExit(0)

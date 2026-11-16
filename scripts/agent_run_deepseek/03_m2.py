"""03 — M2, event study around 2010.

prop_attn_it = a_i + lambda_t + sum_{k != 2010} b_k*(Italy_i x 1[year_f=k]) + e_it
Writes m2_event_study.{csv,txt,png} in results/agent_run_deepseek/.
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

from common import OUT, load, fit, wald, row, fmt_row

df = load()
YEARS = sorted(df.year_f.unique())
REF = 2010
for y in YEARS:
    if y != REF:
        df[f"it{y}"] = df.italy * (df.year_f == y).astype(int)
terms = [f"it{y}" for y in YEARS if y != REF]

f = fit("prop_attn ~ " + " + ".join(terms) + " + C(companyid) + C(year_f)", df)

rows = [row(f, t, f"M2 event study {t[2:]}") for t in terms]
ref = rows[0].copy()
for k in ref:
    ref[k] = 0 if k in ("coef", "se_cr1", "ci_lo_cr1", "ci_hi_cr1", "se_cr0",
                        "ci_lo_cr0", "ci_hi_cr0", "p_cr1_tG1", "p_cr0_normal") else ref[k]
ref["model"] = "M2 event study 2010 (reference)"
ref["term"] = "reference_2010"
# put 2010 back in the right position and keep a per-year column for plotting
tab = pd.DataFrame(rows + [ref])
tab["year"] = tab["term"].str.extract(r"(\d{4})").astype(int)
tab = tab.sort_values("year").reset_index(drop=True)

pre = [f"it{y}" for y in (2007, 2008, 2009)]
post = [f"it{y}" for y in (2011, 2012, 2013, 2014, 2015, 2016, 2017)]
w_pre = wald(f, pre, "joint test: 2007-2009 interaction coefficients all zero (pre-trends)")
w_post = wald(f, post, "joint test: 2011-2017 interaction coefficients all zero")

# equality of the three pre-period coefficients (a pre-trend would show up here too)
def wald_R(f, R, label):
    b, V, G = f["b"], f["V1"], f["G"]
    names = list(b.index)
    R = np.asarray(R, dtype=object) if not isinstance(R, list) else R
    Rm = np.zeros((len(R), len(names)))
    for i, (plus, minus) in enumerate(R):
        Rm[i, names.index(plus)] += 1
        if minus is not None:
            Rm[i, names.index(minus)] -= 1
    bb = Rm @ b.to_numpy()
    q = Rm.shape[0]
    stat = float(bb @ np.linalg.solve(Rm @ V.to_numpy() @ Rm.T, bb) / q)
    return {"test": label, "terms": ";".join(plus + "=" + str(minus) for plus, minus in R),
            "F": stat, "df1": q, "df2": G - 1, "p": float(stats.f.sf(stat, q, G - 1)), "q": q}

w_eq = wald_R(f, [("it2008", "it2007"), ("it2009", "it2008")],
              "joint test: pre-period coefficients equal (2007=2008=2009)")

tab.to_csv(f"{OUT}/m2_event_study.csv", index=False, float_format="%.10g")

# drift flag required by plan.md ("same sign and grow in size toward 2010, even if insignificant")
pre_b = [float(f["b"][t]) for t in pre]
same_sign = len({np.sign(x) for x in pre_b}) == 1
grows = all(abs(pre_b[i]) < abs(pre_b[i + 1]) for i in range(len(pre_b) - 1))
drift = (f"DRIFT FLAG (plan.md point 2): pre coefficients = "
         f"{', '.join(f'{x:+.5f}' for x in pre_b)}; all same sign = {same_sign}; "
         f"magnitude grows toward 2010 = {grows}. Falsified if the signs differed or the "
         f"magnitudes fell; this flag is a warning, not proof (joint p above).")
print(drift)

notes = (
    "M2 — event study, all 962 firm-years, no rows dropped; 2010 is the omitted reference year.\n"
    "Formula: prop_attn_it = a_i + lambda_t + sum_{k != 2010} b_k*(Italy_i x 1[year_f=k]) + e_it, with "
    "96 firm dummies and 11 year dummies. SE clustered by companyid; main CI is CR1 + t(95).\n"
    "READING: each b_k is the Italy-minus-Greece gap in prop_attn in year k MINUS the same gap in 2010. "
    "It is a difference relative to the omitted year, not a level difference between the two countries. "
    "b_2010 = 0 by construction (se and CI are 0 in the table, not estimated).\n"
    "Unit: share of report tokens = dictionary tokens / total tokens (proportion units).\n"
    "Pre-trend criterion in plan.md point 2: the pre-period coefficients (2007, 2008, 2009) are the test.\n"
    f"Joint zero test 2007-2009: F({w_pre['df1']},{w_pre['df2']})={w_pre['F']:.3f}, p={w_pre['p']:.4f}.\n"
    f"Joint equality test 2007=2008=2009: F({w_eq['df1']},{w_eq['df2']})={w_eq['F']:.3f}, p={w_eq['p']:.4f}.\n"
    f"Joint zero test 2011-2017: F({w_post['df1']},{w_post['df2']})={w_post['F']:.3f}, p={w_post['p']:.4f}.\n"
    + drift + "\n"
)
pd.DataFrame([w_pre, w_eq, w_post])[["test", "terms", "F", "df1", "df2", "p"]].to_csv(
    f"{OUT}/m2_joint_tests.csv", index=False, float_format="%.10g")
with open(f"{OUT}/m2_event_study.txt", "w") as fh:
    fh.write(notes + "\n")
    for _, r in tab.iterrows():
        if r["term"] == "reference_2010":
            fh.write(f"{int(r.year)}  (reference, coefficient set to 0)\n")
        else:
            fh.write(fmt_row(r.to_dict()) + "\n")
    fh.write(f"\n{w_pre}\n{w_eq}\n{w_post}\n")

# ---------------- figure ----------------
fig, ax = plt.subplots(figsize=(7.2, 4.4))
se_col = "se_cr1"
ax.axhline(0, color="black", lw=0.8)
ax.axvline(REF + 0.5, color="grey", ls="--", lw=0.9)
ax.text(REF + 0.58, 0.088, "law enacted (2011)", fontsize=8, color="grey", va="top")
est = tab.coef.to_numpy()
lo = tab.ci_lo_cr1.to_numpy()
hi = tab.ci_hi_cr1.to_numpy()
ax.errorbar(tab.year, est, yerr=[est - lo, hi - est], fmt="o", color="#1f4e79",
            ecolor="#1f4e79", elinewidth=1.2, capsize=3, ms=4.5, label="DiD estimate, 95% CI")
ax.plot([REF], [0], marker="o", mfc="white", mec="#1f4e79", ms=5)
ax.annotate("2010 = 0 (reference)", (REF, 0), textcoords="offset points", xytext=(8, -17), fontsize=8)
ax.set_xlabel("year")
ax.set_ylabel("Italy x year coefficient\n(relative to 2010, share of tokens)")
ax.set_xticks(YEARS)
ax.set_xticklabels([str(y) for y in YEARS], rotation=0, fontsize=8)
ax.set_title("Event study: gender-equality share of report text, Italy vs Greece")
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(f"{OUT}/m2_event_study.png", dpi=200)
plt.close(fig)

print(tab[["year", "coef", "se_cr1", "ci_lo_cr1", "ci_hi_cr1", "p_cr1_tG1"]].to_string(index=False))
print(w_pre)
print(w_eq)
print(w_post)

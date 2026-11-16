"""05 — assemble the result tables that summary.md quotes, from the CSVs in this folder.

Reads only files written by scripts 00-04 in results/agent_run_deepseek/.
Writes results/agent_run_deepseek/tables.md.
"""

import os
import pandas as pd

OUT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/results/agent_run_deepseek"


def fmt(r, term_col="term"):
    return (f"{r['coef']:+.4f} ({r['se_cr1']:.4f}) "
            f"[{r['ci_lo_cr1']:+.4f}, {r['ci_hi_cr1']:+.4f}] "
            f"{r['p_cr1_tG1']:.3f} {int(r['N'])} {int(r['clusters'])}")


def tab(rows, path):
    lines = ["| model | term | coef (SE CR1) | 95% CI | effect, pp | p | N | firms |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['model']} | `{r['term']}` | "
                     f"{r['coef']:+.4f} ({r['se_cr1']:.4f}) | "
                     f"[{r['ci_lo_cr1']:+.4f}, {r['ci_hi_cr1']:+.4f}] | "
                     f"{100*r['coef']:+.2f} | {r['p_cr1_tG1']:.3f} | {int(r['N'])} | {int(r['clusters'])} |")
    md = "\n".join(lines) + f"\n\nSource: `results/agent_run_deepseek/{os.path.basename(path)}`.\n"
    return md


m0 = pd.read_csv(f"{OUT}/m0_basic_did.csv")
m1 = pd.read_csv(f"{OUT}/m1_main.csv")
m2 = pd.read_csv(f"{OUT}/m2_event_study.csv")
m2j = pd.read_csv(f"{OUT}/m2_joint_tests.csv")
m3 = pd.read_csv(f"{OUT}/m3_robustness.csv")
d = pd.read_csv(f"{OUT}/descriptives.csv")

parts = ["# Tables — agent_run_deepseek\n",
         "All coefficients are in proportion units of `prop_attn` "
         "(share of report tokens = dictionary tokens / total tokens). "
         "1 percentage point of report text = 0.01.\n",
         "Standard errors in parentheses, clustered by `companyid`, CR1 small-sample factor and "
         "t(G-1) critical values. N = firm-years, firms = clusters. "
         "The 'effect, pp' column is 100 x coef: percentage points of report text.\n"]

parts.append("\n## Table 0 — mean prop_attn by country and year\n")
piv = d.pivot(index="year_f", columns="country", values="mean_prop_attn")
npiv = d.pivot(index="year_f", columns="country", values="n")
lines = ["| year | Italy mean (n) | Greece mean (n) |", "|---|---|---|"]
for y in piv.index:
    lines.append(f"| {y} | {piv.loc[y, 'Italy']:.4f} ({int(npiv.loc[y,'Italy'])}) | "
                 f"{piv.loc[y, 'Greece']:.4f} ({int(npiv.loc[y,'Greece'])}) |")
parts.append("\n".join(lines) + "\n\nSource: `results/agent_run_deepseek/descriptives.csv`.\n")

parts.append("\n## Table 1 — M0 (2x2) and M1 (two-way FE)\n")
parts.append(tab(m0.to_dict("records"), "m0_basic_did.csv"))
parts.append(tab(m1.to_dict("records"), "m1_main.csv"))

parts.append("\n## Table 2 — M2 event study (2010 reference)\n")
r2 = m2.sort_values("year").to_dict("records")
lines = ["| year | coef (SE CR1) | 95% CI | effect, pp | p |", "|---|---|---|---|---|"]
for r in r2:
    if r["term"] == "reference_2010":
        lines.append(f"| {int(r['year'])} | 0 (reference) | — | 0 | — |")
    else:
        lines.append(f"| {int(r['year'])} | {r['coef']:+.4f} ({r['se_cr1']:.4f}) | "
                     f"[{r['ci_lo_cr1']:+.4f}, {r['ci_hi_cr1']:+.4f}] | {100*r['coef']:+.2f} | "
                     f"{r['p_cr1_tG1']:.3f} |")
parts.append("\n".join(lines) +
             "\n\nEach coefficient is the Italy-minus-Greece gap in that year relative to the same gap "
             "in 2010. Source: `results/agent_run_deepseek/m2_event_study.csv`.\n")
lines = ["| joint test | F | df | p |", "|---|---|---|---|"]
for r in m2j.to_dict("records"):
    lines.append(f"| {r['test']} | {r['F']:.3f} | ({int(r['df1'])}, {int(r['df2'])}) | {r['p']:.4f} |")
parts.append("\n".join(lines) + "\n\nSource: `results/agent_run_deepseek/m2_joint_tests.csv`.\n")

parts.append("\n## Table 3 — M3 robustness\n")
parts.append(tab(m3.to_dict("records"), "m3_robustness.csv"))

parts.append("\n## Standard-error convention check (all rows)\n")
lines = ["| model | term | SE CR1 | SE CR0 | p CR1+t(95) | p CR0+normal | CR1/CR0 var. factor |",
         "|---|---|---|---|---|---|---|"]
for df_ in (m0, m1, m3):
    for r in df_.to_dict("records"):
        lines.append(f"| {r['model']} | `{r['term']}` | {r['se_cr1']:.4f} | {r['se_cr0']:.4f} | "
                     f"{r['p_cr1_tG1']:.3f} | {r['p_cr0_normal']:.3f} | {r['ss_factor']:.3f} |")
parts.append("\n".join(lines) + "\n\nSource: the same CSV files (`se_cr0`, `p_cr0_normal`, `ss_factor` columns).\n")

with open(f"{OUT}/tables.md", "w") as fh:
    fh.write("\n".join(parts))
print(open(f"{OUT}/tables.md").read())

"""04 — M3, robustness.

(a) M1 + sustain control.
(b) Alternative post period: Post = 1[year_f >= 2012], full panel, two-way FE (and the 2x2 version).
(c) 2010 vs 2012 only (the plan's secondary question), 2x2 and two-way FE.
(d) Extra (not in plan, flagged in choices.md): M1 with the firm-specific quota date for treatment.

Writes m3_robustness.{csv,txt}; row counts go to run_log.txt and the txt.
"""

import numpy as np
import pandas as pd

from common import OUT, load, fit, row, save, fmt_row

df = load()
rows, notes = [], []
P = lambda s: (print(s), notes.append(s))

P("M3 ROW COUNTS")
P(f"  full panel: rows = {len(df)} (no rows dropped; every model on it uses all firm-years)")
sub = df[df.year_f.isin([2010, 2012])].copy()
P(f"  drop for the 2010-vs-2012 comparison: keep year_f in (2010, 2012) -> "
  f"dropped {len(df) - len(sub)} of {len(df)} rows; remaining {len(sub)} rows, "
  f"{sub.companyid.nunique()} firms")
P(f"  of the remaining rows: Italy {int((sub.italy == 1).sum())}, Greece {int((sub.italy == 0).sum())}")
P("  reason: the secondary question is defined on those two years only; no other row is excluded anywhere.")

# baseline M1, recomputed here so the comparison does not depend on another file
base = fit("prop_attn ~ did + C(companyid) + C(year_f)", df)
main = float(base["b"]["did"])
P(f"  baseline M1 re-estimated in this script: did = {main:+.5f}")

# (a) add sustain -----------------------------------------------------------------
fa = fit("prop_attn ~ did + sustain + C(companyid) + C(year_f)", df)
ra = row(fa, "did", "M3a M1 + sustain")
rs = row(fa, "sustain", "M3a M1 + sustain (control)")
rows += [ra, rs]

# (b) post = 2012 on the full panel ------------------------------------------------
fb1 = fit("prop_attn ~ did2012 + C(companyid) + C(year_f)", df)
fb2 = fit("prop_attn ~ italy * post2012", df)
rb1 = row(fb1, "did2012", "M3b FE, post=2012 (full panel)")
rb2 = row(fb2, "italy:post2012", "M3b 2x2, post=2012 (full panel)")
rows += [rb1, rb2, row(fb2, "italy", "M3b 2x2, post=2012 (Italy level)"),
         row(fb2, "post2012", "M3b 2x2, post=2012 (Post level)")]

# (c) 2010 vs 2012 only ------------------------------------------------------------
fc2 = fit("prop_attn ~ italy * post2012", sub)
fc1 = fit("prop_attn ~ did2012 + C(companyid) + C(year_f)", sub)
rc2 = row(fc2, "italy:post2012", "M3c 2x2, 2010 vs 2012 only")
rc1 = row(fc1, "did2012", "M3c FE, 2010 vs 2012 only")
rows += [rc2, rc1]

# why FE and 2x2 do not coincide exactly in the two-year subsample: firms observed in
# only one of the two years are fit perfectly by their own firm effect and drop out of
# the FE estimate but still enter the 2x2 cell means. Test on the balanced subset.
both = sub.groupby("companyid").year_f.nunique() == 2
bal = sub[sub.companyid.isin(both[both].index)]
fd_b = fit("prop_attn ~ did2012 + C(companyid) + C(year_f)", bal)
f2_b = fit("prop_attn ~ italy * post2012", bal)
diff_all = abs(rc1["coef"] - rc2["coef"])
diff_bal = abs(float(fd_b["b"]["did2012"]) - float(f2_b["b"]["italy:post2012"]))
P("")
P(f"  FE vs 2x2 in the two-year subsample: difference = {diff_all:.6f} on all {len(sub)} rows; "
  f"{diff_bal:.2e} on the {len(bal)} rows of firms observed in BOTH 2010 and 2012 "
  f"({int((~both).sum())} firms observed in only one of the two years are the source of the gap).")

# (d) firm-specific quota date ------------------------------------------------------
fd = fit("prop_attn ~ did_quota + C(companyid) + C(year_f)", df)
rd = row(fd, "did_quota", "M3d FE, quota-date treatment (extra)")
rows += [rd]
ident = float((df.did - df.did_quota).abs().max())
P("  M3d uses quota (the firm's own 0/1 policy indicator) instead of 1[year_f >= 2011]; the two "
  "columns differ only for companyid 58's missing 2011 row, so max|did - did_quota| = "
  f"{ident:.0e} and the estimates coincide: {rd['coef']:+.5f} vs M1 {main:+.5f}. "
  "This is a check that the plan's calendar-time Post and the data's quota variable agree.")

P("")
P("HEADLINE COMPARISON (proportion units; 0.01 = 1 percentage point of report text)")
for r in rows:
    P("  " + fmt_row(r))
P("")
P(f"  criterion 3 (does the effect vanish with sustain?): M1 = {main:+.5f}, "
  f"M3a = {ra['coef']:+.5f}, change = {ra['coef'] - main:+.5f}; still positive, p = {ra['p_cr1_tG1']:.3f}.")
P(f"  sustain itself: {rs['coef']:+.5f} (p = {rs['p_cr1_tG1']:.2e}), i.e. sustainability reports "
  "contain much more gender-equality text, but the DiD survives controlling for it.")
P("")
P("  small-sample correction note for M3c (2-year subsample, 96 firms):")
P(f"    CR1 factor here = {rc1['ss_factor']:.3f} (k = {rc1['k_params']} parameters, residual df = {rc1['N'] - rc1['k_params']}), "
  f"so CR1 SE = {rc1['se_cr1']:.5f} vs CR0 SE = {rc1['se_cr0']:.5f}.")
P(f"    p under CR1 + t(95) = {rc1['p_cr1_tG1']:.3f}; p under CR0 + normal = {rc1['p_cr0_normal']:.3f}. "
  "The verdict on M3c-FE depends on which convention is used; the 2x2 version (only 4 parameters) "
  "does not have this problem.")

notes_txt = (
    "M3 — robustness, all based on M1 (firm + year FE, SE clustered by companyid) unless stated.\n"
    "Unit: share of report tokens = dictionary tokens / total tokens.\n"
    "The question term in each row is in the 'term' column (did, did2012, did_quota or italy:post2012).\n"
    "Main CI: CR1 scaling + t(95); sensitivity: CR0 + normal (see choices.md). "
    "ss_factor is the CR1/CR0 variance ratio.\n\n"
    + "\n".join(notes)
)
t = save(rows, "m3_robustness.csv", notes_txt)
print()
print(t[["model", "term", "coef", "se_cr1", "ci_lo_cr1", "ci_hi_cr1", "p_cr1_tG1", "p_cr0_normal",
         "N", "clusters", "ss_factor"]].to_string(index=False))

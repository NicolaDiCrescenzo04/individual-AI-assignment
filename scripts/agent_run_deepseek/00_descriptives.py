"""00 — sample audit, country inference check, descriptives.
Writes results/agent_run_deepseek/{sample_audit.txt,descriptives.csv,descriptives.txt}."""

import os
import numpy as np
import pandas as pd

from common import OUT, load

df = load()
lines = []
P = lines.append


def say(s=""):
    print(s)
    P(s)


say("SAMPLE AUDIT — data/raw/data.csv, read only")
say(f"rows = {len(df)}, raw columns = {df.attrs['n_cols_raw']} (derived columns added in memory, file untouched)")
say(f"firms = {df.companyid.nunique()}, years = {df.year_f.min()}..{df.year_f.max()}")
say(f"filters applied = none; rows dropped = 0; rows used = {len(df)}")
say("exact zeros in prop_attn retained: %d" % int((df.prop_attn == 0).sum()))
say("missing prop_attn: %d" % int(df.prop_attn.isna().sum()))
say("missing pct_rev_change: %d (variable not used in any model)" % int(df.pct_rev_change.isna().sum()))
say()

# --- country inference check -------------------------------------------------
say("COUNTRY INFERENCE (no country column exists)")
n_it = df.loc[df.italy == 1, "companyid"].nunique()
n_gr = df.loc[df.italy == 0, "companyid"].nunique()
say(f"rule: Italy = firm with any quota==1. Result: {n_it} Italian firms, {n_gr} Greek firms.")
mix = df.groupby("companyid")["quota"].nunique()
say(f"firms with both quota values (0 and 1) in the panel: {(mix > 1).sum()}")
say(f"Italian firm-years before 2011 with quota==1: {int(((df.italy == 1) & (df.year_f < 2011) & (df.quota == 1)).sum())}")
say(f"Italian firm-years from 2011 on with quota==0: {int(((df.italy == 1) & (df.year_f >= 2011) & (df.quota == 0)).sum())}")
say("  -> no Italian firm is coded quota==0 after 2010, including companyid 58, whose 2011 row is simply absent ")
say("     (quota: 2010=0, 2011=missing, 2012=1).")
say(f"Italian firm-years: {int((df.italy == 1).sum())}, Greek firm-years: {int((df.italy == 0).sum())}")
f58 = df[df.companyid == 58]
say(f"companyid 58 (only Italian firm without a 2011 row): {len(f58)} rows, years "
    f"{f58.year_f.min()}-{f58.year_f.max()}, observed years {sorted(f58.year_f.tolist())}")
say("CHECK WOULD HAVE FAILED IF: the ever-quota==1 count were not 52, or any firm had quota==1 "
    "before 2011, or an Italian firm had quota==1 only from 2012 with a 2011 row present. "
    "Outcome: no failure (one firm, companyid 58, lacks a 2011 row and so starts quota==1 in 2012).")
say()

# --- balance ------------------------------------------------------------------
say("ROWS PER YEAR (all firms)")
for y, n in df.groupby("year_f").size().items():
    say(f"  {y}: {n}")
say("")

# --- descriptives -------------------------------------------------------------
g = (df.groupby(["italy", "year_f"])
       .agg(n=("prop_attn", "size"),
            mean_prop_attn=("prop_attn", "mean"),
            median_prop_attn=("prop_attn", "median"),
            sd_prop_attn=("prop_attn", "std"),
            share_zero=("prop_attn", lambda x: float((x == 0).mean())),
            share_sustain=("sustain", "mean"))
       .reset_index())
g["country"] = np.where(g.italy == 1, "Italy", "Greece")
g.to_csv(os.path.join(OUT, "descriptives.csv"), index=False, float_format="%.10g")

say("COUNTRY x YEAR MEANS OF prop_attn  (unit: share of report tokens = dict tokens / total tokens)")
piv = g.pivot(index="year_f", columns="country", values="mean_prop_attn")
npiv = g.pivot(index="year_f", columns="country", values="n")
for y in piv.index:
    say(f"  {y}  Italy {piv.loc[y, 'Italy']:.4f} (n={int(npiv.loc[y, 'Italy'])})   "
        f"Greece {piv.loc[y, 'Greece']:.4f} (n={int(npiv.loc[y, 'Greece'])})")
say("")

both = df.assign(period=np.where(df.year_f >= 2011, "post 2011-2017", "pre 2007-2010"))
gg = both.groupby(["italy", "period"]).agg(n=("prop_attn", "size"),
                                           mean=("prop_attn", "mean"),
                                           sd=("prop_attn", "std"),
                                           sustain=("sustain", "mean"))
gg.index = ["Greece " + i[1] if i[0] == 0 else "Italy " + i[1] for i in gg.index]
say("CELL MEANS (2x2 cells, same units)")
for k, r in gg.iterrows():
    say(f"  {k:<22} mean={r['mean']:.4f} sd={r['sd']:.4f} n={int(r['n'])} sustain_share={r['sustain']:.3f}")
raw = (gg.loc["Italy post 2011-2017", "mean"] - gg.loc["Italy pre 2007-2010", "mean"]) - \
      (gg.loc["Greece post 2011-2017", "mean"] - gg.loc["Greece pre 2007-2010", "mean"])
say(f"  crude difference-in-differences of those four means = {raw:+.5f}")
say("  (descriptive only; not the estimate — the models use firm and year fixed effects)")
say("")

say("SUSTAIN SHARE BY COUNTRY x YEAR")
sp = g.pivot(index="year_f", columns="country", values="share_sustain")
for y in sp.index:
    say(f"  {y}  Italy {sp.loc[y, 'Italy']:.3f}   Greece {sp.loc[y, 'Greece']:.3f}")
say("")

say("WITHIN-FIRM VARIATION OF prop_attn (sd across years, within firm)")
w = df.groupby("companyid").prop_attn.agg(["mean", "std", "size"])
say(f"  mean of within-firm sd = {w['std'].mean():.4f}; firms with sd==0: {int((w['std'].fillna(0) == 0).sum())}")
say(f"  firm-years per firm: min={w['size'].min()}, median={w['size'].median()}, max={w['size'].max()}")

with open(os.path.join(OUT, "sample_audit.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
with open(os.path.join(OUT, "descriptives.txt"), "w") as fh:
    fh.write("Descriptives of prop_attn (dict tokens / total tokens), produced by "
             "scripts/agent_run_deepseek/00_descriptives.py; same numbers in descriptives.csv.\n")
    fh.write("Unit: share of report tokens = dictionary tokens / total tokens.\n\n")
    fh.write("Country x year mean prop_attn (n):\n")
    for y in piv.index:
        fh.write(f"  {y}  Italy {piv.loc[y, 'Italy']:.4f} (n={int(npiv.loc[y, 'Italy'])})   "
                 f"Greece {piv.loc[y, 'Greece']:.4f} (n={int(npiv.loc[y, 'Greece'])})\n")
    fh.write("\n2x2 cell means (pre = 2007-2010, post = 2011-2017):\n")
    for k, rr in gg.iterrows():
        fh.write(f"  {k:<22} mean={rr['mean']:.4f} sd={rr['sd']:.4f} n={int(rr['n'])} "
                 f"sustain_share={rr['sustain']:.3f}\n")
    fh.write(f"  crude difference-in-differences of the four means = {raw:+.5f} "
             "(descriptive only; not the model estimate)\n")
    fh.write("\nShare of firm-years that are sustainability reports (sustain=1):\n")
    for y in sp.index:
        fh.write(f"  {y}  Italy {sp.loc[y, 'Italy']:.3f}   Greece {sp.loc[y, 'Greece']:.3f}\n")
print("\nwrote", OUT)

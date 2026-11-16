"""
make_data_readme_stats.py

Descriptive inspection of data/raw/data.csv for data/README.md.
No modeling, no regressions, no interpretation — counts and ranges only.

Output: results/data_readme_stats.txt
Every number quoted in data/README.md comes from that output file.
"""

from pathlib import Path

import pandas as pd

RAW = Path("data/raw/data.csv")
OUT = Path("results/data_readme_stats.txt")

lines = []


def p(text=""):
    print(text)
    lines.append(text)


df = pd.read_csv(RAW)

p("Descriptive inspection of data/raw/data.csv")
p("Script: scripts/make_data_readme_stats.py (no filters, merges or drops applied)")
p()

# ---------------------------------------------------------------- shape ----
p("## Shape")
p(f"rows, columns: {df.shape[0]}, {df.shape[1]}")
p("Reason row count is unchanged throughout: no filter, merge or drop was applied.")
p()

# ---------------------------------------------------------------- dtypes ---
p("## Dtypes as stored in the file")
p(df.dtypes.to_string())
p()

# ---------------------------------------------------------------- head -----
p("## Head (first 5 rows)")
p(df.head(5).to_string())
p()

# ---------------------------------------------------------------- missing --
p("## Missing values per column")
p(df.isna().sum().to_string())
p()

# ---------------------------------------------------------------- ranges ---
p("## Ranges / value counts")
p(f"year_f: min={df['year_f'].min()}, max={df['year_f'].max()}, unique={df['year_f'].nunique()}")
p(f"company: min={df['company'].min()}, max={df['company'].max()}, unique={df['company'].nunique()}")
p(f"companyid: min={df['companyid'].min()}, max={df['companyid'].max()}, unique={df['companyid'].nunique()}")
p(f"quota: values={df['quota'].value_counts().sort_index().to_dict()}")
p(f"sustain: values={df['sustain'].value_counts().sort_index().to_dict()}")
p(f"year: values={sorted(df['year'].unique())}")

obs = df["pct_rev_change"].dropna()
p(f"pct_rev_change: n_observed={len(obs)}, min={obs.min():.2f}, max={obs.max():.2f}, "
  f"mean={obs.mean():.4f}, median={obs.median():.4f}")

pa = df["prop_attn"]
p(f"prop_attn: n_observed={len(pa)}, min={pa.min():.4f}, max={pa.max():.4f}, "
  f"mean={pa.mean():.4f}, median={pa.median():.4f}, exactly_zero={(pa == 0).sum()}")
p()

# ---------------------------------------------------------------- panel ----
p("## Panel integrity")
p(f"duplicate (companyid, year) rows: {df.duplicated(['companyid', 'year']).sum()}")
p(f"duplicate (company, year_f) rows: {df.duplicated(['company', 'year_f']).sum()}")
p(f"company -> single companyid for all rows: {(df.groupby('company')['companyid'].nunique() == 1).all()}")
p(f"companyid -> single company for all rows: {(df.groupby('companyid')['company'].nunique() == 1).all()}")
p()

p("## year index mapping (year vs year_f)")
mapping = df.groupby("year_f")["year"].unique()
consistent = all(len(v) == 1 for v in mapping)
p(f"each year_f maps to exactly one year index: {consistent}")
for yf, idx in mapping.items():
    p(f"  {yf}: {sorted(idx)}")
p()

p("## Observations per firm")
spans = df.groupby("companyid").agg(first=("year_f", "min"), last=("year_f", "max"), n=("year_f", "size"))
spans["expected"] = spans["last"] - spans["first"] + 1
gaps = spans[spans["n"] != spans["expected"]]
p(spans["n"].describe().to_string())
p(f"firms with non-contiguous year_f span (gaps): {len(gaps)} of {len(spans)}")
p()

# ---------------------------------------------------------------- quota ----
p("## quota by calendar year (row counts)")
qt = df.groupby("year_f")["quota"].agg(
    n_rows="size", n_quota1=lambda s: int((s == 1).sum()), n_quota0=lambda s: int((s == 0).sum())
)
p(qt.to_string())
p()

first_q1 = df[df["quota"] == 1].groupby("companyid")["year_f"].min()
p("## quota rule vs metadata")
p(f"firms ever quota=1: {len(first_q1)}; firms never quota=1: {df['companyid'].nunique() - len(first_q1)}")
p(f"first quota=1 year across firms: min={first_q1.min()}, max={first_q1.max()}")
late = first_q1[first_q1 > 2011]
p(f"firms whose first quota=1 year is after 2011: {list(late.items())}")
for cid in late.index:
    sub = df[df["companyid"] == cid].sort_values("year_f")
    p(f"  firm {cid}: rows for year_f {list(sub['year_f'])}")
    p(f"  -> explanation: firm has no 2011 observation; first row after 2010 is {sub[sub['year_f'] > 2010]['year_f'].min()}")
p()

# ------------------------------------------------------ missing revenue ----
p("## Missing pct_rev_change decomposition")
df_sorted = df.sort_values(["companyid", "year_f"])
first_flag = df_sorted.groupby("companyid").cumcount() == 0
total_missing = int(df_sorted["pct_rev_change"].isna().sum())
first_missing = int(df_sorted.loc[first_flag, "pct_rev_change"].isna().sum())
n_first = int(first_flag.sum())
interior_missing = total_missing - first_missing
p(f"total missing: {total_missing} of {len(df_sorted)}")
p(f"missing on firm's first observed year (no prior-year revenue): {first_missing} of {n_first} first rows")
p(f"missing on later rows (interior gaps): {interior_missing}")
p()

# ------------------------------- non-first rows vs consecutive-year transitions ----
p("## Non-first firm rows vs consecutive-year transitions")
prev_year = df_sorted.groupby("companyid")["year_f"].shift(1)
nonfirst = ~first_flag
follows_gap = nonfirst & (prev_year != df_sorted["year_f"] - 1)
consecutive = nonfirst & (prev_year == df_sorted["year_f"] - 1)
miss = df_sorted["pct_rev_change"].isna()
p(f"non-first firm rows: {int(nonfirst.sum())}")
p(f"rows following a missing year (prior year_f != year_f - 1): {int(follows_gap.sum())}")
p(f"consecutive-year transitions (prior year_f == year_f - 1): {int(consecutive.sum())}")
p(f"missing pct_rev_change on non-first firm rows: {int((miss & nonfirst).sum())}")
p(f"missing pct_rev_change on rows following a missing year: {int((miss & follows_gap).sum())}")
p(f"missing pct_rev_change on consecutive-year transitions: {int((miss & consecutive).sum())}")
p()

# ---------------------------------------------------------------- write ----
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines) + "\n")
print(f"\nSaved: {OUT}")

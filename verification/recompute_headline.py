"""
Headline numbers recomputed by hand, without the agent.

Written outside OpenCode, on purpose kept short and with a different
library for the fixed effects (linearmodels PanelOLS instead of statsmodels
with dummies), so it doesn't share code or choices with the agent's scripts.
Run from the repo root: uv run python verification/recompute_headline.py
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from linearmodels.panel import PanelOLS

df = pd.read_csv("data/raw/data.csv")
df["companyid"] = df["companyid"].astype(int)
df["quota"] = df["quota"].astype(int)
df["italy"] = df.groupby("companyid")["quota"].transform("max")
df["post"] = (df["year_f"] >= 2011).astype(int)
print("rows", len(df), "firms", df.companyid.nunique(),
      "italian firms", df.groupby("companyid").italy.first().sum())
print("quota == italy*post on every row:", (df.quota == df.italy * df.post).all())

# raw 2x2 means: the DiD by hand
m = df.groupby(["italy", "post"]).prop_attn.mean()
did_means = (m[1, 1] - m[1, 0]) - (m[0, 1] - m[0, 0])
print(f"DiD from the four means: {did_means:.6f}")

# M0 with statsmodels (should equal the DiD from the means)
m0 = smf.ols("prop_attn ~ italy * post", df).fit(
    cov_type="cluster", cov_kwds={"groups": df.companyid})
print(f"M0 beta {m0.params['italy:post']:.6f}  SE {m0.bse['italy:post']:.6f}")

# M1 with linearmodels, entity and time effects absorbed
p = df.set_index(["companyid", "year_f"])
m1 = PanelOLS.from_formula("prop_attn ~ quota + EntityEffects + TimeEffects", p).fit(
    cov_type="clustered", cluster_entity=True)
print(f"M1 beta {m1.params['quota']:.6f}  SE {m1.std_errors['quota']:.6f} (linearmodels default)")

# M1 with the correction switched off, to compare with the agent's 'raw CRV1'
m1_raw = smf.ols("prop_attn ~ quota + C(companyid) + C(year_f)", df).fit(
    cov_type="cluster", cov_kwds={"groups": df.companyid, "use_correction": False})
print(f"M1 SE with no small-sample correction (statsmodels): {m1_raw.bse['quota']:.6f}")

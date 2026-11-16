# Tables — agent_run_deepseek

All coefficients are in proportion units of `prop_attn` (share of report tokens = dictionary tokens / total tokens). 1 percentage point of report text = 0.01.

Standard errors in parentheses, clustered by `companyid`, CR1 small-sample factor and t(G-1) critical values. N = firm-years, firms = clusters. The 'effect, pp' column is 100 x coef: percentage points of report text.


## Table 0 — mean prop_attn by country and year

| year | Italy mean (n) | Greece mean (n) |
|---|---|---|
| 2007 | 0.0552 (39) | 0.0449 (32) |
| 2008 | 0.0589 (46) | 0.0620 (40) |
| 2009 | 0.0476 (52) | 0.0605 (42) |
| 2010 | 0.0506 (52) | 0.0504 (42) |
| 2011 | 0.0739 (51) | 0.0667 (42) |
| 2012 | 0.0781 (50) | 0.0451 (41) |
| 2013 | 0.0857 (50) | 0.0496 (43) |
| 2014 | 0.0740 (46) | 0.0337 (39) |
| 2015 | 0.0825 (45) | 0.0452 (40) |
| 2016 | 0.0821 (44) | 0.0391 (42) |
| 2017 | 0.1094 (44) | 0.0468 (40) |

Source: `results/agent_run_deepseek/descriptives.csv`.


## Table 1 — M0 (2x2) and M1 (two-way FE)

| model | term | coef (SE CR1) | 95% CI | effect, pp | p | N | firms |
|---|---|---|---|---|---|---|---|
| M0 2x2 DiD (pooled OLS) | `italy:post` | +0.0388 (0.0116) | [+0.0158, +0.0618] | +3.88 | 0.001 | 962 | 96 |
| M0 2x2 DiD (Italy level) | `italy` | -0.0022 (0.0164) | [-0.0347, +0.0303] | -0.22 | 0.893 | 962 | 96 |
| M0 2x2 DiD (Post level) | `post` | -0.0082 (0.0085) | [-0.0250, +0.0086] | -0.82 | 0.335 | 962 | 96 |
| M0 2x2 DiD (intercept) | `Intercept` | +0.0550 (0.0118) | [+0.0316, +0.0783] | +5.50 | 0.000 | 962 | 96 |

Source: `results/agent_run_deepseek/m0_basic_did.csv`.

| model | term | coef (SE CR1) | 95% CI | effect, pp | p | N | firms |
|---|---|---|---|---|---|---|---|
| M1 two-way FE DiD | `did` | +0.0395 (0.0115) | [+0.0167, +0.0622] | +3.95 | 0.001 | 962 | 96 |

Source: `results/agent_run_deepseek/m1_main.csv`.


## Table 2 — M2 event study (2010 reference)

| year | coef (SE CR1) | 95% CI | effect, pp | p |
|---|---|---|---|---|
| 2007 | -0.0055 (0.0169) | [-0.0390, +0.0280] | -0.55 | 0.745 |
| 2008 | -0.0080 (0.0112) | [-0.0302, +0.0141] | -0.80 | 0.474 |
| 2009 | -0.0138 (0.0106) | [-0.0348, +0.0072] | -1.38 | 0.194 |
| 2010 | 0 (reference) | — | 0 | — |
| 2011 | +0.0060 (0.0120) | [-0.0179, +0.0299] | +0.60 | 0.618 |
| 2012 | +0.0305 (0.0136) | [+0.0036, +0.0575] | +3.05 | 0.027 |
| 2013 | +0.0341 (0.0113) | [+0.0117, +0.0565] | +3.41 | 0.003 |
| 2014 | +0.0346 (0.0159) | [+0.0031, +0.0662] | +3.46 | 0.032 |
| 2015 | +0.0335 (0.0166) | [+0.0004, +0.0665] | +3.35 | 0.047 |
| 2016 | +0.0377 (0.0150) | [+0.0079, +0.0674] | +3.77 | 0.014 |
| 2017 | +0.0552 (0.0202) | [+0.0150, +0.0953] | +5.52 | 0.008 |

Each coefficient is the Italy-minus-Greece gap in that year relative to the same gap in 2010. Source: `results/agent_run_deepseek/m2_event_study.csv`.

| joint test | F | df | p |
|---|---|---|---|
| joint test: 2007-2009 interaction coefficients all zero (pre-trends) | 0.573 | (3, 95) | 0.6342 |
| joint test: pre-period coefficients equal (2007=2008=2009) | 0.195 | (2, 95) | 0.8228 |
| joint test: 2011-2017 interaction coefficients all zero | 2.123 | (7, 95) | 0.0483 |

Source: `results/agent_run_deepseek/m2_joint_tests.csv`.


## Table 3 — M3 robustness

| model | term | coef (SE CR1) | 95% CI | effect, pp | p | N | firms |
|---|---|---|---|---|---|---|---|
| M3a M1 + sustain | `did` | +0.0264 (0.0096) | [+0.0074, +0.0455] | +2.64 | 0.007 | 962 | 96 |
| M3a M1 + sustain (control) | `sustain` | +0.1151 (0.0127) | [+0.0899, +0.1403] | +11.51 | 0.000 | 962 | 96 |
| M3b FE, post=2012 (full panel) | `did2012` | +0.0415 (0.0124) | [+0.0169, +0.0660] | +4.15 | 0.001 | 962 | 96 |
| M3b 2x2, post=2012 (full panel) | `italy:post2012` | +0.0419 (0.0125) | [+0.0171, +0.0668] | +4.19 | 0.001 | 962 | 96 |
| M3b 2x2, post=2012 (Italy level) | `italy` | -0.0002 (0.0166) | [-0.0332, +0.0328] | -0.02 | 0.990 | 962 | 96 |
| M3b 2x2, post=2012 (Post level) | `post2012` | -0.0141 (0.0097) | [-0.0333, +0.0051] | -1.41 | 0.148 | 962 | 96 |
| M3c 2x2, 2010 vs 2012 only | `italy:post2012` | +0.0327 (0.0131) | [+0.0067, +0.0587] | +3.27 | 0.014 | 185 | 96 |
| M3c FE, 2010 vs 2012 only | `did2012` | +0.0324 (0.0192) | [-0.0057, +0.0705] | +3.24 | 0.094 | 185 | 96 |
| M3d FE, quota-date treatment (extra) | `did_quota` | +0.0395 (0.0115) | [+0.0167, +0.0622] | +3.95 | 0.001 | 962 | 96 |

Source: `results/agent_run_deepseek/m3_robustness.csv`.


## Standard-error convention check (all rows)

| model | term | SE CR1 | SE CR0 | p CR1+t(95) | p CR0+normal | CR1/CR0 var. factor |
|---|---|---|---|---|---|---|
| M0 2x2 DiD (pooled OLS) | `italy:post` | 0.0116 | 0.0115 | 0.001 | 0.001 | 1.014 |
| M0 2x2 DiD (Italy level) | `italy` | 0.0164 | 0.0163 | 0.893 | 0.892 | 1.014 |
| M0 2x2 DiD (Post level) | `post` | 0.0085 | 0.0084 | 0.335 | 0.329 | 1.014 |
| M0 2x2 DiD (intercept) | `Intercept` | 0.0118 | 0.0117 | 0.000 | 0.000 | 1.014 |
| M1 two-way FE DiD | `did` | 0.0115 | 0.0108 | 0.001 | 0.000 | 1.136 |
| M3a M1 + sustain | `did` | 0.0096 | 0.0090 | 0.007 | 0.003 | 1.137 |
| M3a M1 + sustain (control) | `sustain` | 0.0127 | 0.0119 | 0.000 | 0.000 | 1.137 |
| M3b FE, post=2012 (full panel) | `did2012` | 0.0124 | 0.0116 | 0.001 | 0.000 | 1.136 |
| M3b 2x2, post=2012 (full panel) | `italy:post2012` | 0.0125 | 0.0124 | 0.001 | 0.001 | 1.014 |
| M3b 2x2, post=2012 (Italy level) | `italy` | 0.0166 | 0.0165 | 0.990 | 0.990 | 1.014 |
| M3b 2x2, post=2012 (Post level) | `post2012` | 0.0097 | 0.0096 | 0.148 | 0.142 | 1.014 |
| M3c 2x2, 2010 vs 2012 only | `italy:post2012` | 0.0131 | 0.0129 | 0.014 | 0.011 | 1.027 |
| M3c FE, 2010 vs 2012 only | `did2012` | 0.0192 | 0.0131 | 0.094 | 0.014 | 2.137 |
| M3d FE, quota-date treatment (extra) | `did_quota` | 0.0115 | 0.0108 | 0.001 | 0.000 | 1.136 |

Source: the same CSV files (`se_cr0`, `p_cr0_normal`, `ss_factor` columns).

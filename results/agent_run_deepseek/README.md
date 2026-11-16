# results/agent_run_deepseek — file map

Run of the whole of `plan.md` by one agent (`DeepSeek V4.1 Flash Free`) without interaction.
Reproduce with `bash scripts/agent_run_deepseek/run_all.sh` (reads `data/raw/data.csv` only).

| file | made by | what it is |
|---|---|---|
| `sample_audit.txt` | `00_descriptives.py` | row counts, country inference check with its falsification condition, firm 58 |
| `descriptives.csv`, `descriptives.txt` | `00_descriptives.py` | mean/median/sd/zero share/sustain share of `prop_attn` by country × year |
| `m0_basic_did.csv/.txt` | `01_m0.py` | M0 2×2 DiD, all terms |
| `m1_main.csv/.txt` | `02_m1.py` | M1 two-way FE DiD, plus `linearmodels` cross-check |
| `m2_event_study.csv/.txt`, `m2_event_study.png` | `03_m2.py` | M2 event study, 2010 reference, 95% CIs |
| `m2_joint_tests.csv` | `03_m2.py` | joint zero test on 2007–2009 and 2011–2017, equality test on 2007–2009 |
| `m3_robustness.csv/.txt` | `04_m3.py` | M3a `sustain`, M3b post=2012, M3c 2010 vs 2012, M3d quota timing |
| `tables.md` | `05_tables.py` | all tables above assembled, with effects in percentage points |
| `summary.md` | written after the run | answer, year-by-year reading, the three falsification criteria, formula check |
| `choices.md` | written after the run | every choice not specified in `plan.md`, one line of justification each |
| `log_*.txt` | each script's stdout | the printed audit trail (row counts, checks, differences) |
| `run_log.txt` | `run_all.sh` | date, interpreter, seed, note that no model/API calls are made |

All standard errors are clustered by `companyid`. `se_cr1` uses the factor
`G/(G-1)·(N-1)/(N-k)` and `t(G-1)` critical values (main); `se_cr0` is the same sandwich with no
small-sample factor and normal critical values (sensitivity). `ss_factor` is the variance ratio
between the two.

Descriptive inspection of data/raw/data.csv
Script: scripts/make_data_readme_stats.py (no filters, merges or drops applied)

## Shape
rows, columns: 962, 8
Reason row count is unchanged throughout: no filter, merge or drop was applied.

## Dtypes as stored in the file
year_f              int64
company             int64
quota             float64
sustain             int64
pct_rev_change    float64
prop_attn         float64
companyid         float64
year              float64

## Head (first 5 rows)
   year_f  company  quota  sustain  pct_rev_change  prop_attn  companyid  year
0    2007   101248    0.0        0             NaN   0.016184        1.0   1.0
1    2008   101248    0.0        0        8.519650   0.000000        1.0   2.0
2    2009   101248    0.0        0        0.880199   0.000000        1.0   3.0
3    2010   101248    0.0        0       -8.718902   0.018467        1.0   4.0
4    2011   101248    0.0        0      -12.717373   0.018776        1.0   5.0

## Missing values per column
year_f              0
company             0
quota               0
sustain             0
pct_rev_change    201
prop_attn           0
companyid           0
year                0

## Ranges / value counts
year_f: min=2007, max=2017, unique=11
company: min=101248, max=499776, unique=96
companyid: min=1.0, max=96.0, unique=96
quota: values={0.0: 632, 1.0: 330}
sustain: values={0: 610, 1: 352}
year: values=[np.float64(1.0), np.float64(2.0), np.float64(3.0), np.float64(4.0), np.float64(5.0), np.float64(6.0), np.float64(7.0), np.float64(8.0), np.float64(9.0), np.float64(10.0), np.float64(11.0)]
pct_rev_change: n_observed=761, min=-92.90, max=958.65, mean=4.5188, median=2.2478
prop_attn: n_observed=962, min=0.0000, max=0.4506, mean=0.0618, median=0.0141, exactly_zero=336

## Panel integrity
duplicate (companyid, year) rows: 0
duplicate (company, year_f) rows: 0
company -> single companyid for all rows: True
companyid -> single company for all rows: True

## year index mapping (year vs year_f)
each year_f maps to exactly one year index: True
  2007: [np.float64(1.0)]
  2008: [np.float64(2.0)]
  2009: [np.float64(3.0)]
  2010: [np.float64(4.0)]
  2011: [np.float64(5.0)]
  2012: [np.float64(6.0)]
  2013: [np.float64(7.0)]
  2014: [np.float64(8.0)]
  2015: [np.float64(9.0)]
  2016: [np.float64(10.0)]
  2017: [np.float64(11.0)]

## Observations per firm
count    96.000000
mean     10.020833
std       1.458039
min       5.000000
25%       9.000000
50%      11.000000
75%      11.000000
max      11.000000
firms with non-contiguous year_f span (gaps): 22 of 96

## quota by calendar year (row counts)
        n_rows  n_quota1  n_quota0
year_f                            
2007        71         0        71
2008        86         0        86
2009        94         0        94
2010        94         0        94
2011        93        51        42
2012        91        50        41
2013        93        50        43
2014        85        46        39
2015        85        45        40
2016        86        44        42
2017        84        44        40

## quota rule vs metadata
firms ever quota=1: 52; firms never quota=1: 44
first quota=1 year across firms: min=2011, max=2012
firms whose first quota=1 year is after 2011: [(58.0, 2012)]
  firm 58.0: rows for year_f [2008, 2009, 2010, 2012, 2013]
  -> explanation: firm has no 2011 observation; first row after 2010 is 2012

## Missing pct_rev_change decomposition
total missing: 201 of 962
missing on firm's first observed year (no prior-year revenue): 96 of 96 first rows
missing on later rows (interior gaps): 105

## Non-first firm rows vs consecutive-year transitions
non-first firm rows: 866
rows following a missing year (prior year_f != year_f - 1): 27
consecutive-year transitions (prior year_f == year_f - 1): 839
missing pct_rev_change on non-first firm rows: 105
missing pct_rev_change on rows following a missing year: 8
missing pct_rev_change on consecutive-year transitions: 97


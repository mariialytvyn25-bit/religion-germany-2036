# Variables, coding and method

Codes follow the WVS Time Series 1981-2022 Variables Report v5.0. The labels found in the data are listed in `results/tables/value_labels_germany.csv`.

| Concept | Variable | Counted as 1 | Counted as 0 | Missing |
|---|---|---|---|---|
| Believing | F050 "Believe in: God" | 1 Yes | 0 No | negative codes |
| Belonging | F025 Religious denomination | 1-9 (any denomination, including non-Christian) | 0 Do not belong | negative codes |
| Practice | F028 Attendance at religious services | 1-3 (at least once a month) | 4-8 | negative codes |

Other variables: S003 = 276 (Germany), S020 survey year, S017 weight, X002 year of birth (10-year cohorts; born before 1930 pooled), X048WVS region (East/West).

## Corrections
- **East/West weights, 1997 and 2006.** With the supplied weight the East was 50% of respondents (Berlin excluded where coded separately). East and West were re-weighted to Destatis population shares: 18.7% (1997) and 16.8% (2006). These are shares of the whole population, used as an approximation for adults. See `results/tables/weight_adjustment.csv`.
- **Attendance, 2006.** 40% of answers are missing: 90% among people without a denomination and 1% among members. The 2006 attendance figure is therefore excluded. See `results/tables/practice_missing_check.csv`.
- **Belief in God, 2006.** No valid answers for Germany, so believing has three surveys.

## Method
- Shares are weighted and use valid answers only. Cells with fewer than 50 valid answers are not reported.
- Model A (trend): straight line in log-odds over survey years.
- Model B (cohort replacement): each birth cohort keeps its average level over the training surveys; the adult age structure of the latest training survey is moved forward. Cohorts not yet observed get the level of the youngest observed cohort.
- Back-test: a later survey is predicted from earlier surveys only. Because the series is short, some predictions rest on only two surveys.
- 2036 range: lowest to highest of the two models, widened on both sides by the mean absolute back-test error. It is **not** a probability interval.

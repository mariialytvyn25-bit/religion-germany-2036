# Religion in Germany, 2036: believing, belonging, practising

Individual homework, Sociology, Kyiv School of Economics. Author: Mariia Lytvyn.

## 1. Introduction and question
What will religion in Germany look like in 2036: who will believe, who will belong and who will practise? The three are measured separately because they need not move together (Davie's "believing without belonging"). Germany is a useful case because West and East had very different religious histories, including state-promoted secularism in the former GDR.

My own forecast, written before the data analysis, is in [`MY_FORECAST.md`](MY_FORECAST.md) and has not been edited.

## 2. Data
World Values Survey Time Series 1981-2022, **version 5.0**, Germany only (7,664 respondents; surveys dated 1997, 2006, 2013, 2018). Details and citation: [`data/README.md`](data/README.md).

The assignment refers to the joint EVS/WVS file. **Only the WVS part is used here**: the EVS trend file (ZA7503) could not be read. The series is therefore shorter than it could have been.

| Concept | Measure (share of valid answers) |
|---|---|
| Believing | believes in God (F050) |
| Belonging | has a religious denomination (F025) |
| Practice | attends religious services at least monthly (F028) |

Coding, corrections and models: [`docs/variables.md`](docs/variables.md).

## 3. Results by survey wave (weighted %)
| Survey year | Believing | Belonging | Practice |
|---|---|---|---|
| 1997 | 65.8 | 67.6 | 21.7 |
| 2006 | not available | 75.0 | excluded |
| 2013 | 65.1 | 68.9 | 19.6 |
| 2018 | 59.3 | 64.9 | 19.1 |

The 2006 belonging value is unusually high (West: 87%, against 78% in 1997 and 2013). I cannot explain it from these data, so I treat it with caution.

## 4. Results by birth cohort (2018 survey, weighted %)
| Born | Believing | Belonging | Practice |
|---|---|---|---|
| 1930s | 77.5 | 75.0 | 35.9 |
| 1940s | 59.9 | 65.5 | 22.3 |
| 1950s | 58.6 | 59.4 | 16.7 |
| 1960s | 60.0 | 61.4 | 18.8 |
| 1970s | 59.9 | 67.6 | 19.7 |
| 1980s | 56.1 | 63.2 | 17.5 |
| 1990s | 51.1 | 69.1 | 10.6 |

Cohorts with fewer than 50 answers are omitted. All years: `results/tables/by_cohort_and_year.csv`.

![Birth cohorts](results/figures/cohorts.png)

## 5. East and West (2018, weighted %)
| | Believing | Belonging | Practice |
|---|---|---|---|
| West | 66.3 | 73.5 | 21.6 |
| East | 29.6 | 26.8 | 8.4 |

![East and West](results/figures/east_west.png)

## 6. Back-test: can the system predict a survey it has not seen?
| Dimension | Predicted year (trained on) | Trend model | Cohort model | Actual | Mean absolute error, all tests |
|---|---|---|---|---|---|
| Believing | 2018 (1997, 2013) | 64.9 | 62.5 | 59.3 | 4.4 points |
| Belonging | 2013 (1997, 2006) | 79.9 | 70.9 | 68.9 | 6.2 points |
| Belonging | 2018 (1997, 2006, 2013) | 72.0 | 69.8 | 64.9 | (same) |
| Practice | 2018 (1997, 2013) | 19.0 | 18.5 | 19.1 | 0.3 points |

All believing and belonging predictions were **too high**: the system missed the speed of the recent decline. The small practice error rests on a single target year and should not be read as high accuracy.

## 7. Forecast for 2036
| Dimension | Trend model | Cohort model | **Range** | Last observed (2018) |
|---|---|---|---|---|
| Believing | 56.8 | 57.3 | **52-62%** | 59.3 |
| Belonging | 64.9 | 68.6 | **59-75%** | 64.9 |
| Practice | 17.0 | 15.5 | **15-17%** | 19.1 |

![Observed values and forecast](results/figures/trends_forecast.png)

**Sensitivity.** Dropping 2006 barely changes the trend model for belonging (64.9 to 65.1); see `results/tables/sensitivity_trend_no2006.csv`. The check does not cover the cohort model or the back-test errors.

**My judgement (not a model output).** I would expect belonging to be in the lower part of its range or below it. Reasons: the back-test overestimated it, and church registers show Catholic plus Protestant membership falling from 53.2% (2018) to 43.8% (2025) ([`docs/external_checks.md`](docs/external_checks.md)). The practice range is probably too narrow.

## 8. Interpretation
- **Generations.** Younger cohorts report less belief in God and, in the youngest group, less frequent attendance. This fits secularisation through cohort replacement (Voas and Crockett 2005). Belonging does not show the same clear gradient among people born after 1950, so generational replacement alone does not explain it.
- **Believing without belonging?** Not as a national pattern in these data: in 2018 belonging (64.9%) was higher than belief in God (59.3%). In the West the gap suggests the reverse, some belonging without believing. In the East both are low.
- **East and West.** The gap is large in every survey, although it narrowed somewhat for belief and belonging as the West declined. The gap is consistent with historical accounts of East German secularisation (Froese and Pfaff 2005). These surveys do not test its causes.
- **Compared with my initial forecast.** Low practice and weaker belief agree with it. The expectation that belief would stay more widespread than belonging is not supported by the survey, although register data point to much lower church membership. The models do not show the clear fall in belonging that I expected.

## 9. Limitations
- Only three or four time points; the last is from 2018, so 2036 is 18 years ahead.
- No EVS data.
- Survey wording, filters, modes and weighting may differ between waves.
- Belief in God is only one form of belief; "belonging" mixes all religions; attendance ignores private prayer.
- Migration, changes in the age structure beyond the simple cohort model, ageing within cohorts and sudden events are not modelled.
- The cohort model uses each cohort's average over all surveys, so it can start above the latest observed level.
- Confidence intervals are approximate and ignore the full sampling design.

## 10. Conclusion
The models suggest that by 2036 belief in God will be at 52-62%, denominational belonging at 59-75% and monthly attendance at 15-17%. The evidence is weak, especially for belonging, where outside data indicate a faster decline. A plain-language version is in [`SCENARIO_2036.md`](SCENARIO_2036.md).

## Reproduce
1. Put the data file in `data/` (see `data/README.md`).
2. `python3 -m pip install -r requirements.txt` (Python 3.9 was used).
3. `python3 code/analysis.py`
4. `python3 code/sensitivity.py`

AI use is documented in [`AI_Log_Lytvyn.pdf`](AI_Log_Lytvyn.pdf).

## References
- Davie, G. (1994). *Religion in Britain since 1945: Believing without Belonging*. Oxford: Blackwell.
- Froese, P. and Pfaff, S. (2005). Explaining a religious anomaly: A historical analysis of secularization in eastern Germany. *Journal for the Scientific Study of Religion*, 44(4).
- Voas, D. and Crockett, A. (2005). Religion in Britain: Neither believing nor belonging. *Sociology*, 39(1), 11-28.

# How well do flight reliability estimates transfer across months?

**Raghad Shaheen** · Independent research report · December 2026

## Abstract

I used 7,001,618 labeled US flight records to study whether a schedule can help predict arrival by a deadline. On 1,152,854 November and December flights, a logistic model reduced mean squared probability error by 3.36% relative to predicting the training hit rate for every flight. A probability adjustment fitted in September improved October results but overshot the nationwide year-end hit rate by 6.68 percentage points. In a separate Dallas to Denver case study, the adjusted model combined with historical delay distributions beat a route-specific constant at six deadlines. The evidence supports further testing across seasons before using the estimates for travel decisions.

![National predicted and actual rates by month, and DFW to DEN reliability by deadline](results.png)

## 1. Question and data

A traveler with a 3 pm appointment at the airport might prefer an earlier flight even if its on-time record is worse. I asked two questions. Do route, airline and schedule features improve predictions over a historical average? Can I adapt a fixed 30-minute prediction to the amount of time a traveler actually has?

I used the [Bureau of Transportation Statistics Reporting Carrier On-Time Performance data](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGK) for January through December 2025. Each row represents a scheduled flight. I counted a success when gate arrival at the original destination occurred by scheduled arrival plus the allowed buffer. Cancellations and confirmed failures to reach that destination count as misses. For completed diversions I used the final arrival delay. One record lacked a known outcome.

## 2. Design

I trained on January through August (4,680,482 flights) and compared models on September and October (1,168,282). I selected a regularized logistic regression using scheduled hours, weekday, airline, origin, destination, distance band and interactions for route, airline by departure hour and origin by departure hour. I excluded actual operating outcomes from the predictors. Historical schedule fields can differ from what a traveler saw at booking.

I fitted a second logistic regression to September model scores to adjust their intercept and slope. October was a development check because both months had already informed model selection. I froze both versions before scoring November and December. I had previously examined full-year Dallas–Denver summaries, so the route exercise remains exploratory.

I used the Brier score, the mean squared difference between forecast probability and binary outcome. Smaller values indicate better probability forecasts. I also measured log loss and expected calibration error (ECE), the weighted absolute gap between predicted and observed rates in ten equal-width probability bins. Binning can obscure differences within groups.

## 3. National results

| Prediction | Mean forecast | Brier score | Log loss | ECE |
| --- | ---: | ---: | ---: | ---: |
| January–August hit rate | 83.34% | 0.14435 | 0.46375 | 0.82 pp |
| Original logistic model | 83.44% | 0.13950 | 0.44757 | 2.07 pp |
| September adjustment | 89.20% | 0.14366 | 0.46714 | 6.68 pp |

The recorded hit rate was 82.51%. The constant forecast had the smallest binned calibration error but assigned identical risk to every flight. The original model achieved the best Brier score and log loss.

The original model reduced Brier score by 0.00485 versus the constant, with a paired 95% bootstrap interval of 0.00270 to 0.00713. The adjusted model reduced it by only 0.00069 versus the constant (interval −0.00091 to 0.00221). I sampled 61 dates with replacement 5,000 times, pairing forecasts within dates. This retains shared daily disruptions but treats dates as independent. Several consecutive disruption days could make the intervals too narrow.

The adjusted mean stayed near 89% while actual reliability fell from 84.15% in November to 80.91% in December. This helps explain why improving October calibration did not ensure better winter predictions. I kept the original experiment intact rather than fitting a new adjustment on the evaluation months.

## 4. Dallas to Denver case study

For a deadline earlier than the 30-minute cutoff, I multiplied the adjusted probability by the fraction of historical hits meeting the tighter cutoff. For a later deadline I added the fraction of predicted misses expected to recover. I estimated these fractions from January–August route records within six-hour departure windows, pooling windows when either class had fewer than 30 records. The comparator is the January–August route hit rate for each buffer.

| Buffer | Observed | Demo mean | Demo Brier | Route baseline Brier |
| ---: | ---: | ---: | ---: | ---: |
| 0 min | 57.17% | 54.23% | 0.23941 | 0.25028 |
| 15 min | 73.73% | 71.62% | 0.18916 | 0.20166 |
| 30 min | 81.54% | 81.48% | 0.14718 | 0.15774 |
| 60 min | 89.56% | 88.53% | 0.09334 | 0.09750 |
| 90 min | 92.83% | 91.65% | 0.06619 | 0.06917 |
| 120 min | 94.94% | 93.80% | 0.04804 | 0.04970 |

Each row reuses the same 948 flights. At 30 minutes the mean forecast nearly matched the observed rate. At zero minutes it underestimated arrivals by 2.94 points. These comparisons measure forecast error. They do not establish that the cheapest qualifying itinerary reduces missed appointments. That question requires historical choice sets, fares and common deadlines.

## 5. Conclusions and reproducibility

The original model generalized better nationally. I would test rolling recalibration on a later year and measure results by route and departure time before changing the demo. I would also compare the recommendation rule with choosing the earliest or cheapest flight for each trip, tracking missed deadlines, fare and extra waiting time together.

See the [run order](README.md), [evaluation code](evaluate.py) and [machine-readable results](results.json). The demo uses the September-adjusted version tested in the case study. Its fares are examples and its estimates exclude live disruptions.

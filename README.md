# ArriveWise

How late can I leave Dallas and still make it to Denver by 3 PM?

I built ArriveWise to compare nonstop flights against a traveler's arrival deadline. A flight scheduled for 2:50 PM can arrive 12 minutes late and miss that deadline. A flight scheduled for noon can arrive an hour late and still work.

**[Research report](RESEARCH.md) · [Evaluation results](results.json) · [Demo files](docs/)**

### Try the demo

Download the repository and open `docs/index.html` in a browser. No installation is needed for the demo. Change the minimum from 90% to 97% to see how a tighter requirement changes the lowest qualifying fare. The demo supports same-day DFW to DEN flights and uses fictional sample fares.

### What I found

Across 1,152,854 November and December flights, the original model reduced Brier score by 3.36% relative to the training hit rate. September calibration improved October scores but overestimated year-end US reliability by 6.68 percentage points. On 948 Dallas–Denver flights, the demo beat a route-specific constant at all six tested buffers.

![Observed and predicted flight reliability in November and December 2025](results.png)

### Reproduce the analysis

I used Python 3.14. From the project root, run the commands below. The first run downloads 12 national BTS archives. Raw data and fitted models stay local.

```sh
python -m pip install -r requirements.txt
python baseline.py
python analysis.py
python inference.py
python features.py
python models.py
python calibration.py
python recommend.py
python export_web.py
python evaluate.py
python plot_results.py
```

## Measuring a successful arrival

I use gate arrival at the intended airport as the endpoint. The time available between scheduled arrival and the deadline is the **buffer**. A flight meets the deadline when its arrival delay is less than or equal to that buffer.

- Early arrivals have negative delays. They can meet a deadline even when the scheduled arrival falls after it.
- Cancellations count as missed deadlines.
- For diversions, I use the final arrival delay if the flight reaches its intended destination. A confirmed failure to reach it counts as a miss.
- Missing outcomes stay unknown. I report their count separately when calculating historical rates.

## Running the tests

Install NumPy with `python -m pip install -r requirements.txt` before running the full suite. From the repository root, run

```sh
python -m unittest discover -s tests -v
```

## Historical baseline

I started with nonstop flights from Dallas/Fort Worth to Denver. For each scheduled flight, I test six possible amounts of extra time before a deadline. For example, the 30-minute row asks how often a passenger would have made a deadline exactly 30 minutes after scheduled arrival.

Run the January 2025 example from the project root with Python 3.10 or newer.

```sh
python baseline.py --year 2025 --month 1
```

The script downloads the national BTS Reporting Carrier On-Time Performance ZIP once and caches it under `data/`. It reads the CSV directly from the archive and keeps only DFW to DEN records. To use an existing monthly archive, run `python baseline.py --archive path/to/month.zip`.

The hit rate is hits divided by hits plus misses. Unknown outcomes appear in their own column and stay out of the denominator. These route averages combine airlines and departure times. They provide a benchmark for evaluating future flight-specific predictions.

### January 2025 results

I found 477 DFW to DEN flight records, all with known outcomes. Each row below uses the same flights and changes only the time between scheduled gate arrival and the deadline.

| Buffer | Met deadline | Missed deadline | Hit rate |
| ---: | ---: | ---: | ---: |
| 0 min | 281 | 196 | 58.9% |
| 15 min | 351 | 126 | 73.6% |
| 30 min | 380 | 97 | 79.7% |
| 60 min | 410 | 67 | 86.0% |
| 90 min | 423 | 54 | 88.7% |
| 120 min | 431 | 46 | 90.4% |

The first 15 minutes covered 70 additional flights. Extending the buffer from 90 to 120 minutes covered eight more. Two hours was the only buffer I tested that reached 90% in January.

## Comparing departure times and airlines

I use a fixed 30-minute buffer to compare months, scheduled departure times in Dallas, and reporting airlines. Run one month first or omit the month for a full calendar year.

```sh
python analysis.py --year 2025 --month 1
python analysis.py --year 2025
```

The full run downloads one national ZIP per uncached month. It writes the annual report only after all 12 months finish. If a download fails, running the same command again reuses completed downloads. Open the HTML file in `reports/` for the charts or the matching CSV for the counts. Both stay local.

I pool flight counts across months before calculating percentages so that each flight carries equal weight. Cancellation rates use flights with a known cancellation status.

In January 2025, 31 of 477 flights were cancelled (6.5%). Afternoon departures met the 30-minute deadline on 147 of 173 flights (85.0%), compared with 82 of 110 evening flights (74.5%). All six overnight flights met the deadline, but that sample is too small to support a booking recommendation.

### Full-year results for 2025

Of 6,028 DFW to DEN flights, 4,578 (75.9%) reached the gate by the 30-minute deadline. The 1,450 misses included 138 cancellations. All flights had known outcomes.

| Scheduled departure in Dallas | Flights | Met deadline | Hit rate |
| --- | ---: | ---: | ---: |
| Midnight to 6 am | 248 | 233 | 94.0% |
| 6 am to noon | 2,050 | 1,741 | 84.9% |
| Noon to 6 pm | 1,997 | 1,505 | 75.4% |
| 6 pm to midnight | 1,733 | 1,099 | 63.4% |

January's afternoon advantage over morning flights reversed over the full year. Morning flights also beat evening flights by 21.5 percentage points. Monthly rates ranged from 60.4% in July to 89.0% in February.

Among reporting airlines with at least 1,000 flights, F9 recorded 81.6%, UA 81.1% and AA 70.5%. MQ and OO each reported only 20 flights or fewer. Before drawing conclusions about carriers, I want to compare flights scheduled in the same month and departure window.

## Uncertainty and schedule comparisons

Run `python inference.py` to build `reports/inference-2025.html`. The first run caches the route records in `data/inference-2025.csv`. Remove that extract if the source archives change.

Morning departures beat evening departures by 21.5 percentage points in 2025. I estimated a 95% percentile interval of 18.4 to 24.6 points by resampling whole dates within each month 5,000 times. This keeps same-day disruptions together but assumes independence across dates. The interval estimates variation under similar operating conditions. The recorded 2025 difference is already known.

I compared the absolute observed gap with absolute bootstrap deviations from that gap under a zero-gap null, adding one to the extreme count and denominator (two-sided p < 0.001). I chose this comparison after exploring the data, so the test is exploratory.

I also compared AA, F9 and UA using the same distribution of month and departure window. I kept 35 groups with at least five flights per carrier and weighted each by its combined flight count. Across those 5,646 flights the standardized rates were 70.9% for AA, 80.6% for F9 and 80.0% for UA. These descriptive estimates cannot isolate the effect of the airline.

## National flight features

I run `python features.py` to process the 12 national BTS archives for 2025. Four workers stream monthly CSVs from the ZIPs so the full year never has to fit in memory. Each completed month replaces its previous output in `data/features/`. I keep these files out of Git.

I use nine inputs available from the schedule or route. They include origin, destination, reporting airline, month, weekday (Monday is 0), weekend flag, scheduled departure and arrival minutes after local midnight, and distance in miles. I treat 2400 as midnight. The flight date is for auditing. The binary target `met_30` records whether the flight met the 30-minute deadline. I exclude unknown outcomes and use actual delays, cancellations and diversions only to calculate that target.

I split flights by departure date before fitting any model. January through August form the training set, September and October support model selection, and November and December are reserved for evaluation. Earlier exploratory work included the DFW to DEN route for the full year, so a later year would provide a stronger independent check. The BTS schedule fields are historical records and may differ from schedules shown at booking.

The 2025 build retained 7,001,618 of 7,001,619 records. One September flight had an unknown outcome. I checked the national extract against the earlier DFW to DEN analysis and reproduced all 6,028 flights and 4,578 hits.

## Predicting the 30-minute deadline

I trained two regularized logistic regression models on 4,680,482 January through August flights and selected the lower Brier score on 1,168,282 September and October flights. Both metrics reward better probability estimates and lower values are better.

| Model | Validation Brier score | Log loss |
| --- | ---: | ---: |
| Training hit rate for every flight | 0.10695 | 0.37346 |
| Additive logistic regression | 0.10391 | 0.35684 |
| Logistic regression with interactions | 0.10353 | 0.35458 |

I implemented the estimator in NumPy using five passes of damped block Newton updates with an L2 penalty of 20. The additive model uses origin, destination, carrier, weekday, scheduled local departure and arrival hours, and 250-mile distance bands. I omitted the redundant weekend indicator and month categories unseen during training. Categories absent from training contribute zero to the log odds.

Adding route, carrier by departure hour, and origin by departure hour reduced the Brier score by 3.2% relative to the constant benchmark. The improvement over the additive model was small. The observed hit rate rose from 83.3% in training to 88.1% in validation. I evaluated both versions on November and December.

After building the features, run the following commands from the project root.

```sh
python -m pip install -r requirements.txt
python models.py
```

The fitted coefficients stay in `data/model.json` and the validation metrics in `reports/model-comparison.json`. The modeling step and its tests require NumPy.

## Probability calibration

I ran `python calibration.py` after training to fit a logistic adjustment to September scores and check it on 605,844 October flights. Both months contributed to earlier model selection, so this is a development check. I left the original coefficients unchanged.

| October metric | Original | Calibrated |
| --- | ---: | ---: |
| Mean predicted probability | 83.27% | 89.09% |
| Expected calibration error | 3.87 pp | 1.96 pp |
| Brier score | 0.10937 | 0.10777 |
| Log loss | 0.36922 | 0.36489 |

The observed hit rate was 87.14%. The adjustment moved the average prediction from too low to slightly too high. I measured calibration error in percentage points by grouping predictions into ten equal-width bins and weighting each absolute gap by its flight count.

I resampled October dates 5,000 times, pairing both predictions for each flight. The 95% percentile interval for the reduction in Brier score was -0.00091 to 0.00410. It includes zero, so the apparent gain may depend on which days I sampled. This interval assumes independent dates and describes the score difference across days, not the uncertainty of an individual prediction.

The script saves both the frozen model and adjustment in `data/calibrated.json`. I use `reports/calibration.json` for overall metrics and `reports/reliability.csv` for the individual bins.

## Comparing flights against a personal deadline

I built the first recommendation workflow for nonstop DFW to DEN flights. After running the inference and calibration scripts, try the fictional schedules and fares in `examples/dfw-den.csv`.

```sh
python recommend.py --deadline 2027-03-12T15:00 --budget 250 --minimum 0.90
```

To compare other options, pass `--options` with a CSV in the same format. Use local departure dates and times in Dallas and local arrivals and deadlines in Denver. The optional `--earliest` cutoff uses Dallas time. I rank qualifying options by price and break ties by estimated probability. If none qualify, I leave the recommendation empty.

I first score arrival within 30 minutes of schedule. The displayed terms show signed contributions to that prediction in log odds. They describe model associations, not causal effects. For the personal deadline, I calculate the minutes between scheduled arrival and the requested gate deadline.

- For a shorter buffer, I multiply the model probability by the fraction of historical 30-minute hits that also met the tighter cutoff.
- For a longer buffer, I add the estimated share of misses that would recover by the later deadline. Cancellations never recover.

I use January through August 2025 route records from the same six-hour departure window, pooling all windows when either outcome has fewer than 30 observations. This assumes the timing of delays within each outcome group transfers across carriers and dates. I evaluated six buffers on 948 later flights. Other routes and years remain untested. They exclude live weather, current disruptions, baggage collection and travel beyond the gate.
## Interactive demo

I built a static version of the DFW to DEN comparison tool in [docs/index.html](docs/index.html). Open the file directly in a browser. The demo runs offline and accepts same-day flights and deadlines only. Change the minimum from 90% to 97% to see the example switch from United to American.

I export the relevant model coefficients and grouped delay counts with `python export_web.py` after running inference and calibration. The browser uses the files in `docs/` only. The optional Node.js integration test checks the browser scoring function against Python when the local model and route extract are available.

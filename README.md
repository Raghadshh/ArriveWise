# ArriveWise

How late can I leave Dallas and still make it to Denver by 3 PM?

I'm building ArriveWise to compare nonstop flights against a traveler's arrival deadline. A flight scheduled for 2:50 PM can arrive 12 minutes late and miss that deadline. A flight scheduled for noon can arrive an hour late and still work.

## Measuring a successful arrival

I use gate arrival at the intended airport as the endpoint. The time available between scheduled arrival and the deadline is the **buffer**. A flight meets the deadline when its arrival delay is less than or equal to that buffer.

- Early arrivals have negative delays. They can meet a deadline even when the scheduled arrival falls after it.
- Cancellations count as missed deadlines.
- For diversions, I use the final arrival delay if the flight reaches its intended destination. A confirmed failure to reach it counts as a miss.
- Missing outcomes stay unknown. I'll report their count separately when calculating historical rates.

The first version defines and tests these outcomes using synthetic examples. The next step is to calculate historical rates for DFW to DEN using [Bureau of Transportation Statistics flight records](https://www.transtats.bts.gov/). I plan to compare those rates with model predictions on later months.

## Running the tests

The current code uses only the Python standard library. From the repository root, run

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

The first 15 minutes covered 70 additional flights. Extending the buffer from 90 to 120 minutes covered eight more. Two hours was the only buffer I tested that reached 90% in January. I still need to check whether that holds across other months.

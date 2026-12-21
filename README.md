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

# Sequential

What happens to an A/B test if you check it every day and stop the first time p drops below 0.05? Sequential simulates thousands of tests where the truth is set in advance, so the answer can be counted instead of argued.

Live demo: https://peeklab.onrender.com (free hosting: the first load after idle can take up to a minute)

A project by Sandeep Sagar

<p>
  <img src="docs/mobile-chart.png" alt="Sequential on a phone: simulated z-score paths with three stopping boundaries" width="300">
  <img src="docs/mobile-check.png" alt="Sequential benchmark and the check-your-own-result box" width="300">
</p>

## What it does

- Simulates two-arm tests: 200 visitors per arm per day for 14 days, base conversion rate 10%, with a true relative effect you choose (none, +5%, +10%, +20%).
- Compares four stopping rules on the same simulated data:
  - **Look once at the end**: one test on the last day.
  - **Look daily, stop at p < 0.05**: the habit this project is about.
  - **Look daily, p < 0.05 / days**: Bonferroni correction.
  - **Look daily, strict early**: a boundary shaped like O'Brien-Fleming (tight early, looser late). Its constant is found by simulating no-effect tests so the overall false-positive rate lands near 5%.
- Draws twelve experiments day by day against the boundaries, so you can see which lines would have been called a win and when.
- Check a result you already have: visitors and conversions for A and B give z, p and a 95% interval. A sample-size calculator gives visitors per arm for 95% confidence and 80% power.

Everything is NumPy and the standard library. The normal tail, critical values and sample size are written by hand and checked in the tests against known values.

## Results (generated data only)

4000 simulated tests per row, seed 7. Share of tests that declared a win, with the average day the test stopped. With no true effect, every declared win is a false alarm. Regenerate with `python -m app.evaluate`.

| True effect | Look once at the end | Look daily, stop at p < 0.05 | Look daily, p < 0.05 / days | Look daily, strict early |
|---|---|---|---|---|
| None | 5.0% (day 14.0) | 21.6% (day 12.0) | 2.1% (day 13.8) | 4.8% (day 13.9) |
| +5% | 9.1% (day 14.0) | 26.9% (day 11.7) | 3.8% (day 13.7) | 8.9% (day 13.7) |
| +10% | 22.1% (day 14.0) | 40.7% (day 10.8) | 9.3% (day 13.4) | 21.9% (day 13.4) |
| +20% | 65.3% (day 14.0) | 77.0% (day 7.8) | 38.6% (day 11.8) | 63.7% (day 11.6) |

Read it with care:

- With no effect, checking daily and stopping at p < 0.05 raised false alarms from about 5% to about 22% in this setup.
- Bonferroni stays under 5% but loses power. The strict-early boundary stays near 5% and keeps power close to the single look.
- Stopping early also exaggerates the size of the effect you report. This project does not estimate that.
- The setup is simple: fixed 10% base rate, equal arms, no weekday effects or repeat visitors. The strict-early rule is a shape with a simulated constant, not a full group-sequential design with alpha spending.

## Tests

`pip install -r requirements-dev.txt && pytest` runs 13 tests, including:

- critical values and the normal tail against known numbers;
- the z statistic against a hand-computed value, and its sign;
- the sample size against a textbook figure (about 14,700 per arm for 10% base and 10% lift);
- peeking giving more than 15% false alarms while the single look stays between 3% and 7%;
- the first-crossing rule, determinism for a seed, and API validation.

## Run it

```
pip install -r requirements.txt
uvicorn app.main:app
```

Build command on Render: `pip install -r requirements.txt && python -m app.evaluate`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

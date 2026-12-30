# واط · one household's year of power, hour by hour

A page that forecasts a home's electricity use an hour ahead, then points at the hours where the house drew far more than the forecast: the candidates for waste. Each flagged hour says how much extra it drew and why it was flagged.

## How to run

```bash
pip install -r requirements.txt
python train.py     # rebuilds model.joblib, results.json, scored.csv from the raw UCI file (~10 s)
python app.py       # http://127.0.0.1:8010
```

`model.joblib`, `results.json` and `scored.csv` are committed, so `python app.py` works without retraining. `household_power_consumption.txt` is the raw UCI file (127 MB, semicolon separated). Tests: `python -m unittest test_app -v` (5 tests).

## The data

UCI Machine Learning Repository, *Individual household electric power consumption*: one house near Paris, minute-level readings from 16 December 2006 to 26 November 2010, 2,075,259 rows. I resample to hourly means and keep hours with at least 30 of their 60 minutes present. That leaves 34,157 hours, of which 33,989 are modelled after the one-week lag warm-up.

## The model

`HistGradientBoostingRegressor` predicting the current hour's average load in kW from the hour of week, month, the previous three hours, the same hour yesterday and a week ago, and 24-hour and 168-hour rolling statistics. Trained on everything before 1 January 2010 (26,365 hours), tested on 2010 (7,624 hours).

A flagged hour is one where the actual load exceeded the forecast by more than three times the standard deviation of the training residuals (0.477 kW, so the threshold is 1.43 kW).

## Measured result (held-out 2010)

| | Value |
| --- | --- |
| MAE | **0.339 kW** |
| Same-hour-last-week baseline MAE | 0.599 kW |
| Improvement over that baseline | **43.4%** |
| RMSE | 0.492 kW |
| R² | 0.605 (baseline: -0.208) |
| MAPE | 42.3% |
| Flagged hours | **109** of 7,624 (1.43%) |
| Energy drawn in flagged hours | 366.7 kWh |
| Of that, above the forecast | **201.4 kWh** |
| Test-period energy | 8,089.4 kWh |

The largest single gap is 20 November 2010 at 18:00, 5.63 kW against a 2.07 kW forecast.

## Limitations

- One house, four years, and a European household from 2006 to 2010. Nothing here transfers to another home without retraining; the seasonal and behavioural patterns are that house's.
- "Waste" is a definition, not a label. The data has no ground truth saying which hours were wasteful, so I define it as a large positive residual against a forecast and report it as a candidate list. Some flagged hours are legitimate: a guest, a cold snap, an oven on for two hours.
- Hourly averages hide short spikes. A kettle for four minutes barely moves an hourly mean, so sub-hour waste is out of scope.
- R² of 0.605 means the model misses a lot of hour-to-hour behaviour. A forecast that knows the outdoor temperature and whether anyone is home would do better.
- The residual threshold is a choice: three sigma flags 109 hours. Two sigma would flag far more, four sigma very few. The page reports the threshold it used rather than tuning it to a target count.

## In plain terms (for an interview)

**What is it?** A page that predicts how much power a house will draw in the next hour, and then shows the hours where it drew much more than that, with a note on why each one stood out.

**Why forecast instead of clustering?** Anomaly detection without labels needs a notion of normal. A forecast gives that for free: normal is what the house usually does at this hour of this weekday, given the last week. The residual then has a meaning in kW, which is the unit the householder cares about.

**How do you know it works?** The forecast is 43% better than the obvious baseline of "same hour last week", measured on a full year the model never saw. The flagged list is small enough to read, 109 hours out of 7,624.

**What is the honest weak point?** No ground truth. I can prove the forecast is accurate; I can only argue that the flagged hours are worth a look, and I say so instead of dressing the flags up as detected waste.

**What next?** Add outdoor temperature and occupancy, model at 15-minute resolution so short spikes survive, and let the householder mark flagged hours as real or not, which turns the list into a small labelled set.

Data: UCI Machine Learning Repository, *Individual household electric power consumption* (CC BY 4.0). Code written from scratch for this repo.

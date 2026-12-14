# Reproduce Field Notes 02

[Read the essay](https://neomaredi.com/writing/when-annual-energy-is-not-enough) · [Explore the figures](https://neomaredi.com/writing/grid-resilience-stress-test)

This is a deterministic example with synthetic hourly inputs. It models a single receiving load and a limit on remote wind imports. It cannot estimate the likelihood of an outage or the firm capacity of a real plant.

## Reproduce the tables

From this directory, using Python 3.12 on Linux or macOS, run

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python model.py
python -m unittest -v
```

The script writes three CSV files in `outputs/`. The tests compare the numerical results with the [published data](../../public/writing/grid-resilience/), check the energy balance and exercise the four-hour example. No files on the website are changed. The script reproduces the data behind the figures. It does not regenerate the SVG artwork.

## Read the results

- `hourly.csv` contains five portfolios with 168 rows each. Within each portfolio, hour 0 begins at midnight on day one. The fuel limit covers hours 48 through 119 inclusive. The weather reduction covers hours 72 through 119.
- `load`, `solar`, `wind`, `gas`, `charge`, `discharge`, `unmet` and `spill` are mean MW over one hour. Their numerical values also give MWh for that hour. Wind is measured at the receiving end after the import cap. Spill excludes remote production blocked by that cap.
- `soc` is the usable AC energy remaining at the end of each hour in MWh. Gas serves residual demand before storage discharges. A battery starts the week with 1,000 MWh and carries charge across midnight. Charging adds 0.85 MWh of usable energy for each MWh supplied. Discharge draws down that usable balance one for one.
- `summary.csv` sums unmet energy and gas dispatch for the restriction and reports unserved energy over the full week. A shortage hour requires more than 1e-8 MW unmet to avoid counting floating-point noise.
- `transmission_sensitivity.csv` reports 11 transfer limits for each of two wind profiles. The common case duplicates the local trace. The different case changes both the timing and severity of the remote lull.

## Audit the central comparison

The label “Mixed + battery” means one wind site. “Spread + battery” means two. “Spread + retained gas” adds a 500 MW gas plant to the two-site case. The baseline import cap is 150 MW. The two renewable mixes have identical solar, wind and storage nameplate capacities.

In each of the two renewable mixes, count the hours with a shortage during the fuel restriction. Both counts are 53. Intersect the sets of hour numbers and the count drops to 52. Hour 49 belongs only to the one-site case and hour 73 only to the two-site case. The storage column for hour 72 gives the opening balance for hour 73.

The annual and four-hour examples use separate assumptions, tested in `test_model.py`. The annual capacity factors do not determine the weekly weather traces. The regional sources, methodology and caveats are listed in the essay.

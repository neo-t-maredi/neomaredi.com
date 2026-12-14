"""One synthetic week. Hour zero is midnight at the start of day one.

Write the three CSVs used by the essay and its interactive companion. Each
row represents one hour, so 1 MW sustained for that row supplies 1 MWh.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ETA = 0.85  # 2024 Annual Technology Baseline, utility-scale battery storage
SHOCK = slice(48, 120)
LULL = slice(72, 120)
OUT = Path(__file__).parent / "outputs"


def dispatch(load, solar, wind, gas_cap, battery_mw=0, battery_mwh=0, initial=0):
    """Dispatch for one-hour intervals. SOC is deliverable AC energy in MWh."""
    soc = initial
    rows = []
    for d, s, w, cap in zip(load, solar, wind, gas_cap, strict=True):
        gas = min(cap, max(0, d - s - w))
        net = s + w + gas - d
        charge = min(max(net, 0), battery_mw, (battery_mwh - soc) / ETA)
        discharge = min(max(-net, 0), battery_mw, soc)
        soc += ETA * charge - discharge
        unmet = max(0, -net - discharge)
        spill = max(0, net - charge)
        assert np.isclose(s + w + gas + discharge + unmet, d + charge + spill)
        assert -1e-8 <= soc <= battery_mwh + 1e-8
        rows.append((d, s, w, gas, charge, discharge, soc, unmet, spill))
    return pd.DataFrame(rows, columns="load solar wind gas charge discharge soc unmet spill".split())


def profiles():
    """Return demand (MW) and three synthetic, per-unit production profiles."""
    t = np.arange(168)
    hour = t % 24
    load = 425 + 75 * np.cos(2 * np.pi * (hour - 16) / 24)
    solar = np.maximum(0, np.sin(np.pi * (hour - 6) / 12)) * 0.8
    local = np.clip(0.35 + 0.18 * np.cos(2 * np.pi * (hour - 22) / 24)
                    + 0.12 * np.sin(2 * np.pi * t / 65), 0, 1)
    remote = np.clip(0.35 + 0.18 * np.cos(2 * np.pi * (hour - 3) / 24)
                     + 0.12 * np.sin(2 * np.pi * t / 53 + 2), 0, 1)
    solar[LULL] *= 0.4
    local[LULL] *= 0.2
    remote[LULL] *= 0.6
    return load, solar, local, remote


def simulate():
    load, solar, local, remote = profiles()
    zero = np.zeros_like(load)
    gas = np.full(len(load), 500.0)
    gas[SHOCK] = 125.0
    delivered = 250 * local + np.minimum(250 * remote, 150)
    storage = dict(battery_mw=500, battery_mwh=2000, initial=1000)
    runs = {
        "Gas only": dispatch(load, zero, zero, gas),
        "Solar only": dispatch(load, 1700 * solar, zero, zero),
        "Mixed + battery": dispatch(load, 1000 * solar, 500 * local, zero, **storage),
        "Spread + battery": dispatch(load, 1000 * solar, delivered, zero, **storage),
        "Spread + retained gas": dispatch(load, 1000 * solar, delivered, gas, **storage),
    }
    hourly = pd.concat(runs, names=["portfolio", "hour"]).reset_index()
    summary = []
    for name, week in runs.items():
        window = week.iloc[SHOCK]
        summary.append({
            "portfolio": name,
            "shock_unserved_mwh": window.unmet.sum(),
            "shock_shortage_hours": (window.unmet > 1e-8).sum(),
            "shock_gas_mwh": window.gas.sum(),
            "week_unserved_mwh": week.unmet.sum(),
        })
    sensitivity = []
    for cap in range(0, 251, 25):
        for label, site in (("common", local), ("different", remote)):
            wind = 250 * local + np.minimum(250 * site, cap)
            run = dispatch(load, 1000 * solar, wind, zero, **storage)
            sensitivity.append({
                "remote_import_limit_mw": cap,
                "profile": label,
                "shock_unserved_mwh": run.iloc[SHOCK].unmet.sum(),
            })
    return hourly, pd.DataFrame(summary), pd.DataFrame(sensitivity)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for filename, table in zip(
        ("hourly", "summary", "transmission_sensitivity"), simulate(), strict=True
    ):
        table.to_csv(OUT / f"{filename}.csv", index=False)

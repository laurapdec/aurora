from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from battery_model.battery import Battery
from battery_model.optimiser import STEP_H


def add_market_profit(schedule: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    out = schedule.copy()
    for m in ("market1", "market2"):
        out[f"{m}_profit_gbp"] = STEP_H * prices[m] * (out[f"{m}_discharge_mw"] - out[f"{m}_charge_mw"])
    return out


def cycles(schedule: pd.DataFrame, battery: Battery) -> pd.Series:
    """Cycles per step, counted as energy taken out of the battery / capacity."""
    discharge_mw = schedule["market1_discharge_mw"] + schedule["market2_discharge_mw"]
    return STEP_H * discharge_mw / battery.discharge_efficiency / battery.capacity_mwh


def summarise(schedule: pd.DataFrame, prices: pd.DataFrame, battery: Battery) -> pd.DataFrame:
    """Profit per market and number of cycles, per year."""
    df = add_market_profit(schedule, prices)
    df["cycles"] = cycles(schedule, battery)
    yearly = df.groupby(df.index.year)[
        ["market1_profit_gbp", "market2_profit_gbp", "profit_gbp", "cycles"]
    ].sum()
    yearly.index.name = "year"
    return yearly.round(1)


def plot_sample(schedule: pd.DataFrame, prices: pd.DataFrame, path: Path, days: int = 3) -> None:
    end = schedule.index[0] + pd.Timedelta(days=days)
    s, p = schedule.loc[:end], prices.loc[:end]

    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    axes[0].plot(p.index, p["market1"], label="Market 1 (half-hourly)")
    axes[0].step(p.index, p["market2"], where="post", label="Market 2 (hourly)")
    axes[0].set_ylabel("Price (£/MWh)")
    axes[0].legend()

    for m, label in (("market1", "Market 1"), ("market2", "Market 2")):
        net = s[f"{m}_discharge_mw"] - s[f"{m}_charge_mw"]
        axes[1].step(s.index, net, where="post", label=label)
    axes[1].axhline(0, color="grey", lw=0.5)
    axes[1].set_ylabel("Net export (MW)")
    axes[1].legend()

    axes[2].step(s.index, s["soc_mwh"], where="post")
    axes[2].set_ylabel("State of charge (MWh)")

    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
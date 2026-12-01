from pathlib import Path

import pandas as pd

from battery_model.battery import Battery

HALF_HOURLY_SHEET = "Half-hourly data"
HOURLY_SHEET = "Hourly data"


def _regular_index(raw: pd.Series, freq: str) -> pd.DatetimeIndex:
    # Some timestamps in the file are slightly off (e.g. 21:59:59.994) and a few
    # are wrong around daylight saving changes. The number of rows is right, so
    # I just rebuild the index from the first timestamp.
    start = raw.iloc[0].round(freq)
    return pd.date_range(start, periods=len(raw), freq=freq, name="timestamp")


def load_prices(path: str | Path) -> pd.DataFrame:
    """Load both markets into one half-hourly table (columns market1, market2).

    Market 2 is hourly, so its price is repeated for both half hours.
    """
    hh = pd.read_excel(path, sheet_name=HALF_HOURLY_SHEET)
    h = pd.read_excel(path, sheet_name=HOURLY_SHEET)

    market1 = pd.Series(hh.iloc[:, 1].to_numpy(), index=_regular_index(hh.iloc[:, 0], "30min"))
    market2 = pd.Series(h.iloc[:, 1].to_numpy(), index=_regular_index(h.iloc[:, 0], "h"))

    prices = pd.DataFrame({"market1": market1})
    prices["market2"] = market2.reindex(prices.index.floor("h")).to_numpy()

    if prices.isna().any().any():
        raise ValueError("Markets do not cover the same period")
    return prices


def load_battery(path: str | Path, initial_soc_mwh: float = 0.0) -> Battery:
    """Create a Battery from the parameters file.

    The file gives efficiency as energy lost, so efficiency = 1 - value.
    """
    sheet = pd.read_excel(path)
    params = sheet.set_index(sheet.columns[0])["Values"]
    return Battery(
        capacity_mwh=params["Max storage volume"],
        max_charge_mw=params["Max charging rate"],
        max_discharge_mw=params["Max discharging rate"],
        charge_efficiency=1 - params["Battery charging efficiency"],
        discharge_efficiency=1 - params["Battery discharging efficiency"],
        initial_soc_mwh=initial_soc_mwh,
    )


def slice_period(prices: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    return prices.loc[(prices.index >= start) & (prices.index < end)]
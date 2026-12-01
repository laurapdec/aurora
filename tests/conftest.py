import pandas as pd
import pytest

from battery_model.battery import Battery


@pytest.fixture
def battery() -> Battery:
    return Battery(
        capacity_mwh=4.0,
        max_charge_mw=2.0,
        max_discharge_mw=2.0,
        charge_efficiency=0.95,
        discharge_efficiency=0.95,
    )


def make_prices(market1: list[float], market2: list[float]) -> pd.DataFrame:
    index = pd.date_range("2020-01-01", periods=len(market1), freq="30min")
    return pd.DataFrame(
        {"market1": market1, "market2": [p for p in market2 for _ in range(2)]},
        index=index,
    )
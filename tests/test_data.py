import pandas as pd
import pytest

from battery_model.data import load_battery, load_prices


@pytest.fixture
def prices_file(tmp_path):
    # fake file with the same timestamp problems as the real data
    half_hourly = pd.DataFrame(
        {
            "": pd.to_datetime(["2020-01-01 00:00", "2020-01-01 00:30", "2020-01-01 02:00", "2020-01-01 01:30"]),
            "Market 1 Price [£/MWh]": [10.0, 20.0, 30.0, 40.0],
        }
    )
    hourly = pd.DataFrame(
        {
            "": pd.to_datetime(["2020-01-01 00:00:00.000", "2020-01-01 00:59:59.994"]),
            "Market 2 Price [£/MWh]": [100.0, 200.0],
        }
    )
    path = tmp_path / "prices.xlsx"
    with pd.ExcelWriter(path) as writer:
        half_hourly.to_excel(writer, sheet_name="Half-hourly data", index=False)
        hourly.to_excel(writer, sheet_name="Hourly data", index=False)
    return path


def test_prices_are_on_a_regular_half_hourly_grid(prices_file):
    prices = load_prices(prices_file)
    expected = pd.date_range("2020-01-01", periods=4, freq="30min")
    pd.testing.assert_index_equal(prices.index, expected, check_names=False)
    assert prices["market1"].tolist() == [10, 20, 30, 40]


def test_hourly_price_is_repeated_for_both_half_hours(prices_file):
    prices = load_prices(prices_file)
    assert prices["market2"].tolist() == [100, 100, 200, 200]


def test_battery_losses_are_converted_to_efficiencies(tmp_path):
    sheet = pd.DataFrame(
        {
            "": [
                "Max charging rate",
                "Max discharging rate",
                "Max storage volume",
                "Battery charging efficiency",
                "Battery discharging efficiency",
            ],
            "Values": [2, 2, 4, 0.05, 0.1],
        }
    )
    path = tmp_path / "battery.xlsx"
    sheet.to_excel(path, index=False)

    battery = load_battery(path)
    assert battery.charge_efficiency == pytest.approx(0.95)
    assert battery.discharge_efficiency == pytest.approx(0.9)
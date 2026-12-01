import numpy as np
import pytest

from battery_model.battery import Battery
from battery_model.optimiser import optimise, optimise_window
from conftest import make_prices

TOL = 1e-6


def total(schedule, kind):
    return schedule[f"market1_{kind}_mw"] + schedule[f"market2_{kind}_mw"]


def test_flat_prices_do_nothing(battery):
    prices = make_prices([50.0] * 8, [50.0] * 4)
    schedule = optimise_window(prices, battery, 0.0)
    assert schedule["profit_gbp"].sum() == pytest.approx(0, abs=TOL)


def test_buys_low_sells_high(battery):
    prices = make_prices([10, 10, 10, 10, 100, 100, 100, 100], [50, 50, 50, 50])
    schedule = optimise_window(prices, battery, 0.0)
    assert (total(schedule, "charge").iloc[:4] > TOL).all()
    assert (total(schedule, "discharge").iloc[4:] > TOL).all()
    assert schedule["profit_gbp"].sum() > 0


def test_lossless_arbitrage_profit_matches_hand_calculation():
    battery = Battery(
        capacity_mwh=1, max_charge_mw=2, max_discharge_mw=2,
        charge_efficiency=1, discharge_efficiency=1,
    )
    # buy 1 MWh at 10 in market 1, sell at 100 in market 2
    prices = make_prices([10, 10, 50, 50], [50, 100])
    schedule = optimise_window(prices, battery, 0.0)
    assert schedule["profit_gbp"].sum() == pytest.approx(90)


def test_market2_position_is_constant_within_each_hour(battery):
    rng = np.random.default_rng(0)
    prices = make_prices(rng.uniform(0, 100, 48).tolist(), rng.uniform(0, 100, 24).tolist())
    schedule = optimise_window(prices, battery, 0.0)
    for col in ("market2_charge_mw", "market2_discharge_mw"):
        pairs = schedule[col].to_numpy().reshape(-1, 2)
        assert np.allclose(pairs[:, 0], pairs[:, 1])


def test_physical_limits_are_respected(battery):
    rng = np.random.default_rng(1)
    prices = make_prices(rng.uniform(-50, 100, 96).tolist(), rng.uniform(-50, 100, 48).tolist())
    schedule = optimise(prices, battery, window="1D")

    charge, discharge = total(schedule, "charge"), total(schedule, "discharge")
    assert (charge <= battery.max_charge_mw + TOL).all()
    assert (discharge <= battery.max_discharge_mw + TOL).all()
    assert ((charge < TOL) | (discharge < TOL)).all()
    assert schedule["soc_mwh"].between(-TOL, battery.capacity_mwh + TOL).all()


def test_state_of_charge_follows_energy_balance(battery):
    rng = np.random.default_rng(2)
    prices = make_prices(rng.uniform(0, 100, 48).tolist(), rng.uniform(0, 100, 24).tolist())
    schedule = optimise_window(prices, battery, 1.0)

    stored = 0.5 * (battery.charge_efficiency * total(schedule, "charge")
                    - total(schedule, "discharge") / battery.discharge_efficiency)
    expected_soc = 1.0 + stored.cumsum()
    assert np.allclose(schedule["soc_mwh"], expected_soc, atol=1e-6)


def test_cannot_discharge_an_empty_battery(battery):
    prices = make_prices([100.0] * 4, [100.0] * 2)
    schedule = optimise_window(prices, battery, 0.0)
    assert total(schedule, "discharge").max() == pytest.approx(0, abs=TOL)


def test_partial_hour_is_rejected(battery):
    prices = make_prices([50.0] * 4, [50.0] * 2).iloc[:3]
    with pytest.raises(ValueError):
        optimise_window(prices, battery, 0.0)
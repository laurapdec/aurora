import pytest

from battery_model.battery import Battery


@pytest.mark.parametrize(
    "kwargs",
    [
        {"capacity_mwh": 0},
        {"max_charge_mw": -1},
        {"charge_efficiency": 0},
        {"discharge_efficiency": 1.5},
        {"initial_soc_mwh": 10},
    ],
)
def test_invalid_parameters_are_rejected(kwargs):
    with pytest.raises(ValueError):
        Battery(**kwargs)
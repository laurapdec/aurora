import pandas as pd
import pulp

from battery_model.battery import Battery

STEP_H = 0.5
STEPS_PER_HOUR = 2


def optimise(prices: pd.DataFrame, battery: Battery, window: str = "7D") -> pd.DataFrame:
    """Run the optimisation one window at a time, carrying over the state of charge."""
    results = []
    soc = battery.initial_soc_mwh
    for _, chunk in prices.groupby(pd.Grouper(freq=window)):
        if chunk.empty:
            continue
        result = optimise_window(chunk, battery, soc)
        soc = result["soc_mwh"].iloc[-1]
        results.append(result)
    return pd.concat(results)


def optimise_window(prices: pd.DataFrame, battery: Battery, initial_soc_mwh: float) -> pd.DataFrame:
    """Find the most profitable schedule for one window.

    prices must be half-hourly, start on the hour and cover whole hours.
    Half hour t belongs to hour t // 2, which is how Market 2 positions are
    kept the same for the whole hour.
    """
    n_steps = len(prices)
    if n_steps % STEPS_PER_HOUR:
        raise ValueError("Prices must cover whole hours")
    n_hours = n_steps // STEPS_PER_HOUR
    steps, hours = range(n_steps), range(n_hours)

    def power(name: str, n: int, limit: float) -> list[pulp.LpVariable]:
        return [pulp.LpVariable(f"{name}_{i}", lowBound=0, upBound=limit) for i in range(n)]

    c1 = power("charge_m1", n_steps, battery.max_charge_mw)
    d1 = power("discharge_m1", n_steps, battery.max_discharge_mw)
    c2 = power("charge_m2", n_hours, battery.max_charge_mw)
    d2 = power("discharge_m2", n_hours, battery.max_discharge_mw)
    soc = power("soc", n_steps, battery.capacity_mwh)
    is_charging = [pulp.LpVariable(f"is_charging_{t}", cat="Binary") for t in steps]

    p1 = prices["market1"].to_numpy()
    p2 = prices["market2"].to_numpy()[::STEPS_PER_HOUR]

    prob = pulp.LpProblem("battery_dispatch", pulp.LpMaximize)
    prob += pulp.lpSum(STEP_H * p1[t] * (d1[t] - c1[t]) for t in steps) + pulp.lpSum(
        p2[h] * (d2[h] - c2[h]) for h in hours
    )

    for t in steps:
        h = t // STEPS_PER_HOUR
        charge = c1[t] + c2[h]
        discharge = d1[t] + d2[h]
        previous_soc = soc[t - 1] if t else initial_soc_mwh

        # can't charge and discharge at the same time
        prob += charge <= battery.max_charge_mw * is_charging[t]
        prob += discharge <= battery.max_discharge_mw * (1 - is_charging[t])
        prob += soc[t] == previous_soc + STEP_H * (
            battery.charge_efficiency * charge - discharge / battery.discharge_efficiency
        )

    status = prob.solve(pulp.HiGHS(msg=False))
    if pulp.LpStatus[status] != "Optimal":
        raise RuntimeError(f"Solver failed: {pulp.LpStatus[status]}")

    def values(variables: list[pulp.LpVariable], repeat: int = 1) -> list[float]:
        return [v.value() for v in variables for _ in range(repeat)]

    result = pd.DataFrame(
        {
            "market1_charge_mw": values(c1),
            "market1_discharge_mw": values(d1),
            "market2_charge_mw": values(c2, STEPS_PER_HOUR),
            "market2_discharge_mw": values(d2, STEPS_PER_HOUR),
            "soc_mwh": values(soc),
        },
        index=prices.index,
    )
    result["profit_gbp"] = STEP_H * (
        prices["market1"] * (result["market1_discharge_mw"] - result["market1_charge_mw"])
        + prices["market2"] * (result["market2_discharge_mw"] - result["market2_charge_mw"])
    )
    return result
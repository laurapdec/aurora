"""Battery class with physical parameters"""

from dataclasses import dataclass

@dataclass(frozen=True)
class Battery:
    """Battery specification.

        capacity_mwh: Maximum energy stored (MWh).
        max_charge_mw: Maximum import power (MW).
        max_discharge_mw: Maximum export power (MW).
        charge_efficiency: Fraction of imported energy that gets stored.
        discharge_efficiency: Fraction of stored energy delivered to the grid.
        initial_soc_mwh: Energy stored at the start (MWh).
    """

    capacity_mwh: float = 4.0
    max_charge_mw: float = 2.0
    max_discharge_mw: float = 2.0
    charge_efficiency: float = 0.95
    discharge_efficiency: float = 0.95
    initial_soc_mwh: float = 0.0

    def __post_init__(self) -> None:
        if self.capacity_mwh <= 0:
            raise ValueError("capacity_mwh must be positive")
        if self.max_charge_mw <= 0 or self.max_discharge_mw <= 0:
            raise ValueError("power limits must be positive")
        for name in ("charge_efficiency", "discharge_efficiency"):
            if not 0 < getattr(self, name) <= 1:
                raise ValueError(f"{name} value must be larger than 0 and smaller or equal to 1")
        if not 0 <= self.initial_soc_mwh <= self.capacity_mwh:
            raise ValueError("initial_soc_mwh must be larger than or equal to 0 and smaller than or equal to capacity_mwh")
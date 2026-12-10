from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

from gsy_framework.sim_results.roi.data_classes import (
    AllocationBasis,
    BaselineMethod,
    PriceBasis,
    RoiFlag,
    RoiResult,
    SuppressionCause,
)
from gsy_framework.sim_results.roi.serialization import serialize_result


@dataclass(frozen=True)
class RoiBasis:
    """What a result rests on, so that a reader can tell how far to trust it.

    member_name and member_path are set only on the result of one co-owner.
    """

    baseline_method: BaselineMethod
    allocation_basis: AllocationBasis
    price_basis: PriceBasis
    window_start: Optional[str]
    window_days: float
    window_is_metered: bool
    ownership_share: float
    capacity_kWp: float
    capital_cost_per_kWp: float
    annual_generation_kWh: Optional[float]
    asset_name: str
    owner_name: str
    last_realised_year: Optional[int]
    inputs_observed: List[str]
    inputs_assumed: List[str]
    flags: List[RoiFlag]
    member_name: Optional[str] = None
    member_path: Optional[str] = None

    def serializable_dict(self) -> Dict:
        """Return a json serializable representation of the class."""
        basis = asdict(self)
        basis.update(
            baseline_method=self.baseline_method.value,
            allocation_basis=self.allocation_basis.value,
            price_basis=self.price_basis.value,
            flags=sorted(flag.value for flag in self.flags),
        )
        if self.member_name is None:
            del basis["member_name"], basis["member_path"]
        return basis


@dataclass(frozen=True)
class PVRoiReport:
    """RoI result of one PV, or of one co-owner of it, as the simulation results report it.

    range holds the low and high cases and is None when the result is unavailable. members is
    keyed by member area name and is None when the PV has no member results.
    """

    result: RoiResult
    basis: RoiBasis
    self_consumption_ratio: Optional[float]
    range: Optional[Dict[str, RoiResult]] = None
    members: Optional[Dict[str, "PVRoiReport"]] = None

    def serializable_dict(self) -> Dict:
        """Return a json serializable representation of the class."""
        report = serialize_result(self.result)
        report["basis"].update(self.basis.serializable_dict())
        report["self_consumption_ratio"] = self.self_consumption_ratio
        if self.range is not None:
            report["range"] = {case: serialize_result(roi) for case, roi in self.range.items()}
        if self.members is not None:
            report["members"] = {
                name: member.serializable_dict() for name, member in self.members.items()
            }
        return report


@dataclass(frozen=True)
class FailedPVRoiReport:
    """RoI result of a PV whose appraisal raised, with the error it raised.

    window_days is the simulated span the appraisal would have covered, so that a reader can file
    the failure under its own day.
    """

    error: str
    window_days: Optional[float] = None

    def serializable_dict(self) -> Dict:
        """Return a json serializable representation of the class."""
        report = {"unavailable": SuppressionCause.CALCULATION_FAILED.value, "error": self.error}
        if self.window_days is not None:
            report["window_days"] = self.window_days
        return report

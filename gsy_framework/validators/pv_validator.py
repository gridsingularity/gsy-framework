"""
Copyright 2018 Grid Singularity
This file is part of Grid Singularity Exchange.

This program is free software: you can redistribute it and/or modify it under the terms of the
GNU Affero General Public License as published by the Free Software Foundation, either version 3
of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY;
without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.
If not, see <http://www.gnu.org/licenses/>.
"""
from math import isclose, isfinite
from typing import Any, List

from gsy_framework.constants_limits import ConstSettings
from gsy_framework.exceptions import GSyDeviceException
from gsy_framework.sim_results.roi.data_classes import PVRoiParameters
from gsy_framework.validators.base_validator import BaseValidator
from gsy_framework.validators.utils import validate_range_limit

GeneralSettings = ConstSettings.GeneralSettings
PvSettings = ConstSettings.PVSettings


class PVValidator(BaseValidator):
    """Validator class for PV devices."""

    @classmethod
    def validate(cls, **kwargs):
        """Validate the energy and rate values of the device."""
        cls.validate_energy(**kwargs)
        cls.validate_rate(**kwargs)
        cls.validate_settings(**kwargs)
        cls.validate_roi(**kwargs)

    @classmethod
    def validate_energy(cls, **kwargs):
        """Validate energy values of the device."""
        if kwargs.get("panel_count") is not None:
            error_message = {
                "misconfiguration": ["PV panel count should be in between "
                                     f"{PvSettings.PANEL_COUNT_LIMIT.min} & "
                                     f"{PvSettings.PANEL_COUNT_LIMIT.max}"]}
            validate_range_limit(PvSettings.PANEL_COUNT_LIMIT.min,
                                 kwargs["panel_count"],
                                 PvSettings.PANEL_COUNT_LIMIT.max, error_message)

        if kwargs.get("capacity_kW") is not None:
            error_message = {
                "misconfiguration": ["capacity_kW should be in between "
                                     f"{PvSettings.CAPACITY_KW_LIMIT.min} & "
                                     f"{PvSettings.CAPACITY_KW_LIMIT.max}"]}
            validate_range_limit(PvSettings.CAPACITY_KW_LIMIT.min,
                                 kwargs["capacity_kW"],
                                 PvSettings.CAPACITY_KW_LIMIT.max, error_message)

        if kwargs.get("max_panel_power_W") is not None:  # deprecated
            error_message = {
                "misconfiguration": ["max_panel_power_W should be in between "
                                     f"{PvSettings.MAX_PANEL_OUTPUT_W_LIMIT.min} & "
                                     f"{PvSettings.MAX_PANEL_OUTPUT_W_LIMIT.max}"]}
            validate_range_limit(PvSettings.MAX_PANEL_OUTPUT_W_LIMIT.min,
                                 kwargs["max_panel_power_W"],
                                 PvSettings.MAX_PANEL_OUTPUT_W_LIMIT.max, error_message)

        if kwargs.get("cloud_coverage") is not None:
            if kwargs["cloud_coverage"] not in [4, 5] and kwargs.get("power_profile") is not None:
                raise GSyDeviceException(
                    {"misconfiguration": [
                        "cloud_coverage (if values 0-3) & power_profile can't be set together."]})

    @classmethod
    def validate_rate(cls, **kwargs):
        """Validate rates of the device."""
        if kwargs.get("final_selling_rate") is not None:
            error_message = {"misconfiguration": ["final_selling_rate should be in between "
                                                  f"{PvSettings.FINAL_SELLING_RATE_LIMIT.min} & "
                                                  f"{PvSettings.FINAL_SELLING_RATE_LIMIT.max}"]}
            validate_range_limit(PvSettings.FINAL_SELLING_RATE_LIMIT.min,
                                 kwargs["final_selling_rate"],
                                 PvSettings.FINAL_SELLING_RATE_LIMIT.max, error_message)

        if kwargs.get("initial_selling_rate") is not None:
            error_message = {"misconfiguration": ["initial_selling_rate should be in between "
                                                  f"{PvSettings.INITIAL_SELLING_RATE_LIMIT.min} & "
                                                  f"{PvSettings.INITIAL_SELLING_RATE_LIMIT.max}"]}
            validate_range_limit(PvSettings.INITIAL_SELLING_RATE_LIMIT.min,
                                 kwargs["initial_selling_rate"],
                                 PvSettings.INITIAL_SELLING_RATE_LIMIT.max, error_message)

        if (kwargs.get("initial_selling_rate") is not None
                and kwargs.get("final_selling_rate") is not None
                and kwargs["initial_selling_rate"] < kwargs["final_selling_rate"]):
            raise GSyDeviceException(
                {"misconfiguration": [
                    "initial_selling_rate/market_maker_rate should be greater than or equal to "
                    "final_selling_rate. Please adapt the market_maker_rate of the configuration "
                    "or the initial_selling_rate."]})

        if (kwargs.get("fit_to_limit") is True
                and kwargs.get("energy_rate_decrease_per_update") is not None):
            raise GSyDeviceException(
                {"misconfiguration": [
                    "fit_to_limit & energy_rate_decrease_per_update can't be set together."]})
        if (kwargs.get("fit_to_limit") is False
                and kwargs.get("energy_rate_decrease_per_update") is None):
            raise GSyDeviceException(
                {"misconfiguration": [
                    "energy_rate_decrease_per_update must be set if fit_to_limit is False."]})

        if kwargs.get("energy_rate_decrease_per_update") is not None:
            error_message = {
                "misconfiguration": ["energy_rate_decrease_per_update should be in between "
                                     f"{GeneralSettings.RATE_CHANGE_PER_UPDATE_LIMIT.min} & "
                                     f"{GeneralSettings.RATE_CHANGE_PER_UPDATE_LIMIT.max}"]}
            validate_range_limit(GeneralSettings.RATE_CHANGE_PER_UPDATE_LIMIT.min,
                                 kwargs["energy_rate_decrease_per_update"],
                                 GeneralSettings.RATE_CHANGE_PER_UPDATE_LIMIT.max, error_message)

    @classmethod
    def validate_settings(cls, **kwargs):
        """Validator to catch mis-configured PV parameters"""
        # validate location is provided to work with PV orientations
        if (kwargs.get("geo_tag_location") is None and kwargs.get("tilt") is not None):
            raise GSyDeviceException({"misconfiguration": [
                "Geo-coordinate for PV asset must be provided "
                "to work with PV orientations."]})

        # validate azimuth isn't out of bound
        if kwargs.get("azimuth") is not None:
            error_message = {
                "misconfiguration": ["Azimuth could only be in between 0 and 360 degrees."]}
            validate_range_limit(PvSettings.AZIMUTH_LIMIT.min, kwargs["azimuth"],
                                 PvSettings.AZIMUTH_LIMIT.max, error_message)

        # validate tilt isn't out of bound
        if kwargs.get("tilt") is not None:
            error_message = {"misconfiguration": ["tilt could only be in between "
                                                  "0 and 90 degrees."]}
            validate_range_limit(PvSettings.TILT_LIMIT.min, kwargs["tilt"],
                                 PvSettings.TILT_LIMIT.max, error_message)

    @classmethod
    def validate_roi(cls, **kwargs):
        """Validate the inputs that only the return-on-investment results use."""
        parameters = kwargs.get("roi_parameters")
        if parameters is None:
            return
        if isinstance(parameters, dict):
            try:
                parameters = PVRoiParameters.from_dict(parameters)
            except TypeError as ex:
                raise GSyDeviceException({"misconfiguration": [f"roi_parameters: {ex}"]}) from ex
        elif not isinstance(parameters, PVRoiParameters):
            raise GSyDeviceException({"misconfiguration": [
                f"roi_parameters must be a dict, got {type(parameters).__name__}"]})
        problems = [*_number_problems(parameters), *_share_problems(parameters.ownership_shares)]
        if problems:
            raise GSyDeviceException({"misconfiguration": problems})


def _number_problems(parameters: PVRoiParameters) -> List[str]:
    problems = []
    for name in ("capital_cost_per_kWp", "annual_generation_kWh"):
        value = getattr(parameters, name)
        if value is None:
            continue
        if not _is_finite_number(value):
            problems.append(f"{name} must be a finite number, got {value!r}")
        elif not value > 0:
            problems.append(f"{name} must be positive, got {value}")
    return problems


def _share_problems(shares: Any) -> List[str]:
    if not isinstance(shares, dict):
        return ["ownership_shares must be a dict of member name to share"]
    if not all(_is_finite_number(share) for share in shares.values()):
        return [f"each ownership share must be a finite number, got {shares}"]
    problems = []
    if not all(0 < share <= 1 for share in shares.values()):
        problems.append(f"each ownership share must be in (0, 1], got {shares}")
    if shares and not isclose(sum(shares.values()), 1, abs_tol=1e-4):
        problems.append(f"ownership shares must add up to 1, got {shares}")
    return problems


def _is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)

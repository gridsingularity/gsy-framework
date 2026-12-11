import json
import re
from copy import deepcopy
from dataclasses import replace
from math import inf, nan

import pytest

from gsy_framework.enums import RandomOrder
from gsy_framework.sim_results.roi.data_classes import (
    PVRoiParameters,
    RoiBaseline,
    RoiParameterSet,
)
from gsy_framework.sim_results.roi.parameters import EU_2026_1

BASELINE = {
    "fingerprint": {
        "seed": 7,
        "start_date": "2026-06-01 00:00:00+00:00",
        "sim_duration_seconds": 604800.0,
        "slot_length_seconds": 900.0,
        "tick_length_seconds": 15.0,
        "market_type": 1,
        "bid_offer_match_type": 1,
        "grid_fee_type": 1,
        "random_order": "hash",
        "areas": {
            "Community": {
                "type": "Area",
                "grid_fee_constant": 0.0,
                "grid_fee_percentage": None,
                "settings": None,
            },
            "Community/House 1": {
                "type": "LoadHoursStrategy",
                "grid_fee_constant": None,
                "grid_fee_percentage": None,
                "settings": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
            },
        },
    },
    "area_bills": {"Community/House 1": 41.2},
    "supplier_rates": {"2026-06-01T00:00": 0.3, "2026-06-01T00:15": 0.31},
}


class TestRoiParameterSet:

    @pytest.mark.parametrize(
        "changes",
        [
            {"version_id": ""},
            {"horizon_years": 0},
            {"horizon_years": 101},
            {"operating_cost_per_kWp": -0.01},
            {"replacement_cost_per_kWp": -0.01},
            {"degradation_rate": -0.01},
            {"degradation_rate": 1.0},
            {"discount_rate": -1.0},
            {"retail_escalation_rate": -1.0},
            {"export_escalation_rate": -1.0},
            {"replacement_year": 0},
            {"replacement_year": 26},
            {"discount_rate": nan},
            {"replacement_cost_per_kWp": inf},
            {"operating_cost_per_kWp": nan},
            {"retail_escalation_rate": nan},
            {"export_escalation_rate": inf},
        ],
    )
    def test_rejects_parameters_outside_their_domain(self, reference_parameters, changes):
        # Then
        with pytest.raises(ValueError):
            # When
            replace(reference_parameters, **changes)

    @pytest.mark.parametrize(
        "changes",
        [
            {"replacement_year": 25},
            {"degradation_rate": 0.0},
            {"horizon_years": 100},
            {"operating_cost_per_kWp": 0.0},
            {"replacement_cost_per_kWp": 0.0},
        ],
    )
    def test_accepts_parameters_on_the_edge_of_their_domain(self, reference_parameters, changes):
        # When
        parameters = replace(reference_parameters, **changes)

        # Then
        for name, value in changes.items():
            assert getattr(parameters, name) == value

    def test_round_trips_through_json(self):
        # Given
        serialized = json.dumps(EU_2026_1.serializable_dict())

        # When
        restored = RoiParameterSet.from_dict(json.loads(serialized))

        # Then
        assert restored == EU_2026_1
        assert restored.serializable_dict() == EU_2026_1.serializable_dict()

    def test_serializes_exactly_its_nine_parameters(self):
        # When
        serialized = EU_2026_1.serializable_dict()

        # Then
        assert set(serialized) == {
            "version_id",
            "horizon_years",
            "degradation_rate",
            "operating_cost_per_kWp",
            "retail_escalation_rate",
            "export_escalation_rate",
            "discount_rate",
            "replacement_year",
            "replacement_cost_per_kWp",
        }

    @pytest.mark.parametrize(
        "key, value, message",
        [
            ("extra", 1, "Invalid RoI parameter set: extra is not a known key."),
            (
                "discount_rate",
                "0.04",
                "Invalid RoI parameter set: discount_rate must be int or float, got str.",
            ),
            (
                "horizon_years",
                True,
                "Invalid RoI parameter set: horizon_years must be int, got bool.",
            ),
            (
                "replacement_year",
                13.0,
                "Invalid RoI parameter set: replacement_year must be int, got float.",
            ),
            (
                "degradation_rate",
                nan,
                "Invalid RoI parameter set: degradation_rate must be finite, got nan.",
            ),
            pytest.param(
                "replacement_cost_per_kWp",
                10**400,
                "Invalid RoI parameter set: replacement_cost_per_kWp must be finite, "
                "got an int too large for a float.",
                id="int too large for a float",
            ),
            ("replacement_year", 26, "Replacement year must lie within the horizon, got 26."),
        ],
    )
    def test_from_dict_rejects_an_invalid_value(self, key, value, message):
        # Given
        source = EU_2026_1.serializable_dict()
        source[key] = value

        # Then
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            # When
            RoiParameterSet.from_dict(source)

    def test_from_dict_names_every_problem(self):
        # Given
        source = EU_2026_1.serializable_dict()
        del source["discount_rate"]
        source["version_id"] = 2026

        # Then
        with pytest.raises(
            ValueError,
            match="^Invalid RoI parameter set: version_id must be str, got int, "
            "discount_rate is missing\\.$",
        ):
            # When
            RoiParameterSet.from_dict(source)

    def test_from_dict_rejects_a_source_that_is_not_a_dict(self):
        # Then
        with pytest.raises(
            ValueError,
            match="^Invalid RoI parameter set: parameter set must be dict, got list\\.$",
        ):
            # When
            RoiParameterSet.from_dict([EU_2026_1.serializable_dict()])


class TestRoiInputs:

    @pytest.mark.parametrize(
        "changes",
        [
            {"capital_cost_per_kWp": 0.0},
            {"capital_cost_per_kWp": -1300.0},
            {"ownership_share": -0.5},
            {"ownership_share": 1.5},
            {"window_generation_kWh": nan},
            {"avoided_purchase": inf},
            {"annual_generation_kWh": nan},
        ],
    )
    def test_rejects_inputs_outside_their_domain(self, reference_inputs, changes):
        # Then
        with pytest.raises(ValueError):
            # When
            replace(reference_inputs, **changes)


class TestRoiBaseline:

    def test_round_trips_through_json(self):
        # Given
        baseline = RoiBaseline.from_dict(BASELINE)

        # When
        restored = RoiBaseline.from_dict(json.loads(json.dumps(baseline.serializable_dict())))

        # Then
        assert restored == baseline
        assert restored.serializable_dict() == BASELINE
        assert restored.fingerprint.random_order is RandomOrder.HASH

    def test_names_every_invalid_key_by_its_path(self):
        # Given
        baseline = deepcopy(BASELINE)
        del baseline["fingerprint"]["areas"]["Community/House 1"]["settings"]
        baseline["fingerprint"]["seed"] = "7"
        del baseline["supplier_rates"]

        # When
        with pytest.raises(ValueError) as error:
            RoiBaseline.from_dict(baseline)

        # Then
        for expected in (
            "fingerprint.areas.Community/House 1.settings is missing",
            "fingerprint.seed must be int or None, got str",
            "supplier_rates is missing",
        ):
            assert re.search(
                f"(^Invalid RoI baseline: |, ){re.escape(expected)}(, |\\.$)", str(error.value)
            )

    @pytest.mark.parametrize(
        "keys, message",
        [
            ((), "extra is not a known key"),
            (("fingerprint",), "fingerprint.extra is not a known key"),
            (
                ("fingerprint", "areas", "Community/House 1"),
                "fingerprint.areas.Community/House 1.extra is not a known key",
            ),
        ],
    )
    def test_rejects_an_unknown_key(self, keys, message):
        # Given
        baseline = deepcopy(BASELINE)
        section = baseline
        for key in keys:
            section = section[key]
        section["extra"] = 1

        # Then
        with pytest.raises(ValueError, match=f"^Invalid RoI baseline: {re.escape(message)}\\.$"):
            # When
            RoiBaseline.from_dict(baseline)

    def test_rejects_an_unknown_random_order(self):
        # Given
        baseline = deepcopy(BASELINE)
        baseline["fingerprint"]["random_order"] = "sorted"

        # Then
        with pytest.raises(ValueError, match="fingerprint.random_order must be one of"):
            # When
            RoiBaseline.from_dict(baseline)

    def test_rejects_a_boolean_where_a_number_is_due(self):
        # Given
        baseline = deepcopy(BASELINE)
        baseline["fingerprint"]["seed"] = True

        # Then
        with pytest.raises(ValueError, match="fingerprint.seed must be int or None, got bool"):
            # When
            RoiBaseline.from_dict(baseline)

    def test_rejects_a_rate_that_is_not_a_number(self):
        # Given
        baseline = deepcopy(BASELINE)
        baseline["supplier_rates"]["2026-06-01T00:00"] = "0.3"

        # Then
        with pytest.raises(
            ValueError, match="supplier_rates.2026-06-01T00:00 must be int or float, got str"
        ):
            # When
            RoiBaseline.from_dict(baseline)

    def test_accepts_a_seed_too_large_for_a_float(self):
        # Given
        baseline = deepcopy(BASELINE)
        baseline["fingerprint"]["seed"] = 10**400

        # When
        restored = RoiBaseline.from_dict(baseline)

        # Then
        assert restored.fingerprint.seed == 10**400

    @pytest.mark.parametrize(
        "section, key, value, message",
        [
            (
                "area_bills",
                "Community/House 1",
                nan,
                "area_bills.Community/House 1 must be finite",
            ),
            (
                "fingerprint",
                "sim_duration_seconds",
                inf,
                "fingerprint.sim_duration_seconds must be finite",
            ),
            pytest.param(
                "area_bills",
                "Community/House 1",
                10**400,
                "area_bills.Community/House 1 must be finite, got an int too large for a float",
                id="int too large for a float",
            ),
        ],
    )
    def test_rejects_a_non_finite_number(self, section, key, value, message):
        # Given
        baseline = deepcopy(BASELINE)
        baseline[section][key] = value

        # Then
        with pytest.raises(ValueError, match=message):
            # When
            RoiBaseline.from_dict(baseline)

    def test_has_no_daily_bills_when_built_without_them(self):
        # Given
        loaded = RoiBaseline.from_dict(BASELINE)

        # When
        baseline = RoiBaseline(loaded.fingerprint, loaded.area_bills, loaded.supplier_rates)

        # Then
        assert baseline.daily_area_bills is None
        assert "daily_area_bills" not in baseline.serializable_dict()

    def test_round_trips_daily_bills_through_json(self):
        # Given
        source = deepcopy(BASELINE)
        source["daily_area_bills"] = {"Community/House 1": [5.9, 11.7, 17.4]}
        baseline = RoiBaseline.from_dict(source)

        # When
        restored = RoiBaseline.from_dict(json.loads(json.dumps(baseline.serializable_dict())))

        # Then
        assert restored == baseline
        assert restored.serializable_dict() == source

    def test_keeps_an_empty_daily_series_apart_from_none(self):
        # Given
        source = deepcopy(BASELINE)
        source["daily_area_bills"] = {}

        # When
        baseline = RoiBaseline.from_dict(source)

        # Then
        assert baseline.daily_area_bills == {}
        assert baseline.serializable_dict() == source

    @pytest.mark.parametrize(
        "daily_area_bills, message",
        [
            ([5.9], "daily_area_bills must be dict, got list"),
            (
                {"Community/House 1": 5.9},
                "daily_area_bills.Community/House 1 must be list, got float",
            ),
            (
                {"Community/House 1": [5.9, "11.7"]},
                "daily_area_bills.Community/House 1[1] must be int or float, got str",
            ),
            (
                {"Community/House 1": [True]},
                "daily_area_bills.Community/House 1[0] must be int or float, got bool",
            ),
            (
                {"Community/House 1": [nan]},
                "daily_area_bills.Community/House 1[0] must be finite, got nan",
            ),
            (
                {"Community/House 1": [5.9], "Community/House 2": [3.1, 6.0]},
                "daily_area_bills must hold the same number of days for every area",
            ),
        ],
    )
    def test_rejects_invalid_daily_bills(self, daily_area_bills, message):
        # Given
        baseline = deepcopy(BASELINE)
        baseline["daily_area_bills"] = daily_area_bills

        # Then
        with pytest.raises(ValueError, match=f"^Invalid RoI baseline: {re.escape(message)}\\.$"):
            # When
            RoiBaseline.from_dict(baseline)


class TestPVRoiParameters:

    def test_round_trips_through_json(self):
        # Given
        parameters = PVRoiParameters(1300, 4900, {"House 1": 0.6, "House 2": 0.4})

        # When
        serialized = json.dumps(parameters.serializable_dict())
        restored = PVRoiParameters.from_dict(json.loads(serialized))

        # Then
        assert restored == parameters

    def test_missing_shares_mean_a_single_owner(self):
        # When
        parameters = PVRoiParameters.from_dict({"capital_cost_per_kWp": 1300})

        # Then
        assert parameters.ownership_shares == {}

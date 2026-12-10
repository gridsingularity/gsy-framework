from dataclasses import replace

import pytest

from gsy_framework.sim_results.roi.appraisal import calculate_roi
from gsy_framework.sim_results.roi.parameters import EU_2026_1_RANGE
from gsy_framework.sim_results.roi.range import _case_inputs, calculate_range

OWN_CONSUMPTION_KWH = 34.6855
SOLD_KWH = 142.4439


class TestCalculateRange:

    def test_low_and_high_bracket_the_central_case(self, reference_inputs, reference_parameters):
        # Given
        central = calculate_roi(reference_inputs, reference_parameters)

        # When
        cases = calculate_range(
            reference_inputs, reference_parameters, EU_2026_1_RANGE, OWN_CONSUMPTION_KWH, SOLD_KWH
        )

        # Then
        assert cases["low"].npv.value < central.npv.value < cases["high"].npv.value
        assert (
            cases["high"].payback_years.value
            < central.payback_years.value
            < cases["low"].payback_years.value
        )

    def test_high_case_moves_at_most_the_energy_that_was_sold(
        self, reference_inputs, reference_parameters
    ):
        # Given
        sold_kWh = 1.0

        # When
        high_inputs, _ = _case_inputs(
            reference_inputs,
            reference_parameters,
            EU_2026_1_RANGE,
            OWN_CONSUMPTION_KWH,
            sold_kWh,
            case="high",
        )

        # Then
        avoided_rate = reference_inputs.avoided_purchase / OWN_CONSUMPTION_KWH
        assert high_inputs.avoided_purchase == pytest.approx(
            reference_inputs.avoided_purchase + sold_kWh * avoided_rate
        )
        assert high_inputs.sales_revenue == pytest.approx(0.0, abs=1e-12)

    def test_nothing_sold_values_moved_energy_at_zero(
        self, reference_inputs, reference_parameters
    ):
        # Given
        inputs = replace(reference_inputs, sales_revenue=0.0)

        # When
        low_inputs, _ = _case_inputs(
            inputs, reference_parameters, EU_2026_1_RANGE, OWN_CONSUMPTION_KWH, 0.0, case="low"
        )
        high_inputs, _ = _case_inputs(
            inputs, reference_parameters, EU_2026_1_RANGE, OWN_CONSUMPTION_KWH, 0.0, case="high"
        )

        # Then
        assert low_inputs.avoided_purchase == pytest.approx(0.75 * inputs.avoided_purchase)
        assert low_inputs.sales_revenue == 0.0
        assert high_inputs.avoided_purchase == inputs.avoided_purchase
        assert high_inputs.sales_revenue == 0.0

    def test_cases_name_their_own_parameters(self, reference_inputs, reference_parameters):
        # Given / When
        cases = calculate_range(
            reference_inputs, reference_parameters, EU_2026_1_RANGE, OWN_CONSUMPTION_KWH, SOLD_KWH
        )

        # Then
        assert cases["low"].parameter_set_version == "EU-2026.1/low"
        assert cases["high"].parameter_set_version == "EU-2026.1/high"

import pytest
from jsonschema import ValidationError

from gsy_framework.scenario_validators import scenario_validator
from gsy_framework.schema.validators import AVROSchemaSerializer, get_schema_validator

EV_CHARGER_UUID = "2afdc8ea-25d5-49d8-b8cd-bebac604b0c6"

EV_CHARGER_FROM_THE_UI = {
    "name": "EV 1",
    "type": "EVCharger",
    "uuid": EV_CHARGER_UUID,
    "allow_external_connection": False,
    "libraryUUID": None,
    "address": None,
    "geo_tag_location": [13.4, 52.5],
    "grid_integration": 0,
    "maximum_power_rating_kW": 11,
    "preferred_charging_power": None,
    "charging_efficiency": None,
    "charging_sessions": None,
    "initial_selling_rate": 30,
    "final_selling_rate": 25.1,
    "initial_buying_rate": 0,
    "final_buying_rate": 24.9,
    "fit_to_limit": True,
    "energy_rate_increase_per_update": None,
    "energy_rate_decrease_per_update": None,
    "update_interval": 1,
}


def _validate_launch_scenario_with(child):
    scenario = {
        "name": "Home 1",
        "uuid": "bd867ebb-f3c8-4d8d-926a-a4181fa86c3a",
        "tags": None,
        "children": [child],
    }
    return get_schema_validator("launch_simulation_scenario").validate(scenario)


class TestEVChargerSchemas:

    @staticmethod
    def test_simulation_state_accepts_the_ev_charger_state():
        state = {
            "areas": {
                EV_CHARGER_UUID: {
                    "energy_to_buy_kWh": {"2021-08-01T00:00": 0.0, "2021-08-01T00:15": 2.5},
                    "sessions_energy_kWh": {
                        "2021-08-01T00:00:00Z/60/0": 10.0,
                        "2021-08-01T00:00:00Z/60/1": 22.5,
                    },
                }
            }
        }

        is_valid, errors = AVROSchemaSerializer("simulation_state").validate(state)

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_simulation_state_accepts_an_ev_charger_without_sessions():
        state = {"areas": {EV_CHARGER_UUID: {"energy_to_buy_kWh": {}, "sessions_energy_kWh": {}}}}

        assert AVROSchemaSerializer("simulation_state").validate(state)[0] is True

    @staticmethod
    def test_raw_data_accepts_an_idle_ev_charger():
        raw_data = {
            EV_CHARGER_UUID: {
                "bids": [],
                "offers": [],
                "trades": [],
                "market_fee": 0.0,
                "status": 0,
            }
        }

        is_valid, errors = AVROSchemaSerializer("simulation_raw_data").validate(raw_data)

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_raw_data_accepts_an_active_ev_charger():
        raw_data = {
            EV_CHARGER_UUID: {
                "bids": [],
                "offers": [],
                "trades": [],
                "market_fee": 0.0,
                "status": 1,
                "active_sessions_count": 1,
                "total_stored_energy_kWh": 14.475,
                "min_soc_%": 24.125,
                "max_soc_%": 24.125,
                "sessions": [
                    {"session_id": "EV-1-CAP60", "soc_%": 24.125, "energy_kWh": 14.475}
                ],
            }
        }

        is_valid, errors = AVROSchemaSerializer("simulation_raw_data").validate(raw_data)

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_scm_raw_data_accepts_an_idle_ev_charger():
        raw_data = {EV_CHARGER_UUID: {"status": "IDLE"}}

        is_valid, errors = get_schema_validator("scm_simulation_raw_data").validate(raw_data)

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_scm_raw_data_accepts_an_active_ev_charger():
        raw_data = {
            EV_CHARGER_UUID: {
                "status": "ACTIVE",
                "active_sessions_count": 2,
                "total_stored_energy_kWh": 32.5,
                "min_soc_%": 25.0,
                "max_soc_%": 60.0,
                "energy_to_buy_kWh": 2.5,
            }
        }

        assert get_schema_validator("scm_simulation_raw_data").validate(raw_data)[0] is True

    @staticmethod
    @pytest.mark.parametrize(
        "maximum_power_rating, charging_sessions", [(11, []), (None, None)]
    )
    def test_scenario_schema_accepts_an_ev_charger_on_its_own(
        maximum_power_rating, charging_sessions
    ):
        scenario_validator(
            {
                "name": "EV 1",
                "type": "EVCharger",
                "uuid": EV_CHARGER_UUID,
                "maximum_power_rating_kW": maximum_power_rating,
                "charging_sessions": charging_sessions,
            }
        )

    @staticmethod
    def test_scenario_schema_accepts_an_ev_charger_from_the_ui():
        scenario_validator(EV_CHARGER_FROM_THE_UI)

    @staticmethod
    def test_scenario_schema_accepts_an_ev_charger_with_every_optional_field_empty():
        scenario_validator(
            {
                **EV_CHARGER_FROM_THE_UI,
                "grid_integration": None,
                "maximum_power_rating_kW": None,
                "initial_selling_rate": None,
                "final_selling_rate": None,
                "initial_buying_rate": None,
                "final_buying_rate": None,
                "fit_to_limit": None,
                "update_interval": None,
            }
        )

    @staticmethod
    def test_scenario_schema_rejects_an_ev_charger_with_a_fractional_grid_integration():
        with pytest.raises(ValidationError):
            scenario_validator({**EV_CHARGER_FROM_THE_UI, "grid_integration": 0.5})

    @staticmethod
    def test_launch_scenario_accepts_an_ev_charger():
        is_valid, errors = _validate_launch_scenario_with(
            {
                "name": "EV 1",
                "type": "EVCharger",
                "display_type": "EVCharger",
                "uuid": EV_CHARGER_UUID,
                "geo_tag_location": [13.4, 52.5],
                "maximum_power_rating_kW": 11,
                "charging_sessions": [
                    {
                        "plug_in_time": "2021-08-01T08:00",
                        "duration_minutes": 120,
                        "initial_soc_percent": None,
                        "min_soc_percent": None,
                        "battery_capacity_kWh": None,
                    }
                ],
            }
        )

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_launch_scenario_accepts_an_ev_charger_from_the_ui():
        is_valid, errors = _validate_launch_scenario_with(
            {**EV_CHARGER_FROM_THE_UI, "display_type": "EVCharger"}
        )

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_launch_scenario_accepts_an_ev_charger_without_charging_sessions():
        is_valid, errors = _validate_launch_scenario_with(
            {
                "name": "EV 1",
                "type": "EVCharger",
                "display_type": "EVCharger",
                "uuid": EV_CHARGER_UUID,
                "geo_tag_location": [13.4, 52.5],
                "allow_external_connection": None,
                "maximum_power_rating_kW": 11,
            }
        )

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_launch_scenario_still_accepts_a_heat_pump():
        is_valid, errors = _validate_launch_scenario_with(
            {
                "name": "Heat Pump 1",
                "type": "HeatPump",
                "display_type": "HeatPump",
                "uuid": "0e8e0d6f-7cb3-4c8e-9a4a-0d2f4b1a6c11",
                "maximum_power_rating_kW": 3,
                "min_temp_C": 50,
                "max_temp_C": 60,
                "initial_temp_C": 55,
                "tank_volume_l": 500,
                "source_type": 0,
            }
        )

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_launch_scenario_rejects_a_heat_pump_without_its_temperatures():
        is_valid, _ = _validate_launch_scenario_with(
            {
                "name": "Heat Pump 1",
                "type": "HeatPump",
                "display_type": "HeatPump",
                "uuid": "0e8e0d6f-7cb3-4c8e-9a4a-0d2f4b1a6c11",
                "maximum_power_rating_kW": 3,
            }
        )

        assert is_valid is False

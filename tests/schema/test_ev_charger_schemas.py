import pytest

from gsy_framework.scenario_validators import scenario_validator
from gsy_framework.schema.validators import AVROSchemaSerializer, get_schema_validator

EV_CHARGER_UUID = "2afdc8ea-25d5-49d8-b8cd-bebac604b0c6"


class TestEVChargerSchemas:

    @staticmethod
    def test_simulation_state_accepts_the_ev_charger_state():
        state = {
            "areas": {
                EV_CHARGER_UUID: {
                    "energy_to_buy_kWh": {"2021-08-01T00:00": 0.0, "2021-08-01T00:15": 2.5},
                    "sessions_energy_kWh": [10.0, 22.5],
                }
            }
        }

        is_valid, errors = AVROSchemaSerializer("simulation_state").validate(state)

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_simulation_state_accepts_an_ev_charger_without_sessions():
        state = {
            "areas": {EV_CHARGER_UUID: {"energy_to_buy_kWh": {}, "sessions_energy_kWh": []}}
        }

        assert AVROSchemaSerializer("simulation_state").validate(state)[0] is True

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
    def test_launch_scenario_accepts_an_ev_charger():
        scenario = {
            "name": "Home 1",
            "uuid": "bd867ebb-f3c8-4d8d-926a-a4181fa86c3a",
            "tags": None,
            "children": [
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
            ],
        }

        is_valid, errors = get_schema_validator("launch_simulation_scenario").validate(scenario)

        assert errors == ""
        assert is_valid is True

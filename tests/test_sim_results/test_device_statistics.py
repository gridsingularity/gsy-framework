from gsy_framework.sim_results.device_statistics import DeviceStatistics
from tests.test_sim_results.constants import (
    TEST_CORE_STATS,
    TEST_AREA_RESULTS_DICT,
    current_market_slot,
)


class TestDeviceStatistics:

    @staticmethod
    def test_device_statistics_are_correctly_calculated():
        device_statistics = DeviceStatistics(True)
        device_statistics.update(TEST_AREA_RESULTS_DICT, TEST_CORE_STATS, current_market_slot)
        expected_results = {
            "House 2": {
                "H2 General Load": {
                    "trade_price_eur": {current_market_slot: [0.1771186441]},
                    "min_trade_price_eur": {current_market_slot: 0.17711864},
                    "max_trade_price_eur": {current_market_slot: 0.17711864},
                    "trade_energy_kWh": {current_market_slot: 0.2},
                    "min_trade_energy_kWh": {current_market_slot: 0.2},
                    "max_trade_energy_kWh": {current_market_slot: 0.2},
                    "load_profile_kWh": {current_market_slot: 0.2},
                    "min_load_profile_kWh": {current_market_slot: 0.2},
                    "max_load_profile_kWh": {current_market_slot: 0.2},
                },
                "H2 PV": {
                    "trade_price_eur": {current_market_slot: [0.1771186441]},
                    "min_trade_price_eur": {current_market_slot: 0.17711864},
                    "max_trade_price_eur": {current_market_slot: 0.17711864},
                    "trade_energy_kWh": {current_market_slot: -0.2},
                    "min_trade_energy_kWh": {current_market_slot: -0.2},
                    "max_trade_energy_kWh": {current_market_slot: -0.2},
                    "pv_production_kWh": {current_market_slot: 0.3108},
                    "min_pv_production_kWh": {current_market_slot: 0.3108},
                    "max_pv_production_kWh": {current_market_slot: 0.3108},
                },
                "H2 HeatPump": {
                    "trade_price_eur": {current_market_slot: None},
                    "min_trade_price_eur": {current_market_slot: None},
                    "max_trade_price_eur": {current_market_slot: None},
                    "trade_energy_kWh": {current_market_slot: 0},
                    "min_trade_energy_kWh": {current_market_slot: 0},
                    "max_trade_energy_kWh": {current_market_slot: 0},
                    "energy_consumption_kWh": {current_market_slot: 10},
                    "average_soc": {current_market_slot: 50},
                    "min_average_soc": {current_market_slot: 50},
                    "max_average_soc": {current_market_slot: 50},
                },
            }
        }

        assert expected_results == device_statistics.device_stats_dict

    @staticmethod
    def _ev_charger_statistics(ev_charger_stats):
        area_dict = {
            "name": "House",
            "uuid": "house-uuid",
            "type": "Area",
            "children": [
                {
                    "name": "EV Charger",
                    "uuid": "ev-uuid",
                    "parent_uuid": "house-uuid",
                    "type": "EVChargerStrategy",
                    "children": [],
                }
            ],
        }
        core_stats = {
            "house-uuid": {"bids": [], "offers": [], "trades": [], "market_fee": 0.0},
            "ev-uuid": {"bids": [], "offers": [], "trades": [], "market_fee": 0.0}
            | ev_charger_stats,
        }
        device_statistics = DeviceStatistics(False)
        device_statistics.update(area_dict, core_stats, current_market_slot)
        return device_statistics.current_stats_dict["ev-uuid"]

    def test_ev_charger_soc_is_the_mean_soc_of_its_sessions(self):
        statistics = self._ev_charger_statistics(
            {
                "status": 1,
                "sessions": [
                    {"session_id": "a", "soc_%": 20.0, "energy_kWh": 12.0},
                    {"session_id": "b", "soc_%": 50.0, "energy_kWh": 20.0},
                ],
            }
        )

        assert statistics["soc_history_%"] == {current_market_slot: 35.0}
        assert statistics["min_soc_history_%"] == {current_market_slot: 35.0}
        assert statistics["max_soc_history_%"] == {current_market_slot: 35.0}

    def test_idle_ev_charger_has_no_soc(self):
        statistics = self._ev_charger_statistics({"status": 0})

        assert statistics["soc_history_%"] == {current_market_slot: None}
        assert statistics["trade_energy_kWh"] == {current_market_slot: 0}

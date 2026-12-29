from gsy_framework.schema.validators import AVROSchemaSerializer

GENERAL_STATE = {
    "paused": False,
    "seed": 0,
    "sim_status": "running",
    "stopped": False,
    "simulation_id": "82c04fa0-0b30-4f21-b339-ba502fca8ec9",
    "run_start": "2026-12-18T13:43",
    "paused_time": 0,
    "slot_number": 38,
    "slot_length_realtime_s": 0,
}

PV_STATS = {
    "own_use_kWh": 1.5,
    "avoided_purchase": 45.0,
    "sold_kWh": 0.5,
    "sales_revenue": 10.0,
    "generation_kWh": 2.0,
}

ROI_STATE = {
    "completed_slots": 97,
    "current_slot": "2026-12-19 00:15:00+00:00",
    "done_bills": {"home-uuid": 2.25, "pv-uuid": -1.5},
    "slot_bills": {"home-uuid": 0.9},
    "supplier_rates": {"2026-12-18 00:00:00+00:00": 30, "2026-12-18 00:15:00+00:00": 29.5},
    "paths": {"home-uuid": "Grid/Home", "pv-uuid": "Grid/Home/PV"},
    "failure": None,
    "daily_bills": {"Grid/Home": [11.9], "Grid/Home/PV": [-2.98]},
    "daily_bills_are_whole": True,
    "completed_days": 1,
    "day_slots": 96,
    "records": {"pv-uuid": {"done": PV_STATS, "slot": PV_STATS, "day": PV_STATS}},
}


def _validate_general_state(general_state):
    return AVROSchemaSerializer("simulation_state").validate(
        {"general": general_state, "areas": {}}
    )


class TestSimulationStateRoiSchema:

    @staticmethod
    def test_simulation_state_accepts_the_roi_collector_state():
        is_valid, errors = _validate_general_state({**GENERAL_STATE, "roi": ROI_STATE})

        assert errors == ""
        assert is_valid is True

    @staticmethod
    def test_simulation_state_accepts_the_roi_state_of_a_run_that_has_not_started():
        roi_state = {
            **ROI_STATE,
            "completed_slots": 0,
            "current_slot": None,
            "done_bills": {},
            "slot_bills": {},
            "supplier_rates": {},
            "paths": {},
            "daily_bills": {},
            "completed_days": 0,
            "day_slots": 0,
            "records": {},
        }

        assert _validate_general_state({**GENERAL_STATE, "roi": roi_state})[0] is True

    @staticmethod
    def test_simulation_state_accepts_a_failed_roi_collection():
        roi_state = {**ROI_STATE, "failure": "collection_failed: division by zero"}

        assert _validate_general_state({**GENERAL_STATE, "roi": roi_state})[0] is True

    @staticmethod
    def test_simulation_state_accepts_a_roi_state_saved_without_the_daily_bills():
        roi_state = {
            name: value
            for name, value in ROI_STATE.items()
            if name
            not in ("daily_bills", "daily_bills_are_whole", "completed_days", "day_slots")
        }

        assert _validate_general_state({**GENERAL_STATE, "roi": roi_state})[0] is True

    @staticmethod
    def test_simulation_state_still_accepts_a_general_state_without_roi():
        assert _validate_general_state(GENERAL_STATE)[0] is True

    @staticmethod
    def test_simulation_state_rejects_a_roi_state_with_an_unknown_field():
        roi_state = {**ROI_STATE, "unknown": 1}

        assert _validate_general_state({**GENERAL_STATE, "roi": roi_state})[0] is False

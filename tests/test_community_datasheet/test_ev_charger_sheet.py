from datetime import datetime
from unittest.mock import patch

import pytest
from openpyxl import Workbook, load_workbook

from gsy_framework.community_datasheet.community_datasheet_parser import CommunityDatasheetParser
from gsy_framework.community_datasheet.exceptions import CommunityDatasheetException
from gsy_framework.community_datasheet.row_converters import EVChargingSessionRowConverter
from gsy_framework.community_datasheet.sheet_headers import EVChargingSessionsSheetHeader

COORDINATES = (13.4, 52.5)


SESSIONS_HEADER = (
    "Member name",
    "EV charger name",
    "Plug-in time",
    "Duration [min]",
    "Initial SoC [%]",
    "Minimum SoC [%]",
    "Battery capacity [kWh]",
)


def _write_datasheet(
    path, ev_charger_rows=None, session_rows=None, sessions_header=SESSIONS_HEADER, load_rows=()
):
    workbook = Workbook()
    workbook.remove(workbook.active)
    sheets = {
        "General settings": [
            ("Start Date", "[YYYY-MM-DD]", datetime(2021, 8, 1)),
            ("End Date", "[YYYY-MM-DD]", datetime(2021, 8, 2)),
            ("Slot Length", "[h:mm]", "0:15"),
            ("Currency", "select from the list", "EUR"),
        ],
        "Advanced settings": [("Coefficient algorithm", "[text]", "static")],
        "Community Members": [
            (
                "Member name",
                "Email",
                "ZIP code",
                "Location/Address",
                "Utility price",
                "Feed-in Tariff",
                "Coefficient",
            ),
            ("[text]", "[text]", "[zip code]", "[text]", "[-/kWh]", "[-/kWh]", "[-]"),
            ("Home 1", "home-1@example.com", 10965, "Berlin", 0.3, 0.07, 1),
        ],
        "Load": [("Member name", "Load name"), *load_rows],
        "PV": [("Member name", "PV name", "Capacity [kW]", "Tilt [°]", "Azimuth [°]")],
        "Storage": [("Member name", "Battery name")],
        "Heat Pump": [("Member name", "Heat Pump name")],
        "Profiles": [("Datetime",), ("[YYYY-MM-DD HH:mm]",)],
    }
    if ev_charger_rows is not None:
        sheets["EV Charger"] = [
            ("Member name", "EV charger name", "Maximum power rating [kW]"),
            *ev_charger_rows,
        ]
    if session_rows is not None:
        sheets["EV Charging Sessions"] = [sessions_header, *session_rows]
    for title, rows in sheets.items():
        worksheet = workbook.create_sheet(title)
        for row in rows:
            worksheet.append(row)
    workbook.save(path)
    return path


def _session_row(duration, optional_cell):
    return {
        EVChargingSessionsSheetHeader.EV_CHARGER_NAME.value: "EV 1",
        EVChargingSessionsSheetHeader.PLUG_IN_TIME.value: "2021-08-01 08:00",
        EVChargingSessionsSheetHeader.DURATION_MINUTES.value: duration,
        EVChargingSessionsSheetHeader.INITIAL_SOC_PERCENT.value: optional_cell,
        EVChargingSessionsSheetHeader.MIN_SOC_PERCENT.value: optional_cell,
        EVChargingSessionsSheetHeader.BATTERY_CAPACITY_KWH.value: optional_cell,
    }


@pytest.fixture(name="parse")
def fixture_parse():
    with patch(
        "gsy_framework.community_datasheet.row_converters.AssetCoordinatesBuilder"
    ) as builder_cls_mock:
        builder_cls_mock.return_value.get_member_coordinates.return_value = COORDINATES
        yield lambda path: CommunityDatasheetParser(filename=path).parse()


class TestEVChargerSheet:

    @staticmethod
    def test_ev_charger_rows_become_assets_of_their_member(parse, tmp_path):
        datasheet = parse(_write_datasheet(tmp_path / "cds.xlsx", [("Home 1", "EV 1", 11)]))

        ev_charger = {
            "name": "EV 1",
            "type": "EVCharger",
            "uuid": datasheet.ev_chargers["Home 1"][0]["uuid"],
            "maximum_power_rating_kW": 11,
            "charging_sessions": [],
            "geo_tag_location": COORDINATES,
        }
        community = datasheet.grid["children"][1]
        assert datasheet.ev_chargers == {"Home 1": [ev_charger]}
        assert community["children"][0]["children"] == [ev_charger]
        assert datasheet.members["Home 1"]["asset_count"] == 1

    @staticmethod
    def test_datasheet_without_ev_charger_sheet_parses(parse, tmp_path):
        datasheet = parse(_write_datasheet(tmp_path / "cds.xlsx"))

        assert datasheet.ev_chargers == {}
        assert datasheet.grid["children"][1]["children"][0]["children"] == []

    @staticmethod
    def test_ev_charger_without_power_rating_is_rejected(parse, tmp_path):
        path = _write_datasheet(tmp_path / "cds.xlsx", [("Home 1", "EV 1", None)])

        with pytest.raises(CommunityDatasheetException, match="maximum power rating"):
            parse(path)

    @staticmethod
    @pytest.mark.parametrize("power_rating", ["abc", True])
    def test_non_numeric_power_rating_is_rejected(parse, tmp_path, power_rating):
        path = _write_datasheet(tmp_path / "cds.xlsx", [("Home 1", "EV 1", power_rating)])

        with pytest.raises(CommunityDatasheetException, match="not a number"):
            parse(path)

    @staticmethod
    def test_ev_charger_sharing_a_name_with_another_asset_is_rejected(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx", [("Home 1", "Shared", 11)], load_rows=[("Home 1", "Shared")]
        )

        with pytest.raises(CommunityDatasheetException, match="Asset names must be unique"):
            parse(path)

    @staticmethod
    def test_unknown_sheet_is_still_rejected(parse, tmp_path):
        path = _write_datasheet(tmp_path / "cds.xlsx")
        workbook = load_workbook(path)
        workbook.create_sheet("Wind")
        workbook.save(path)

        with pytest.raises(CommunityDatasheetException, match="should contain"):
            parse(path)

    @staticmethod
    def test_datasheet_without_a_required_sheet_is_rejected(parse, tmp_path):
        path = _write_datasheet(tmp_path / "cds.xlsx")
        workbook = load_workbook(path)
        workbook.remove(workbook["Storage"])
        workbook.save(path)

        with pytest.raises(CommunityDatasheetException, match="should contain"):
            parse(path)

    @staticmethod
    def test_ev_chargers_whose_names_differ_only_by_spaces_are_rejected(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx", [("Home 1", "EV 1", 11), ("Home 1", "EV 1 ", 7)]
        )

        with pytest.raises(CommunityDatasheetException, match="Asset names must be unique"):
            parse(path)

    @staticmethod
    def test_numeric_ev_charger_name_is_stored_as_text(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", 7, 11)],
            [("Home 1", 7, datetime(2021, 8, 1, 8), 60, None, None, None)],
        )

        datasheet = parse(path)

        ev_charger = datasheet.ev_chargers["Home 1"][0]
        assert ev_charger["name"] == "7"
        assert len(ev_charger["charging_sessions"]) == 1

    @staticmethod
    def test_ev_charger_of_an_unknown_member_is_rejected(parse, tmp_path):
        path = _write_datasheet(tmp_path / "cds.xlsx", [("Home 9", "EV 1", 11)])

        with pytest.raises(CommunityDatasheetException, match="Home 9"):
            parse(path)


class TestEVChargingSessionsSheet:

    @staticmethod
    def test_session_rows_become_charging_sessions_of_their_ev_charger(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11), ("Home 1", "EV 2", 7)],
            [
                ("Home 1", "EV 1", datetime(2021, 8, 1, 8, 0), 120, 20, 80, 60),
                ("Home 1", "EV 1", "2021-08-01 18:30", 60, None, None, None),
            ],
        )

        datasheet = parse(path)

        ev_chargers = datasheet.grid["children"][1]["children"][0]["children"]
        assert [ev_charger["charging_sessions"] for ev_charger in ev_chargers] == [
            [
                {
                    "plug_in_time": "2021-08-01T08:00",
                    "duration_minutes": 120,
                    "initial_soc_percent": 20,
                    "min_soc_percent": 80,
                    "battery_capacity_kWh": 60,
                },
                {
                    "plug_in_time": "2021-08-01T18:30",
                    "duration_minutes": 60,
                    "initial_soc_percent": None,
                    "min_soc_percent": None,
                    "battery_capacity_kWh": None,
                },
            ],
            [],
        ]

    @staticmethod
    def test_session_of_an_unknown_ev_charger_is_rejected(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [("Home 1", "EV 9", datetime(2021, 8, 1, 8, 0), 120, 20, 80, 60)],
        )

        with pytest.raises(CommunityDatasheetException, match="EV 9"):
            parse(path)

    @staticmethod
    @pytest.mark.parametrize("plug_in_time", ["8:00", "2021-08-01", "soon", "now"])
    def test_plug_in_time_without_date_and_time_is_rejected(parse, tmp_path, plug_in_time):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [("Home 1", "EV 1", plug_in_time, 120, 20, 80, 60)],
        )

        with pytest.raises(CommunityDatasheetException, match="not a date and time"):
            parse(path)

    @staticmethod
    def test_session_without_duration_is_rejected(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [("Home 1", "EV 1", datetime(2021, 8, 1, 8, 0), None, 20, 80, 60)],
        )

        with pytest.raises(CommunityDatasheetException, match="duration"):
            parse(path)

    @staticmethod
    def test_sessions_sheet_without_a_required_column_is_rejected(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [("Home 1", "EV 1", datetime(2021, 8, 1, 8))],
            sessions_header=SESSIONS_HEADER[:3],
        )

        with pytest.raises(CommunityDatasheetException, match="duration"):
            parse(path)

    @staticmethod
    def test_datasheet_without_sessions_sheet_parses(parse, tmp_path):
        datasheet = parse(_write_datasheet(tmp_path / "cds.xlsx", [("Home 1", "EV 1", 11)]))

        assert datasheet.ev_charging_sessions == {}
        assert datasheet.ev_chargers["Home 1"][0]["charging_sessions"] == []

    @staticmethod
    def test_sessions_sheet_without_optional_columns_parses(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [("Home 1", "EV 1", datetime(2021, 8, 1, 8), 60)],
            sessions_header=SESSIONS_HEADER[:4],
        )

        datasheet = parse(path)

        assert datasheet.ev_chargers["Home 1"][0]["charging_sessions"] == [
            {
                "plug_in_time": "2021-08-01T08:00",
                "duration_minutes": 60,
                "initial_soc_percent": None,
                "min_soc_percent": None,
                "battery_capacity_kWh": None,
            }
        ]

    @staticmethod
    @pytest.mark.parametrize("blank", [" ", "   "])
    def test_session_with_blank_optional_cells_parses(parse, tmp_path, blank):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [("Home 1", "EV 1", datetime(2021, 8, 1, 8), 60, blank, blank, blank)],
        )

        datasheet = parse(path)

        assert datasheet.ev_chargers["Home 1"][0]["charging_sessions"] == [
            {
                "plug_in_time": "2021-08-01T08:00",
                "duration_minutes": 60,
                "initial_soc_percent": None,
                "min_soc_percent": None,
                "battery_capacity_kWh": None,
            }
        ]

    @staticmethod
    @pytest.mark.parametrize("blank", ["", "  ", "\t", "\xa0"])
    def test_session_row_with_blank_optional_cells_stores_none(blank):
        session = EVChargingSessionRowConverter.convert(_session_row(60, blank))

        assert session == {
            "ev_charger_name": "EV 1",
            "plug_in_time": "2021-08-01T08:00",
            "duration_minutes": 60,
            "initial_soc_percent": None,
            "min_soc_percent": None,
            "battery_capacity_kWh": None,
        }

    @staticmethod
    @pytest.mark.parametrize("blank, message", [("", "Missing values"), ("  ", "not a number")])
    def test_session_row_with_blank_duration_is_rejected(blank, message):
        with pytest.raises(CommunityDatasheetException, match=message):
            EVChargingSessionRowConverter.convert(_session_row(blank, None))

    @staticmethod
    def test_plug_in_time_with_offset_is_converted_to_utc(parse, tmp_path):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [("Home 1", "EV 1", "2021-08-01T18:30+02:00", 60, None, None, None)],
        )

        datasheet = parse(path)

        session = datasheet.ev_chargers["Home 1"][0]["charging_sessions"][0]
        assert session["plug_in_time"] == "2021-08-01T16:30"

    @staticmethod
    @pytest.mark.parametrize(
        "ev_charger_name, session_ev_charger_name", [("EV 1", "EV 1 "), (" EV 1", "EV 1")]
    )
    def test_session_matches_ev_charger_name_with_surrounding_spaces(
        parse, tmp_path, ev_charger_name, session_ev_charger_name
    ):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", ev_charger_name, 11)],
            [("Home 1", session_ev_charger_name, datetime(2021, 8, 1, 8), 60, None, None, None)],
        )

        datasheet = parse(path)

        ev_charger = datasheet.ev_chargers["Home 1"][0]
        assert ev_charger["name"] == "EV 1"
        assert len(ev_charger["charging_sessions"]) == 1

    @staticmethod
    @pytest.mark.parametrize(
        "duration, initial_soc, battery_capacity",
        [("2h", 20, 60), (120, "high", 60), (120, 20, "big")],
    )
    def test_non_numeric_session_value_is_rejected(
        parse, tmp_path, duration, initial_soc, battery_capacity
    ):
        path = _write_datasheet(
            tmp_path / "cds.xlsx",
            [("Home 1", "EV 1", 11)],
            [
                (
                    "Home 1",
                    "EV 1",
                    datetime(2021, 8, 1, 8),
                    duration,
                    initial_soc,
                    80,
                    battery_capacity,
                )
            ],
        )

        with pytest.raises(CommunityDatasheetException, match="not a number"):
            parse(path)

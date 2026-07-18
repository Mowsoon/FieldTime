import io
import pytest
from datetime import date, datetime, timezone
from unittest.mock import MagicMock
import openpyxl

from src.domain.services.excel_exporter import TimesheetExcelExporter
from src.domain.models import TimesheetStatus, PlanningSlot, TimesheetActionType, UnavailabilitySlot


def test_group_timesheets_by_date():
    ts1 = MagicMock()
    ts1.start_time.date.return_value = date(2023, 1, 1)

    ts2 = MagicMock()
    ts2.start_time.date.return_value = date(2023, 1, 1)

    ts3 = MagicMock()
    ts3.start_time.date.return_value = date(2023, 1, 2)

    grouped = TimesheetExcelExporter._group_timesheets_by_date([ts1, ts2, ts3])
    assert len(grouped) == 2
    assert len(grouped[date(2023, 1, 1)]) == 2
    assert len(grouped[date(2023, 1, 2)]) == 1


def test_build_lucca_rows():
    email = "t@t.com"
    date_str = "2023-01-01"

    # 1. Full day same type
    reg = {
        (date_str, "AM"): PlanningSlot(date=date_str, period="AM", type="Congé"),
        (date_str, "PM"): PlanningSlot(date=date_str, period="PM", type="Congé"),
    }
    assert TimesheetExcelExporter._build_lucca_rows(email, date_str, reg) == [
        [email, date_str, "Congé", "09:00", "17:30", "", ""]
    ]

    # 2. Different types AM/PM
    reg2 = {
        (date_str, "AM"): PlanningSlot(date=date_str, period="AM", type="Congé"),
        (date_str, "PM"): PlanningSlot(date=date_str, period="PM", type="Maladie"),
    }
    res2 = TimesheetExcelExporter._build_lucca_rows(email, date_str, reg2)
    assert len(res2) == 2
    assert res2[0][2] == "Congé"
    assert res2[1][2] == "Maladie"

    # 3. AM Only
    reg3 = {
        (date_str, "AM"): PlanningSlot(date=date_str, period="AM", type="Congé"),
    }
    res3 = TimesheetExcelExporter._build_lucca_rows(email, date_str, reg3)
    assert len(res3) == 1
    assert res3[0][3] == "09:00"
    assert res3[0][4] == "12:30"

    # 4. PM Only
    reg4 = {
        (date_str, "PM"): PlanningSlot(date=date_str, period="PM", type="Congé"),
    }
    res4 = TimesheetExcelExporter._build_lucca_rows(email, date_str, reg4)
    assert len(res4) == 1
    assert res4[0][3] == "13:30"
    assert res4[0][4] == "17:30"

    # 5. Empty
    assert TimesheetExcelExporter._build_lucca_rows(email, date_str, {}) == []


def test_build_timesheet_row():
    email = "t@t.com"
    date_str = "2023-01-01"

    def make_ts(hour, has_end=True):
        ts = MagicMock()
        ts.start_time = datetime(2023, 1, 1, hour, 0)
        if has_end:
            ts.end_time = datetime(2023, 1, 1, hour + 2, 0)
        else:
            del ts.end_time
        ts.action_type = TimesheetActionType.INTERVENTION
        ts.payload = {"project_id": "euNetworks - BT - P13608\nJohn Doe"}
        return ts

    ts_am = make_ts(10)
    ts_pm = make_ts(14, has_end=False)

    # Conflicts
    assert TimesheetExcelExporter._build_timesheet_row(email, date_str, ts_am, True, False) is None
    assert TimesheetExcelExporter._build_timesheet_row(email, date_str, ts_pm, False, True) is None

    # Success AM
    res_am = TimesheetExcelExporter._build_timesheet_row(email, date_str, ts_am, False, False)
    assert res_am == [
        email,
        date_str,
        TimesheetActionType.INTERVENTION.value,
        "10:00",
        "12:00",
        "P13608",
        "John Doe",
    ]

    # Success PM (no end time fallback)
    res_pm = TimesheetExcelExporter._build_timesheet_row(email, date_str, ts_pm, False, False)
    assert res_pm == [
        email,
        date_str,
        TimesheetActionType.INTERVENTION.value,
        "14:00",
        "",
        "P13608",
        "John Doe",
    ]

    # Fallback attributes
    ts_fallback = make_ts(10)
    del ts_fallback.action_type
    ts_fallback.payload = None
    res_fall = TimesheetExcelExporter._build_timesheet_row(
        email, date_str, ts_fallback, False, False
    )
    assert res_fall == [email, date_str, "Unknown", "10:00", "12:00", "", ""]


def test_group_unavailabilities_by_date():
    u1 = UnavailabilitySlot(
        label="Formation",
        start_time=datetime(2023, 1, 1, 9, 0),
        end_time=datetime(2023, 1, 1, 12, 0),
    )
    u2 = UnavailabilitySlot(
        label="Admin", start_time=datetime(2023, 1, 1, 14, 0), end_time=datetime(2023, 1, 1, 17, 0)
    )
    u3 = UnavailabilitySlot(
        label="Idle", start_time=datetime(2023, 1, 2, 9, 0), end_time=datetime(2023, 1, 2, 17, 0)
    )

    grouped = TimesheetExcelExporter._group_unavailabilities_by_date([u1, u2, u3])
    assert len(grouped) == 2
    assert len(grouped[date(2023, 1, 1)]) == 2
    assert len(grouped[date(2023, 1, 2)]) == 1


def test_build_pme_unavailability_row():
    u = UnavailabilitySlot(
        label="formation / training",
        start_time=datetime(2023, 1, 1, 9, 0),
        end_time=datetime(2023, 1, 1, 12, 0),
        payload={"remark": "Internal training"},
    )
    row = TimesheetExcelExporter._build_pme_unavailability_row("t@t.com", "2023-01-01", u)
    assert row == [
        "t@t.com",
        "2023-01-01",
        "formation / training",
        "09:00",
        "12:00",
        "Internal training",
        "",
    ]

    u_no_payload = UnavailabilitySlot(
        label="admin",
        start_time=datetime(2023, 1, 2, 10, 0),
        end_time=datetime(2023, 1, 2, 11, 0),
        payload=None,
    )
    row2 = TimesheetExcelExporter._build_pme_unavailability_row(
        "t@t.com", "2023-01-02", u_no_payload
    )
    assert row2 == ["t@t.com", "2023-01-02", "admin", "10:00", "11:00", "", ""]


def test_extract_valid_timesheet_rows():
    email = "t@t.com"
    date_str = "2023-01-01"

    ts_am_conflict = MagicMock()
    ts_am_conflict.start_time = datetime(2023, 1, 1, 10, 0)

    ts_pm_valid = MagicMock()
    ts_pm_valid.start_time = datetime(2023, 1, 1, 14, 0)
    ts_pm_valid.end_time = datetime(2023, 1, 1, 16, 0)
    ts_pm_valid.action_type = "INTERVENTION"
    ts_pm_valid.payload = {}

    # 1. Mixed list: One valid, one filtered out (None)
    # AM is blocked (True), PM is free (False)
    rows = TimesheetExcelExporter._extract_valid_timesheet_rows(
        email, date_str, [ts_am_conflict, ts_pm_valid], True, False
    )
    assert len(rows) == 1
    assert rows[0][3] == "14:00"

    # 2. Empty list
    assert (
        TimesheetExcelExporter._extract_valid_timesheet_rows(email, date_str, [], False, False)
        == []
    )


def test_apply_pme_overrides():
    date_str = "2023-01-01"
    registry = {
        (date_str, "AM"): PlanningSlot(date=date_str, period="AM", type="Formation"),
        (date_str, "PM"): PlanningSlot(date=date_str, period="PM", type="Congé"),
    }

    u_am = UnavailabilitySlot(
        label="formation / training",
        start_time=datetime(2023, 1, 1, 9, 0),
        end_time=datetime(2023, 1, 1, 12, 0),
    )
    u_pm = UnavailabilitySlot(
        label="formation / training",
        start_time=datetime(2023, 1, 1, 14, 0),
        end_time=datetime(2023, 1, 1, 17, 0),
    )

    # Overlaps AM (semantic match with 'Formation'), Overlaps PM (no semantic match with 'Congé')
    filtered, pme_am, pme_pm = TimesheetExcelExporter._apply_pme_overrides(
        date_str, registry, [u_am, u_pm]
    )

    assert pme_am is True
    assert pme_pm is True
    assert (date_str, "AM") not in filtered  # Removed due to semantic overlap
    assert (date_str, "PM") in filtered  # Kept due to mismatch


def test_is_semantic_overlap_edge_cases():
    # Covers the generator exit path (no match found)
    assert TimesheetExcelExporter._is_semantic_overlap("", "") is False
    assert TimesheetExcelExporter._is_semantic_overlap("Projet", "Client") is False

    # Covers match on the very first keyword ("formation")
    assert TimesheetExcelExporter._is_semantic_overlap("Formation", "Formation") is True

    # Covers match on the very last keyword in the list ("training") to ensure full iteration coverage
    assert TimesheetExcelExporter._is_semantic_overlap("Training Day", "training") is True


def test_generate():
    lucca_data = {
        "data": {
            "items": [
                {
                    "leaves": [
                        {
                            "isActive": True,
                            "date": "2023-01-01T00:00:00",
                            "isAm": True,
                            "leaveAccount": {"name": "Congé"},
                        },
                        {
                            "isActive": True,
                            "date": "2023-01-01T00:00:00",
                            "isAm": False,
                            "leaveAccount": {"name": "Congé"},
                        },
                        {
                            # Conflict data setup for Jan 2nd
                            "isActive": True,
                            "date": "2023-01-02T00:00:00",
                            "isAm": True,
                            "leaveAccount": {"name": "Formation"},
                        },
                        {
                            "isActive": True,
                            "date": "2023-01-02T00:00:00",
                            "isAm": False,
                            "leaveAccount": {"name": "Formation"},
                        },
                    ]
                }
            ]
        }
    }

    pme_data = {
        "items": [
            {
                "label": "formation / training",
                "status": "validé",
                "start": "2023-01-02T09:00:00Z",
                "end": "2023-01-02T15:00:00Z",
                "remark": "DDD Basics",
            }
        ]
    }

    ts_valid = MagicMock()
    ts_valid.status = TimesheetStatus.VALIDATED
    ts_valid.start_time = datetime(2023, 1, 3, 10, 0)
    ts_valid.action_type = TimesheetActionType.INTERVENTION
    ts_valid.payload = {"project_id": "euNetworks - BT - P13608\nJohn Doe"}
    ts_valid.end_time = datetime(2023, 1, 3, 12, 0)

    ts_invalid = MagicMock()
    ts_invalid.status = TimesheetStatus.PENDING

    ts_conflict = MagicMock()
    ts_conflict.status = TimesheetStatus.VALIDATED
    ts_conflict.start_time = datetime(2023, 1, 1, 10, 0)
    ts_conflict.action_type = TimesheetActionType.TRAJET_ALLER
    ts_conflict.payload = None
    ts_conflict.end_time = datetime(2023, 1, 1, 12, 0)

    result_bytes = TimesheetExcelExporter.generate(
        "tech@test.com",
        date(2023, 1, 1),
        date(2023, 1, 3),
        lucca_data,
        pme_data,
        [ts_valid, ts_invalid, ts_conflict],
    )

    wb = openpyxl.load_workbook(io.BytesIO(result_bytes))
    ws = wb.active
    rows = list(ws.rows)

    assert len(rows) == 4

    # Row 0: Headers
    assert [c.value for c in rows[0]] == ["Tech", "Day", "Event", "Start", "End", "Project", "PM"]

    # Row 1: 2023-01-01 Lucca Leave Account
    assert [c.value if c.value is not None else "" for c in rows[1]] == [
        "tech@test.com",
        "2023-01-01",
        "Congé",
        "09:00",
        "17:30",
        "",
        "",
    ]

    # Row 2: 2023-01-02 PME Formation (Lucca 'Formation' successfully filtered out)
    assert [c.value if c.value is not None else "" for c in rows[2]] == [
        "tech@test.com",
        "2023-01-02",
        "formation / training",
        "09:00",
        "15:00",
        "DDD Basics",
        "",
    ]

    # Row 3: 2023-01-03 Timesheet Data
    assert [c.value if c.value is not None else "" for c in rows[3]] == [
        "tech@test.com",
        "2023-01-03",
        TimesheetActionType.INTERVENTION.value,
        "10:00",
        "12:00",
        "P13608",
        "John Doe",
    ]

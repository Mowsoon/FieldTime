import pytest
from datetime import date, datetime, timezone
from uuid import uuid4
from src.domain.models import (
    PlanningSlot,
    Technician,
    TimesheetEntry,
    TimesheetActionType,
    TimesheetStatus,
)
from src.domain.services.planning_aggregator import PlanningAggregator
from src.domain.parsers.lucca_parser import LuccaScheduleParser
from src.domain.parsers.pme_parser import PmeScheduleParser


def test_merge_schedules_empty():
    res = PlanningAggregator.merge_schedules({}, {})
    assert len(res) == 0


def test_process_lucca_list_vs_dict():
    registry = {}
    valid_leave = {"isActive": True, "date": "2023-01-01T00:00:00", "isAm": True}
    valid_item = {"leaves": [valid_leave]}

    LuccaScheduleParser.parse({"data": {"items": [valid_item]}}, registry)
    assert ("2023-01-01", "AM") in registry


def test_process_lucca_filters():
    registry = {}
    items = [
        "not-a-dict",
        {"leaves": ["not-a-dict"]},
        {"leaves": [{"isActive": False}]},
        {"leaves": [{"isActive": True, "leaveAccount": {"name": "Télétravail"}}]},
        {
            "leaves": [
                {
                    "isActive": True,
                    "date": "2023-01-02T00:00:00",
                    "isAm": False,
                    "leaveAccount": {"name": "Maladie"},
                }
            ]
        },
        {"leaves": [{"isActive": True, "date": "2023-01-03T00:00:00", "isAm": True}]},
        {
            "leaves": [
                {
                    "isActive": True,
                    "date": "2023-01-04T00:00:00",
                    "isAM": False,
                    "leaveAccount": None,
                }
            ]
        },
        {"leaves": [{"isActive": True, "date": ""}]},
    ]

    LuccaScheduleParser.parse(items, registry)

    assert len(registry) == 3
    assert registry[("2023-01-02", "PM")].type == "Maladie"
    assert registry[("2023-01-03", "AM")].type == "Congé"
    assert registry[("2023-01-04", "PM")].type == "Congé"


def test_process_pme_list_vs_dict():
    registry = {}
    item = {"status": "validé", "start": "2023-01-04T09:00:00", "label": "note", "remark": "Test"}
    PmeScheduleParser.parse({"items": [item]}, registry)
    assert ("2023-01-04", "AM") in registry


def test_process_pme_filters():
    registry = {}
    items = [
        "not-a-dict",
        {"status": "brouillon"},
        {"status": {"label": "validé"}, "start": "invalid-no-t"},
        {"status": {"label": "validated"}, "start": "2023-01-02Tbad:00"},
        {"status": "confirmed", "start": "2023-01-03T23:00:00", "label": "admin"},
    ]
    PmeScheduleParser.parse(items, registry)
    assert len(registry) == 1
    assert registry[("2023-01-03", "HNO")].type == "admin"


def test_is_pme_event_valid_fallback():
    assert PmeScheduleParser._is_valid(None) is False
    assert PmeScheduleParser._is_valid(123) is False


def test_resolve_pme_label_projects():
    appt1 = {
        "label": "HO/Daytime",
        "project": {"label": "P1", "fields": {"PROJET": "C1"}},
        "fields": {"RESPDEPL": "Bob"},
    }
    assert PmeScheduleParser._resolve_label(appt1) == "P1 - C1\nBob"

    appt2 = {"label": "Weekend HNO/OOH", "project": {"label": "P2"}}
    assert PmeScheduleParser._resolve_label(appt2) == "P2"

    appt3 = {"label": "Weekend HO/Daytime"}
    assert PmeScheduleParser._resolve_label(appt3) == "Projet Spécifique"

    appt4 = {"label": "unknown format"}
    assert PmeScheduleParser._resolve_label(appt4) is None


def test_resolve_pme_label_unavailabilities_and_notes():
    appt_unavail = {"label": "Admin"}
    assert PmeScheduleParser._resolve_label(appt_unavail) == "Admin"

    appt_note = {"label": "note", "remark": "Test Remark"}
    assert PmeScheduleParser._resolve_label(appt_note) == "Test Remark"

    appt_note_no_remark = {"label": "note"}
    assert PmeScheduleParser._resolve_label(appt_note_no_remark) == "Note"


def test_determine_pme_period():
    assert (
        PmeScheduleParser._determine_period({"label": "Weekday HNO/OOH", "allDay": True}) == "HNO"
    )

    assert PmeScheduleParser._determine_period({"allDay": True}) == "DAY"
    assert PmeScheduleParser._determine_period({"duration": {"time": {"hour": 7}}}) == "DAY"
    assert PmeScheduleParser._determine_period({"duration": {"unit": "Day", "day": 1}}) == "DAY"
    assert PmeScheduleParser._determine_period({"duration": {"unit": "Day", "day": 0}}) == "AM"

    assert PmeScheduleParser._determine_period({"start": "2026-06-15T23:00:00"}) == "HNO"
    assert PmeScheduleParser._determine_period({"start": "2026-06-15T10:00:00"}) == "AM"
    assert PmeScheduleParser._determine_period({"start": "2026-06-15T15:00:00"}) == "PM"

    assert PmeScheduleParser._determine_period({"start": "invalid-no-t"}) == "AM"


def test_has_conflict():
    registry = {("2023-01-01", "AM"): None}
    assert PmeScheduleParser._has_conflict("2023-01-01", "AM", registry) is True
    assert PmeScheduleParser._has_conflict("2023-01-01", "PM", registry) is False
    assert PmeScheduleParser._has_conflict("2023-01-01", "DAY", registry) is True

    registry2 = {("2023-01-02", "DAY"): None}
    assert PmeScheduleParser._has_conflict("2023-01-02", "AM", registry2) is True


def test_resolve_pme_label_branches():
    appt1 = {"label": "Récupération HNO / Night recovery"}
    assert PmeScheduleParser._resolve_label(appt1) == "Récupération HNO / Night recovery"

    appt2 = {"label": "Note", "remark": "Intervention reportée"}
    assert PmeScheduleParser._resolve_label(appt2) == "Intervention reportée"

    appt3 = {"label": "Label Unknown"}
    assert PmeScheduleParser._resolve_label(appt3) is None


def test_aggregate_for_technician_default_work_slots() -> None:
    technician = Technician(
        id=uuid4(),
        name="Jane Doe",
        email="jane.doe@example.com",
        base_latitude=48.8566,
        base_longitude=2.3522,
    )
    timesheets: list[TimesheetEntry] = []
    start = date(2026, 6, 15)
    end = date(2026, 6, 16)

    result = PlanningAggregator.aggregate_for_technician(technician, timesheets, start, end)

    assert result["technician"]["name"] == "Jane Doe"
    assert len(result["slots"]) == 0


def test_aggregate_for_technician_planning_slot_overrides_work() -> None:
    technician = Technician(
        id=uuid4(),
        name="Jane Doe",
        email="jane.doe@example.com",
        base_latitude=48.8566,
        base_longitude=2.3522,
    )
    planning = [
        PlanningSlot(date=date(2026, 6, 15), period="AM", type="Maladie"),
        PlanningSlot(date=date(2026, 6, 15), period="PM", type="Congé"),
    ]

    result = PlanningAggregator.aggregate_for_technician(
        technician, [], date(2026, 6, 15), date(2026, 6, 15), planning
    )

    assert result["slots"][0] == {"date": "2026-06-15", "period": "AM", "type": "Maladie"}
    assert result["slots"][1] == {"date": "2026-06-15", "period": "PM", "type": "Congé"}


def test_aggregate_for_technician_day_slot_covers_am_and_pm() -> None:
    technician = Technician(
        id=uuid4(),
        name="Jane Doe",
        email="jane.doe@example.com",
        base_latitude=48.8566,
        base_longitude=2.3522,
    )
    planning = [PlanningSlot(date=date(2026, 6, 15), period="DAY", type="Formation / Training")]

    result = PlanningAggregator.aggregate_for_technician(
        technician, [], date(2026, 6, 15), date(2026, 6, 15), planning
    )

    assert result["slots"][0] == {
        "date": "2026-06-15",
        "period": "AM",
        "type": "Formation / Training",
    }
    assert result["slots"][1] == {
        "date": "2026-06-15",
        "period": "PM",
        "type": "Formation / Training",
    }


def test_aggregate_for_technician_planning_slot_overrides_locked() -> None:
    tech_id = uuid4()
    technician = Technician(
        id=tech_id,
        name="Jane Doe",
        email="jane.doe@example.com",
        base_latitude=48.8566,
        base_longitude=2.3522,
    )
    locked_entry = TimesheetEntry(
        id=uuid4(),
        tech_id=tech_id,
        action_type=TimesheetActionType.TRAJET_ALLER,
        start_time=datetime(2026, 6, 15, 8, 0, 0, tzinfo=timezone.utc),
        status=TimesheetStatus.VALIDATED,
    )
    planning = [PlanningSlot(date=date(2026, 6, 15), period="AM", type="Récupération/Recovery")]

    result = PlanningAggregator.aggregate_for_technician(
        technician, [locked_entry], date(2026, 6, 15), date(2026, 6, 15), planning
    )

    assert len(result["slots"]) == 1
    assert result["slots"][0] == {
        "date": "2026-06-15",
        "period": "AM",
        "type": "Récupération/Recovery",
    }


def test_extract_waiting_dates_with_matching_labels():
    slots = [
        PlanningSlot(
            date=date(2023, 1, 4), period="DAY", type="Attente_mission / Awaiting assignment"
        ),
        PlanningSlot(date=date(2023, 1, 5), period="AM", type="Intervention"),
        PlanningSlot(date=date(2023, 1, 6), period="PM", type="AWAITING ASSIGNMENT"),
        PlanningSlot(date=date(2023, 1, 7), period="DAY", type="Some other label"),
    ]

    waiting_dates = PlanningAggregator.extract_waiting_dates(slots)

    assert len(waiting_dates) == 2
    assert date(2023, 1, 4) in waiting_dates
    assert date(2023, 1, 6) in waiting_dates


def test_extract_waiting_dates_empty():
    assert PlanningAggregator.extract_waiting_dates([]) == set()

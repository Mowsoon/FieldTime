import pytest
import uuid
from datetime import datetime, date
from unittest.mock import MagicMock
from src.domain.services.timesheet_generator import TimesheetGenerator
from src.domain.models import TimesheetActionType, RawEventType


def create_mock_event(event_type, timestamp_str, tech_id=None, event_id=None, proj_id=None):
    event = MagicMock()
    event.event_type = event_type
    event.timestamp = datetime.fromisoformat(timestamp_str)
    event.tech_id = tech_id or str(uuid.uuid4())
    event.id = event_id or str(uuid.uuid4())
    event.project_id = proj_id
    return event


def test_generate_empty():
    assert TimesheetGenerator.generate([]) == []


def test_generate_standard_flow():
    e1 = create_mock_event(RawEventType.DEPART_MAISON, "2023-01-04T08:00:00")
    e2 = create_mock_event(RawEventType.ARRIVEE_SITE, "2023-01-04T09:00:00", proj_id="P1")
    e3 = create_mock_event(RawEventType.DEPART_SITE, "2023-01-04T12:00:00")
    e4 = create_mock_event(RawEventType.ARRIVEE_SITE, "2023-01-04T13:00:00", proj_id="P2")
    e5 = create_mock_event(RawEventType.DEPART_SITE, "2023-01-04T17:00:00")
    e6 = create_mock_event(RawEventType.ARRIVEE_MAISON, "2023-01-04T18:00:00")

    events = [e6, e4, e2, e1, e5, e3]
    timesheets = TimesheetGenerator.generate(events)

    assert len(timesheets) == 5
    assert timesheets[0].action_type == TimesheetActionType.TRAJET_ALLER

    assert timesheets[1].action_type == TimesheetActionType.INTERVENTION
    assert timesheets[1].payload["project_id"] == "P1"
    assert timesheets[1].payload["is_hno"] is False

    assert timesheets[2].action_type == TimesheetActionType.TRAJET_INTER

    assert timesheets[3].action_type == TimesheetActionType.INTERVENTION
    assert timesheets[3].payload["project_id"] == "P2"

    assert timesheets[4].action_type == TimesheetActionType.TRAJET_RETOUR


def test_generate_invalid_transition():
    e1 = create_mock_event(RawEventType.DEPART_MAISON, "2023-01-04T08:00:00")
    e2 = create_mock_event(RawEventType.DEPART_SITE, "2023-01-04T09:00:00")

    timesheets = TimesheetGenerator.generate([e1, e2])
    assert len(timesheets) == 0


def test_generate_with_base_waiting_dates_override():
    e1 = create_mock_event(RawEventType.DEPART_SITE, "2023-01-04T10:00:00")
    e2 = create_mock_event(RawEventType.ARRIVEE_SITE, "2023-01-04T14:00:00")

    waiting_dates = {date(2023, 1, 4)}

    timesheets = TimesheetGenerator.generate([e1, e2], base_waiting_dates=waiting_dates)

    assert len(timesheets) == 3

    # ARRIVEE_BASE
    assert timesheets[0].action_type == TimesheetActionType.ARRIVEE_BASE
    assert timesheets[0].start_time == datetime.fromisoformat("2023-01-04T10:00:00")
    assert timesheets[0].end_time == datetime.fromisoformat("2023-01-04T10:30:00")

    # ATTENTE_BASE
    assert timesheets[1].action_type == TimesheetActionType.ATTENTE_BASE
    assert timesheets[1].start_time == datetime.fromisoformat("2023-01-04T10:30:00")
    assert timesheets[1].end_time == datetime.fromisoformat("2023-01-04T13:30:00")

    # DEPART_BASE
    assert timesheets[2].action_type == TimesheetActionType.DEPART_BASE
    assert timesheets[2].start_time == datetime.fromisoformat("2023-01-04T13:30:00")
    assert timesheets[2].end_time == datetime.fromisoformat("2023-01-04T14:00:00")


def test_generate_standard_trajet_inter_without_waiting_dates():
    e1 = create_mock_event(RawEventType.DEPART_SITE, "2023-01-04T10:00:00")
    e2 = create_mock_event(RawEventType.ARRIVEE_SITE, "2023-01-04T14:00:00")

    timesheets = TimesheetGenerator.generate([e1, e2], base_waiting_dates=set())

    assert len(timesheets) == 1
    assert timesheets[0].action_type == TimesheetActionType.TRAJET_INTER
    assert timesheets[0].start_time == datetime.fromisoformat("2023-01-04T10:00:00")
    assert timesheets[0].end_time == datetime.fromisoformat("2023-01-04T14:00:00")

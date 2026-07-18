import pytest
from datetime import datetime, date
from unittest.mock import MagicMock
from src.domain.services.timesheet_aggregator import TimesheetAggregator
from src.domain.models import TimesheetActionType


def create_mock_entry(action_type, dt_str):
    entry = MagicMock()
    entry.action_type = action_type
    entry.start_time = datetime.fromisoformat(dt_str)
    return entry


def test_extract_daily_event_success():
    e1 = create_mock_entry(TimesheetActionType.TRAJET_ALLER, "2023-01-01T08:00:00")
    e2 = create_mock_entry(TimesheetActionType.INTERVENTION, "2023-01-01T09:00:00")
    e3 = create_mock_entry(TimesheetActionType.TRAJET_RETOUR, "2023-01-01T18:00:00")
    e4 = create_mock_entry(TimesheetActionType.INTERVENTION, "2023-01-02T09:00:00")

    # Unordered input
    entries = [e4, e3, e1, e2]

    target = date(2023, 1, 1)
    result = TimesheetAggregator.extract_daily_event(entries, target)

    assert len(result) == 3
    assert result[0] == e1
    assert result[1] == e2
    assert result[2] == e3


def test_extract_daily_event_no_match():
    e1 = create_mock_entry(TimesheetActionType.INTERVENTION, "2023-01-01T09:00:00")
    result = TimesheetAggregator.extract_daily_event([e1], date(2023, 1, 1))
    assert len(result) == 0


def test_extract_daily_event_cross_day():
    e1 = create_mock_entry(TimesheetActionType.TRAJET_ALLER, "2023-01-01T23:00:00")
    e2 = create_mock_entry(TimesheetActionType.TRAJET_RETOUR, "2023-01-02T02:00:00")

    result = TimesheetAggregator.extract_daily_event([e1, e2], date(2023, 1, 1))
    assert len(result) == 2

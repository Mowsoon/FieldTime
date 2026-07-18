import pytest
from datetime import datetime, timezone
from src.domain.parsers.pme_parser import PmeScheduleParser


def test_extract_unavailabilities_scenarios():
    data = {
        "items": [
            {
                # 1. Valid: Correct category and validated status
                "label": "formation / training",
                "status": "validé",
                "start": "2023-01-01T09:00:00Z",
                "end": "2023-01-01T12:00:00Z",
                "remark": "Notes",
            },
            {
                # 2. Invalid: Non-validated status
                "label": "admin",
                "status": "pending",
                "start": "2023-01-01T14:00:00Z",
                "end": "2023-01-01T17:00:00Z",
            },
            {
                # 3. Invalid: Standard project, not an unavailability
                "label": "ho/daytime",
                "status": "validé",
                "start": "2023-01-01T09:00:00Z",
                "end": "2023-01-01T17:00:00Z",
            },
            {
                # 4. Invalid: Malformed payload with empty strings for timestamps
                "label": "récupération/recovery",
                "status": {"label": "validé"},
                "start": "",
                "end": "",
            },
            {
                # 5. Invalid: Timestamps that crash isoformat parser
                "label": "admin",
                "status": "validé",
                "start": "invalid-date",
                "end": "invalid-date",
            },
        ]
    }

    slots = PmeScheduleParser.extract_unavailabilities(data)

    assert len(slots) == 1
    assert slots[0].label == "formation / training"
    assert slots[0].start_time == datetime(2023, 1, 1, 9, 0, tzinfo=timezone.utc)
    assert slots[0].payload == {"remark": "Notes"}


def test_is_full_day_scenarios():
    assert PmeScheduleParser._is_full_day({"allDay": True}) is True
    assert PmeScheduleParser._is_full_day({"duration": {"unit": "Day", "day": 1}}) is True
    assert PmeScheduleParser._is_full_day({"duration": {"time": {"hour": 8}}}) is True
    assert PmeScheduleParser._is_full_day({"duration": {"time": {"hour": 2}}}) is False


def test_has_conflict_scenarios():
    registry = {("2023-01-01", "AM"): "Leave"}

    assert PmeScheduleParser._has_conflict("2023-01-01", "DAY", registry) is True
    assert PmeScheduleParser._has_conflict("2023-01-02", "DAY", registry) is False
    assert PmeScheduleParser._has_conflict("2023-01-01", "AM", registry) is True
    assert PmeScheduleParser._has_conflict("2023-01-01", "PM", registry) is False

    day_registry = {("2023-01-03", "DAY"): "Full Day Block"}
    assert PmeScheduleParser._has_conflict("2023-01-03", "PM", day_registry) is True
    assert PmeScheduleParser._has_conflict("2023-01-03", "DAY", day_registry) is True

    pm_registry = {("2023-01-04", "PM"): "Afternoon Block"}
    assert PmeScheduleParser._has_conflict("2023-01-04", "DAY", pm_registry) is True


def test_extract_unavailabilities_no_remark():
    data = {
        "items": [
            {
                "label": "admin",
                "status": "validé",
                "start": "2023-01-01T09:00:00Z",
                "end": "2023-01-01T12:00:00Z",
            }
        ]
    }

    slots = PmeScheduleParser.extract_unavailabilities(data)

    assert len(slots) == 1
    assert slots[0].label == "admin"
    assert slots[0].payload is None

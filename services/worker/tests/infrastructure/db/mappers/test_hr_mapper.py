import json
from uuid import uuid4
from datetime import datetime, timezone

from src.infrastructure.db.mappers.hr_mapper import HRMapper


def test_to_technician():
    record = {
        "id": uuid4(),
        "name": "Tech A",
        "email": "a@example.com",
        "base_latitude": 48.1,
        "base_longitude": 2.3,
    }
    tech = HRMapper.to_technician(record)
    assert tech.name == "Tech A"
    assert tech.email == "a@example.com"


def test_to_timesheet_entry_with_string_payload():
    now = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)
    record = {
        "id": uuid4(),
        "tech_id": uuid4(),
        "raw_event_id": uuid4(),
        "action_type": "INTERVENTION",
        "start_time": now,
        "end_time": now,
        "status": "PENDING",
        "payload": json.dumps({"project_id": "P123"}),
    }
    entry = HRMapper.to_timesheet_entry(record)
    assert entry.payload == {"project_id": "P123"}


def test_to_timesheet_entry_with_dict_payload():
    now = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)
    record = {
        "id": uuid4(),
        "tech_id": uuid4(),
        "raw_event_id": uuid4(),
        "action_type": "INTERVENTION",
        "start_time": now,
        "end_time": now,
        "status": "PENDING",
        "payload": {"project_id": "P456"},
    }
    entry = HRMapper.to_timesheet_entry(record)
    assert entry.payload == {"project_id": "P456"}

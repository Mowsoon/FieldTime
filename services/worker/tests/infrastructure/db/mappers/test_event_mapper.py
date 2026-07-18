import datetime
import json
from uuid import uuid4

from src.domain.models import (
    ManualInterventionItem,
    ManualTimeAdjustmentMessage,
    RawEventType,
    TimeEntryCreate,
)
from src.infrastructure.db.mappers.event_mapper import EventMapper


def test_from_adjustment_full_day_produces_parseable_timestamps():
    tech_id = uuid4()
    form = ManualTimeAdjustmentMessage(
        email="tech@example.com",
        is_incremental=False,
        date=datetime.date(2026, 6, 16),
        home_departure_hour=datetime.datetime(2026, 6, 16, 6, 30, tzinfo=datetime.timezone.utc),
        home_arrival_hour=datetime.datetime(2026, 6, 16, 18, 0, tzinfo=datetime.timezone.utc),
        interventions=[
            ManualInterventionItem(
                project_id="P1",
                arrival_hour=datetime.datetime(2026, 6, 16, 8, 0, tzinfo=datetime.timezone.utc),
                departure_hour=datetime.datetime(2026, 6, 16, 12, 0, tzinfo=datetime.timezone.utc),
            )
        ],
    )

    events = EventMapper.from_adjustment(tech_id, form)

    assert [e.event_type for e in events] == [
        RawEventType.DEPART_MAISON.value,
        RawEventType.ARRIVEE_SITE.value,
        RawEventType.DEPART_SITE.value,
        RawEventType.ARRIVEE_MAISON.value,
    ]

    for event in events:
        timestamp = json.loads(event.payload)["timestamp"]
        # Must round-trip through fromisoformat the same way Postgres parses ::timestamptz
        datetime.datetime.fromisoformat(timestamp)

    depart_ts = json.loads(events[0].payload)["timestamp"]
    assert depart_ts == "2026-06-16T06:30:00+00:00"


def test_from_adjustment_incremental_only_builds_interventions():
    tech_id = uuid4()
    form = ManualTimeAdjustmentMessage(
        email="tech@example.com",
        is_incremental=True,
        date=datetime.date(2026, 6, 1),
        interventions=[
            ManualInterventionItem(
                project_id="P2",
                arrival_hour=datetime.datetime(2026, 6, 1, 9, 0, tzinfo=datetime.timezone.utc),
                departure_hour=datetime.datetime(2026, 6, 1, 11, 0, tzinfo=datetime.timezone.utc),
            )
        ],
    )
    events = EventMapper.from_adjustment(tech_id, form)
    assert len(events) == 2
    assert events[0].event_type == RawEventType.ARRIVEE_SITE.value
    assert events[1].event_type == RawEventType.DEPART_SITE.value


def test_from_time_entry_without_project_id():
    tech_id = uuid4()
    entry = TimeEntryCreate(
        email="tech@example.com",
        event_type="DEPART_MAISON",
        timestamp=datetime.datetime(2026, 6, 1, 8, 0, 0, tzinfo=datetime.timezone.utc),
        longitude=2.3,
        latitude=48.8,
    )
    result = EventMapper.from_time_entry(tech_id, entry)
    assert result.event_type == "DEPART_MAISON"
    payload = json.loads(result.payload)
    assert "project_id" not in payload
    assert result.longitude == 2.3
    assert result.latitude == 48.8


def test_from_time_entry_with_project_id():
    tech_id = uuid4()
    entry = TimeEntryCreate(
        email="tech@example.com",
        event_type="ARRIVEE_SITE",
        timestamp=datetime.datetime(2026, 6, 1, 10, 0, 0, tzinfo=datetime.timezone.utc),
        longitude=1.1,
        latitude=49.0,
        project_id="P123",
    )
    result = EventMapper.from_time_entry(tech_id, entry)
    payload = json.loads(result.payload)
    assert payload["project_id"] == "P123"

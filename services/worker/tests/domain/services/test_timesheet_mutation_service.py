import pytest
import datetime
import uuid
from src.domain.models import TimesheetEntry, TimesheetActionType, TimesheetStatus
from src.domain.services.timesheet_mutation_service import TimesheetMutationService
from src.domain.exceptions import ValidatedEventMutationError


def create_timesheet_entry(id_str, action, start_str, end_str, status=TimesheetStatus.PENDING):
    return TimesheetEntry(
        id=uuid.UUID(id_str),
        tech_id=uuid.uuid4(),
        action_type=action,
        start_time=datetime.datetime.fromisoformat(start_str),
        end_time=datetime.datetime.fromisoformat(end_str),
        status=status,
    )


def test_inject_intervention_validation_errors():
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.ARRIVEE_BASE,
        "2023-01-04T10:00:00",
        "2023-01-04T10:30:00",
    )

    with pytest.raises(ValueError):
        TimesheetMutationService.inject_intervention(
            [], datetime.datetime.now(), datetime.datetime.now(), "P1"
        )

    with pytest.raises(ValueError):
        TimesheetMutationService.inject_intervention(
            [e1], datetime.datetime(2023, 1, 4, 11, 0), datetime.datetime(2023, 1, 4, 10, 0), "P1"
        )

    with pytest.raises(ValueError):
        TimesheetMutationService.inject_intervention(
            [e1], datetime.datetime(2023, 1, 4, 9, 0), datetime.datetime(2023, 1, 4, 10, 15), "P1"
        )


def test_inject_intervention_invalid_sequence():
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.TRAJET_ALLER,
        "2023-01-04T10:00:00",
        "2023-01-04T10:30:00",
    )

    with pytest.raises(ValueError):
        TimesheetMutationService.inject_intervention(
            [e1], datetime.datetime(2023, 1, 4, 10, 0), datetime.datetime(2023, 1, 4, 10, 30), "P1"
        )


def test_inject_intervention_over_waiting_base_success():
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.ARRIVEE_BASE,
        "2023-01-04T10:00:00",
        "2023-01-04T10:30:00",
    )
    e2 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000002",
        TimesheetActionType.ATTENTE_BASE,
        "2023-01-04T10:30:00",
        "2023-01-04T13:30:00",
    )
    e3 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000003",
        TimesheetActionType.DEPART_BASE,
        "2023-01-04T13:30:00",
        "2023-01-04T14:00:00",
    )

    gap_entries = [e1, e2, e3]

    inter_start = datetime.datetime.fromisoformat("2023-01-04T11:00:00")
    inter_end = datetime.datetime.fromisoformat("2023-01-04T12:00:00")

    updates = TimesheetMutationService.inject_intervention(
        gap_entries=gap_entries, inter_start=inter_start, inter_end=inter_end, project_id="P_URGENT"
    )

    assert len(updates) == 3

    assert updates[0].id == e1.id
    assert updates[0].action_type == TimesheetActionType.TRAJET_INTER
    assert updates[0].start_time == datetime.datetime.fromisoformat("2023-01-04T10:00:00")
    assert updates[0].end_time == datetime.datetime.fromisoformat("2023-01-04T11:00:00")
    assert updates[0].status == TimesheetStatus.MODIFIED

    assert updates[1].id == e2.id
    assert updates[1].action_type == TimesheetActionType.INTERVENTION
    assert updates[1].start_time == datetime.datetime.fromisoformat("2023-01-04T11:00:00")
    assert updates[1].end_time == datetime.datetime.fromisoformat("2023-01-04T12:00:00")
    assert updates[1].payload["project_id"] == "P_URGENT"
    assert updates[1].payload["is_hno"] is False


def test_remove_intervention_not_found():
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.INTERVENTION,
        "2023-01-01T10:00:00",
        "2023-01-01T11:00:00",
    )
    with pytest.raises(ValueError, match="Target intervention not found"):
        TimesheetMutationService.remove_intervention([e1], uuid.uuid4())


def test_remove_intervention_not_intervention():
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.TRAJET_ALLER,
        "2023-01-01T10:00:00",
        "2023-01-01T11:00:00",
    )
    with pytest.raises(ValueError, match="not an intervention"):
        TimesheetMutationService.remove_intervention([e1], e1.id)


def test_remove_intervention_validated():
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.INTERVENTION,
        "2023-01-01T10:00:00",
        "2023-01-01T11:00:00",
        status=TimesheetStatus.VALIDATED,
    )
    with pytest.raises(ValidatedEventMutationError, match="Cannot mutate a validated event"):
        TimesheetMutationService.remove_intervention([e1], e1.id)


def test_remove_intervention_single_intervention():
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.TRAJET_ALLER,
        "2023-01-01T08:00:00",
        "2023-01-01T09:00:00",
    )
    e2 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000002",
        TimesheetActionType.INTERVENTION,
        "2023-01-01T09:00:00",
        "2023-01-01T10:00:00",
    )
    e3 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000003",
        TimesheetActionType.TRAJET_RETOUR,
        "2023-01-01T10:00:00",
        "2023-01-01T11:00:00",
    )

    ids_to_delete, updates = TimesheetMutationService.remove_intervention([e1, e2, e3], e2.id)
    assert ids_to_delete == [e1.id, e2.id, e3.id]
    assert updates == []


def test_remove_intervention_followed_by_retour():
    e0 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000000",
        TimesheetActionType.TRAJET_ALLER,
        "2023-01-01T08:00:00",
        "2023-01-01T09:00:00",
    )
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.INTERVENTION,
        "2023-01-01T09:00:00",
        "2023-01-01T10:00:00",
    )
    e2 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000002",
        TimesheetActionType.TRAJET_INTER,
        "2023-01-01T10:00:00",
        "2023-01-01T11:00:00",
    )
    e3 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000003",
        TimesheetActionType.INTERVENTION,
        "2023-01-01T11:00:00",
        "2023-01-01T12:00:00",
    )
    e4 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000004",
        TimesheetActionType.TRAJET_RETOUR,
        "2023-01-01T12:00:00",
        "2023-01-01T13:00:00",
    )

    ids, updates = TimesheetMutationService.remove_intervention([e0, e1, e2, e3, e4], e3.id)
    assert set(ids) == {e3.id, e2.id}
    assert len(updates) == 1
    assert updates[0].id == e4.id
    assert updates[0].start_time == e1.end_time


def test_remove_intervention_followed_by_inter():
    e0 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000000",
        TimesheetActionType.TRAJET_ALLER,
        "2023-01-01T08:00:00",
        "2023-01-01T09:00:00",
    )
    e1 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000001",
        TimesheetActionType.INTERVENTION,
        "2023-01-01T09:00:00",
        "2023-01-01T10:00:00",
    )
    e2 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000002",
        TimesheetActionType.TRAJET_INTER,
        "2023-01-01T10:00:00",
        "2023-01-01T11:00:00",
    )
    e3 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000003",
        TimesheetActionType.INTERVENTION,
        "2023-01-01T11:00:00",
        "2023-01-01T12:00:00",
    )
    e4 = create_timesheet_entry(
        "00000000-0000-0000-0000-000000000004",
        TimesheetActionType.TRAJET_INTER,
        "2023-01-01T12:00:00",
        "2023-01-01T13:00:00",
    )

    ids, updates = TimesheetMutationService.remove_intervention([e0, e1, e2, e3, e4], e1.id)
    assert set(ids) == {e1.id, e2.id}
    assert len(updates) == 1
    assert updates[0].id == e0.id
    assert updates[0].end_time == e3.start_time

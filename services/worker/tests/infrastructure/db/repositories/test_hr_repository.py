import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime
from src.domain.models import (
    TechnicianCreate,
    TimesheetEntryUpdate,
    TimesheetActionType,
    TimesheetStatus,
)
from src.infrastructure.db.queries.hr_queries import HRQueries
from src.infrastructure.db.repositories.hr_repository import PostgresHRRepository


@pytest.mark.asyncio
async def test_get_all_technicians():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    mock_conn.fetch.return_value = [
        {
            "id": uuid4(),
            "name": "Tech A",
            "email": "a@example.com",
            "base_latitude": 48.1,
            "base_longitude": 2.3,
        }
    ]

    repo = PostgresHRRepository(pool=mock_pool)
    result = await repo.get_all_technicians()
    assert len(result) == 1
    assert result[0].name == "Tech A"


@pytest.mark.asyncio
async def test_create_technician_success():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    tech_id = uuid4()
    mock_conn.fetchrow.return_value = {
        "id": tech_id,
        "name": "Tech B",
        "email": "b@example.com",
        "base_latitude": 48.1,
        "base_longitude": 2.3,
    }

    repo = PostgresHRRepository(pool=mock_pool)
    tech_in = TechnicianCreate(
        name="Tech B", email="b@example.com", base_latitude=48.1, base_longitude=2.3
    )
    result = await repo.create_technician(tech_in)
    assert result.id == tech_id


@pytest.mark.asyncio
async def test_create_technician_failure():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_conn.fetchrow.return_value = None

    repo = PostgresHRRepository(pool=mock_pool)
    tech_in = TechnicianCreate(
        name="Tech B", email="b@example.com", base_latitude=48.1, base_longitude=2.3
    )
    with pytest.raises(RuntimeError):
        await repo.create_technician(tech_in)


@pytest.mark.asyncio
async def test_update_technician_success():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    tech_id = uuid4()
    mock_conn.fetchrow.return_value = {
        "id": tech_id,
        "name": "Updated",
        "email": "b@example.com",
        "base_latitude": 48.1,
        "base_longitude": 2.3,
    }

    repo = PostgresHRRepository(pool=mock_pool)
    tech_in = TechnicianCreate(
        name="Updated", email="b@example.com", base_latitude=48.1, base_longitude=2.3
    )
    result = await repo.update_technician(tech_id, tech_in)
    assert result.name == "Updated"


@pytest.mark.asyncio
async def test_update_technician_missing():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_conn.fetchrow.return_value = None

    repo = PostgresHRRepository(pool=mock_pool)
    tech_in = TechnicianCreate(
        name="Updated", email="b@example.com", base_latitude=48.1, base_longitude=2.3
    )
    with pytest.raises(KeyError):
        await repo.update_technician(uuid4(), tech_in)


@pytest.mark.asyncio
async def test_delete_technician_success():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_conn.execute.return_value = "UPDATE 1"

    repo = PostgresHRRepository(pool=mock_pool)
    await repo.delete_technician(uuid4())


@pytest.mark.asyncio
async def test_delete_technician_missing():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_conn.execute.return_value = "UPDATE 0"

    repo = PostgresHRRepository(pool=mock_pool)
    with pytest.raises(KeyError):
        await repo.delete_technician(uuid4())


@pytest.mark.asyncio
async def test_update_timesheet_entries_upserts_with_payload():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    tech_id = uuid4()
    new_entry = TimesheetEntryUpdate(
        id=uuid4(),
        action_type=TimesheetActionType.INTERVENTION,
        start_time=datetime(2023, 1, 4, 9, 0, 0),
        end_time=datetime(2023, 1, 4, 10, 0, 0),
        status=TimesheetStatus.MODIFIED,
        payload={"project_id": "PO_123"},
    )
    existing_entry = TimesheetEntryUpdate(
        id=uuid4(),
        action_type=TimesheetActionType.TRAJET_ALLER,
        start_time=datetime(2023, 1, 4, 8, 0, 0),
        end_time=datetime(2023, 1, 4, 9, 0, 0),
        status=TimesheetStatus.MODIFIED,
    )

    repo = PostgresHRRepository(pool=mock_pool)
    await repo.update_timesheet_entries(tech_id, [new_entry, existing_entry])

    args, _ = mock_conn.executemany.call_args
    query, data = args
    assert query == HRQueries.UPSERT_TIMESHEETS_BATCH
    assert data[0] == (
        new_entry.id,
        tech_id,
        "INTERVENTION",
        new_entry.start_time,
        new_entry.end_time,
        "MODIFIED",
        '{"project_id": "PO_123"}',
    )
    assert data[1][-1] is None


@pytest.mark.asyncio
async def test_apply_timesheet_mutations():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    mock_tx = MagicMock()
    mock_tx.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_tx.__aexit__ = AsyncMock(return_value=None)
    mock_conn.transaction = MagicMock(return_value=mock_tx)

    tech_id = uuid4()
    ids_to_delete = [uuid4()]
    update_entry = TimesheetEntryUpdate(
        id=uuid4(),
        action_type=TimesheetActionType.INTERVENTION,
        start_time=datetime(2023, 1, 4, 9, 0, 0),
        end_time=datetime(2023, 1, 4, 10, 0, 0),
        status=TimesheetStatus.MODIFIED,
        payload={"project_id": "PO_123"},
    )

    repo = PostgresHRRepository(pool=mock_pool)
    await repo.apply_timesheet_mutations(tech_id, ids_to_delete, [update_entry])

    mock_conn.execute.assert_called_once_with(HRQueries.DELETE_TIMESHEETS, ids_to_delete)
    mock_conn.executemany.assert_called_once()
    args, _ = mock_conn.executemany.call_args
    assert args[0] == HRQueries.UPSERT_TIMESHEETS_BATCH


@pytest.mark.asyncio
async def test_get_timesheets_for_period():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    tech_id = uuid4()
    now = datetime(2023, 1, 4, 9, 0, 0)
    mock_conn.fetch.return_value = [
        {
            "id": uuid4(),
            "tech_id": tech_id,
            "raw_event_id": None,
            "action_type": "INTERVENTION",
            "start_time": now,
            "end_time": now,
            "status": "PENDING",
            "payload": None,
        }
    ]

    repo = PostgresHRRepository(pool=mock_pool)
    result = await repo.get_timesheets_for_period(tech_id, datetime(2023, 1, 4).date())
    assert len(result) == 1
    assert result[0].action_type.value == "INTERVENTION"


@pytest.mark.asyncio
async def test_validate_timesheet_events():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    mock_conn.execute.return_value = "UPDATE 2"

    repo = PostgresHRRepository(pool=mock_pool)
    event_ids = [uuid4(), uuid4()]
    await repo.validate_timesheet_events(uuid4(), event_ids)
    mock_conn.execute.assert_called_once()


@pytest.mark.asyncio
async def test_apply_timesheet_mutations_empty():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    mock_tx = MagicMock()
    mock_tx.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_tx.__aexit__ = AsyncMock(return_value=None)
    mock_conn.transaction = MagicMock(return_value=mock_tx)

    repo = PostgresHRRepository(pool=mock_pool)
    await repo.apply_timesheet_mutations(uuid4(), [], [])

    mock_conn.execute.assert_not_called()
    mock_conn.executemany.assert_not_called()

import json
import pytest
from datetime import datetime, date, timezone
from uuid import uuid4, UUID
from unittest.mock import AsyncMock, MagicMock, patch

from src.domain.models import (
    TimeEntryCreate,
    ManualTimeAdjustmentMessage,
    TimesheetDto,
    TimesheetActionType,
)
from src.domain.exceptions import ValidatedEventMutationError
from src.infrastructure.db.mappers.event_mapper import RawEventInsertArgs
from src.infrastructure.db.repositories.tech_repository import PostgresTechRepository


@pytest.fixture
def pool_and_conn():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    mock_tx = MagicMock()
    mock_tx.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_tx.__aexit__ = AsyncMock(return_value=None)
    mock_conn.transaction = MagicMock(return_value=mock_tx)

    return mock_pool, mock_conn


@pytest.mark.asyncio
async def test_get_tech_id_success(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    mock_conn.fetchval.return_value = tech_id

    repo = PostgresTechRepository(pool=mock_pool)
    result = await repo._get_tech_id("tech@example.com")
    assert result == tech_id


@pytest.mark.asyncio
async def test_get_tech_id_not_found(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    mock_conn.fetchval.return_value = None

    repo = PostgresTechRepository(pool=mock_pool)
    with pytest.raises(KeyError):
        await repo._get_tech_id("unknown@example.com")


@pytest.mark.asyncio
async def test_ensure_unlocked_passes_when_not_locked(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    mock_conn.fetchval.return_value = False

    repo = PostgresTechRepository(pool=mock_pool)
    await repo._ensure_unlocked(uuid4(), "2026-06-01", "tech@example.com")


@pytest.mark.asyncio
async def test_ensure_unlocked_raises_when_locked(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    mock_conn.fetchval.return_value = True

    repo = PostgresTechRepository(pool=mock_pool)
    with pytest.raises(ValidatedEventMutationError):
        await repo._ensure_unlocked(uuid4(), "2026-06-01", "tech@example.com")


@pytest.mark.asyncio
async def test_set_jwt_sets_correct_claim(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()

    repo = PostgresTechRepository(pool=mock_pool)
    await repo._set_jwt(mock_conn, tech_id)

    mock_conn.execute.assert_called_once()
    call_args = mock_conn.execute.call_args[0]
    payload = json.loads(call_args[1])
    assert payload["tech_id"] == str(tech_id)


@pytest.mark.asyncio
async def test_insert_events_calls_executemany(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    events = [
        RawEventInsertArgs(
            id=uuid4(),
            tech_id=tech_id,
            event_type="DEPART_MAISON",
            payload='{"timestamp": "2026-06-01T08:00:00+00:00"}',
            longitude=2.3,
            latitude=48.8,
        )
    ]

    repo = PostgresTechRepository(pool=mock_pool)
    await repo._insert_events(mock_conn, events)
    mock_conn.executemany.assert_called_once()


@pytest.mark.asyncio
async def test_log_time_entry_non_arrivee_maison(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()

    entry = TimeEntryCreate(
        email="tech@example.com",
        event_type="DEPART_MAISON",
        timestamp=datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc),
        longitude=2.3,
        latitude=48.8,
    )

    repo = PostgresTechRepository(pool=mock_pool)
    with patch.object(repo, "_get_tech_id", AsyncMock(return_value=tech_id)):
        result = await repo.log_time_entry(entry)

    assert isinstance(result, UUID)
    mock_conn.executemany.assert_called_once()


@pytest.mark.asyncio
async def test_log_time_entry_arrivee_maison_triggers_window(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()

    entry = TimeEntryCreate(
        email="tech@example.com",
        event_type="ARRIVEE_MAISON",
        timestamp=datetime(2026, 6, 1, 18, 0, 0, tzinfo=timezone.utc),
        longitude=2.3,
        latitude=48.8,
    )

    repo = PostgresTechRepository(pool=mock_pool)
    with patch.object(repo, "_get_tech_id", AsyncMock(return_value=tech_id)):
        with patch.object(repo, "process_timesheets_window", AsyncMock()) as mock_proc:
            await repo.log_time_entry(entry)
            mock_proc.assert_awaited_once_with(tech_id, date(2026, 6, 1))


@pytest.mark.asyncio
async def test_log_time_adjustment(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()

    form = ManualTimeAdjustmentMessage(
        email="tech@example.com",
        is_incremental=True,
        date=date(2026, 6, 1),
        interventions=[],
    )

    repo = PostgresTechRepository(pool=mock_pool)
    with patch.object(repo, "_get_tech_id", AsyncMock(return_value=tech_id)):
        with patch.object(repo, "_ensure_unlocked", AsyncMock()):
            with patch.object(repo, "process_timesheets_window", AsyncMock()) as mock_proc:
                await repo.log_time_adjustment(form)
                mock_proc.assert_awaited_once()


@pytest.mark.asyncio
async def test_process_timesheets_window_empty_events(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    mock_conn.fetch.return_value = []

    repo = PostgresTechRepository(pool=mock_pool)
    await repo.process_timesheets_window(uuid4(), date(2026, 6, 1))
    mock_conn.executemany.assert_not_called()


@pytest.mark.asyncio
async def test_process_timesheets_window_with_timesheets(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    now = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)

    mock_conn.fetch.return_value = [
        {
            "id": uuid4(),
            "tech_id": tech_id,
            "event_type": "DEPART_MAISON",
            "timestamp": now,
            "project_id": None,
        }
    ]

    ts = TimesheetDto(
        tech_id=tech_id,
        raw_event_id=uuid4(),
        action_type=TimesheetActionType.TRAJET_ALLER,
        start_time=now,
        end_time=now,
        payload=None,
    )

    repo = PostgresTechRepository(pool=mock_pool)
    with patch("src.infrastructure.db.repositories.tech_repository.TimesheetGenerator") as mock_gen:
        mock_gen.generate.return_value = [ts]
        await repo.process_timesheets_window(tech_id, date(2026, 6, 1))
        mock_conn.executemany.assert_called_once()


@pytest.mark.asyncio
async def test_process_timesheets_window_no_timesheets_generated(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    now = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)

    mock_conn.fetch.return_value = [
        {
            "id": uuid4(),
            "tech_id": tech_id,
            "event_type": "DEPART_MAISON",
            "timestamp": now,
            "project_id": None,
        }
    ]

    repo = PostgresTechRepository(pool=mock_pool)
    with patch("src.infrastructure.db.repositories.tech_repository.TimesheetGenerator") as mock_gen:
        mock_gen.generate.return_value = []
        await repo.process_timesheets_window(tech_id, date(2026, 6, 1))
        mock_conn.executemany.assert_not_called()


@pytest.mark.asyncio
async def test_check_day_locked_for_tech_true(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    mock_conn.fetchval.return_value = True

    repo = PostgresTechRepository(pool=mock_pool)
    with patch.object(repo, "_get_tech_id", AsyncMock(return_value=tech_id)):
        result = await repo.check_day_locked_for_tech("tech@example.com", "2026-06-01")
    assert result is True


@pytest.mark.asyncio
async def test_check_day_locked_for_tech_false(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    mock_conn.fetchval.return_value = None

    repo = PostgresTechRepository(pool=mock_pool)
    with patch.object(repo, "_get_tech_id", AsyncMock(return_value=tech_id)):
        result = await repo.check_day_locked_for_tech("tech@example.com", "2026-06-01")
    assert result is False


@pytest.mark.asyncio
async def test_get_field_state_events(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    event = {"id": str(uuid4()), "event_type": "DEPART_MAISON"}
    mock_conn.fetch.return_value = [event]

    repo = PostgresTechRepository(pool=mock_pool)
    with patch.object(repo, "_get_tech_id", AsyncMock(return_value=tech_id)):
        result = await repo.get_field_state_events("tech@example.com", "2026-06-01")
    assert result == [event]


@pytest.mark.asyncio
async def test_upsert_timesheets_serialises_payload(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    tech_id = uuid4()
    now = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)

    ts = TimesheetDto(
        tech_id=tech_id,
        raw_event_id=uuid4(),
        action_type=TimesheetActionType.INTERVENTION,
        start_time=now,
        end_time=now,
        payload={"project_id": "P123"},
    )

    repo = PostgresTechRepository(pool=mock_pool)
    await repo._upsert_timesheets(mock_conn, [ts])

    args, _ = mock_conn.executemany.call_args
    _, data = args
    assert data[0][-1] == '{"project_id": "P123"}'


@pytest.mark.asyncio
async def test_check_technician_exists_true(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    mock_conn.fetchval.return_value = True

    repo = PostgresTechRepository(pool=mock_pool)
    assert await repo.check_technician_exists("tech@example.com") is True


@pytest.mark.asyncio
async def test_check_technician_exists_false(pool_and_conn):
    mock_pool, mock_conn = pool_and_conn
    mock_conn.fetchval.return_value = None

    repo = PostgresTechRepository(pool=mock_pool)
    assert await repo.check_technician_exists("unknown@example.com") is False

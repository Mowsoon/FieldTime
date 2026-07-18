from datetime import date
from uuid import uuid4

import pytest
from unittest.mock import MagicMock, AsyncMock

from src.infrastructure.db.repositories.shared_repository import PostgresSharedRepository


@pytest.mark.asyncio
async def test_purge_timesheets_all_techs():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_conn.execute.return_value = "DELETE 5"
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    repo = PostgresSharedRepository(pool=mock_pool)
    deleted = await repo.purge_timesheets(None, date(2026, 7, 1), date(2026, 7, 10))

    assert deleted == 5
    mock_conn.execute.assert_called_once()
    args = mock_conn.execute.call_args.args
    assert args[1:] == (date(2026, 7, 1), date(2026, 7, 10), None)


@pytest.mark.asyncio
async def test_purge_timesheets_specific_techs():
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_conn.execute.return_value = "DELETE 2"
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    tech_ids = [uuid4(), uuid4()]
    repo = PostgresSharedRepository(pool=mock_pool)
    deleted = await repo.purge_timesheets(tech_ids, date(2026, 7, 1), date(2026, 7, 10))

    assert deleted == 2
    args = mock_conn.execute.call_args.args
    assert args[3] == tech_ids

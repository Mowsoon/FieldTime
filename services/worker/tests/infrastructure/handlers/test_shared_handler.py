from uuid import UUID, uuid4
from datetime import date

import pytest
from unittest.mock import AsyncMock, MagicMock
from aiohttp import web
from src.infrastructure.handlers.shared_handler import SharedHandler


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    repo.purge_timesheets.return_value = 3
    return repo


@pytest.fixture
def handler(mock_repo):
    return SharedHandler(repo=mock_repo)


def make_request(payload):
    req = MagicMock(spec=web.Request)
    req.json = AsyncMock(return_value=payload)
    return req


def test_register_routes(handler):
    app = MagicMock()
    app.router = MagicMock()
    handler.register_routes(app)
    assert app.router.add_post.call_count == 1


@pytest.mark.asyncio
async def test_handle_database_purge_all_techs(handler, mock_repo):
    req = make_request({"tech_ids": None, "start_date": "2026-07-01", "end_date": "2026-07-10"})
    res = await handler.handle_database_purge(req)
    assert res.status == 200
    mock_repo.purge_timesheets.assert_called_once_with(None, date(2026, 7, 1), date(2026, 7, 10))


@pytest.mark.asyncio
async def test_handle_database_purge_specific_techs(handler, mock_repo):
    tech_id = uuid4()
    req = make_request(
        {"tech_ids": [str(tech_id)], "start_date": "2026-07-01", "end_date": "2026-07-10"}
    )
    res = await handler.handle_database_purge(req)
    assert res.status == 200
    mock_repo.purge_timesheets.assert_called_once_with(
        [UUID(str(tech_id))], date(2026, 7, 1), date(2026, 7, 10)
    )


@pytest.mark.asyncio
async def test_handle_database_purge_missing_dates(handler, mock_repo):
    req = make_request({"tech_ids": None})
    res = await handler.handle_database_purge(req)
    assert res.status == 400
    mock_repo.purge_timesheets.assert_not_called()


@pytest.mark.asyncio
async def test_handle_database_purge_inverted_dates(handler, mock_repo):
    req = make_request({"start_date": "2026-07-10", "end_date": "2026-07-01"})
    res = await handler.handle_database_purge(req)
    assert res.status == 400
    mock_repo.purge_timesheets.assert_not_called()


@pytest.mark.asyncio
async def test_handle_database_purge_empty_tech_list(handler, mock_repo):
    req = make_request({"tech_ids": [], "start_date": "2026-07-01", "end_date": "2026-07-10"})
    res = await handler.handle_database_purge(req)
    assert res.status == 400
    mock_repo.purge_timesheets.assert_not_called()


@pytest.mark.asyncio
async def test_handle_database_purge_invalid_uuid(handler, mock_repo):
    req = make_request(
        {"tech_ids": ["not-a-uuid"], "start_date": "2026-07-01", "end_date": "2026-07-10"}
    )
    res = await handler.handle_database_purge(req)
    assert res.status == 400
    mock_repo.purge_timesheets.assert_not_called()


@pytest.mark.asyncio
async def test_handle_database_purge_error(handler, mock_repo):
    mock_repo.purge_timesheets.side_effect = Exception("DB error")
    req = make_request({"start_date": "2026-07-01", "end_date": "2026-07-10"})
    res = await handler.handle_database_purge(req)
    assert res.status == 500

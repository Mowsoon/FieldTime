import pytest
from unittest.mock import AsyncMock, MagicMock
from aiohttp import web
from aiohttp.test_utils import make_mocked_request

from src.infrastructure.handlers.tech_handler import TechHandler


@pytest.fixture
def mock_service():
    return AsyncMock()


@pytest.fixture
def handler(mock_service):
    return TechHandler(mock_service)


def test_register_routes(handler):
    app = MagicMock()
    app.router = MagicMock()
    handler.register_routes(app)
    assert app.router.add_get.call_count == 2
    assert app.router.add_post.call_count == 2


@pytest.mark.asyncio
async def test_get_field_state_success(handler, mock_service):
    mock_service.get_field_state.return_value = [{"id": "e1"}]
    request = make_mocked_request(
        "GET", "/api/v1/tech/field/state?email=tech@example.com&date=2026-06-01"
    )
    response = await handler.handle_get_field_state(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_get_field_state_missing_params(handler):
    request = make_mocked_request("GET", "/api/v1/tech/field/state?email=tech@example.com")
    response = await handler.handle_get_field_state(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_get_field_state_invalid_date(handler):
    request = make_mocked_request(
        "GET", "/api/v1/tech/field/state?email=tech@example.com&date=bad-date"
    )
    response = await handler.handle_get_field_state(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_get_field_state_not_found(handler, mock_service):
    mock_service.get_field_state.side_effect = KeyError("not found")
    request = make_mocked_request(
        "GET", "/api/v1/tech/field/state?email=tech@example.com&date=2026-06-01"
    )
    response = await handler.handle_get_field_state(request)
    assert response.status == 404


@pytest.mark.asyncio
async def test_get_field_state_internal_error(handler, mock_service):
    mock_service.get_field_state.side_effect = Exception("db error")
    request = make_mocked_request(
        "GET", "/api/v1/tech/field/state?email=tech@example.com&date=2026-06-01"
    )
    response = await handler.handle_get_field_state(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_post_time_entry_success(handler, mock_service):
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "email": "tech@example.com",
            "event_type": "DEPART_MAISON",
            "date": "2026-06-01",
        }
    )
    response = await handler.handle_post_time_entry(request)
    assert response.status == 202


@pytest.mark.asyncio
async def test_post_time_entry_locked(handler, mock_service):
    mock_service.submit_time_entry.side_effect = PermissionError("locked")
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "email": "tech@example.com",
            "event_type": "DEPART_MAISON",
            "date": "2026-06-01",
        }
    )
    response = await handler.handle_post_time_entry(request)
    assert response.status == 403


@pytest.mark.asyncio
async def test_post_time_entry_validation_error(handler):
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(return_value={})
    response = await handler.handle_post_time_entry(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_post_time_entry_internal_error(handler, mock_service):
    mock_service.submit_time_entry.side_effect = Exception("db error")
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "email": "tech@example.com",
            "event_type": "DEPART_MAISON",
            "date": "2026-06-01",
        }
    )
    response = await handler.handle_post_time_entry(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_post_time_adjustment_success(handler, mock_service):
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "email": "tech@example.com",
            "is_incremental": True,
            "date": "2026-06-01",
            "interventions": [],
        }
    )
    response = await handler.handle_post_time_adjustment(request)
    assert response.status == 202


@pytest.mark.asyncio
async def test_post_time_adjustment_locked(handler, mock_service):
    mock_service.submit_time_adjustment.side_effect = PermissionError("locked")
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "email": "tech@example.com",
            "is_incremental": True,
            "date": "2026-06-01",
            "interventions": [],
        }
    )
    response = await handler.handle_post_time_adjustment(request)
    assert response.status == 403


@pytest.mark.asyncio
async def test_post_time_adjustment_validation_error(handler):
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(return_value={})
    response = await handler.handle_post_time_adjustment(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_post_time_adjustment_internal_error(handler, mock_service):
    mock_service.submit_time_adjustment.side_effect = Exception("db error")
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "email": "tech@example.com",
            "is_incremental": True,
            "date": "2026-06-01",
            "interventions": [],
        }
    )
    response = await handler.handle_post_time_adjustment(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_check_auth_status_is_technician(handler, mock_service):
    mock_service.check_auth.return_value = True
    request = make_mocked_request("GET", "/api/v1/tech/auth?email=tech@example.com")
    response = await handler.check_auth_status(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_check_auth_status_not_technician(handler, mock_service):
    mock_service.check_auth.return_value = False
    request = make_mocked_request("GET", "/api/v1/tech/auth?email=other@example.com")
    response = await handler.check_auth_status(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_check_auth_status_no_email_returns_false(handler):
    request = make_mocked_request("GET", "/api/v1/tech/auth")
    response = await handler.check_auth_status(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_check_auth_status_internal_error(handler, mock_service):
    mock_service.check_auth.side_effect = Exception("db error")
    request = make_mocked_request("GET", "/api/v1/tech/auth?email=tech@example.com")
    response = await handler.check_auth_status(request)
    assert response.status == 500

import pytest
from datetime import date
from unittest.mock import AsyncMock, MagicMock
from src.application.services.tech_service import TechService


@pytest.fixture
def mock_repo():
    return AsyncMock()


@pytest.fixture
def mock_sender():
    return AsyncMock()


@pytest.mark.asyncio
async def test_submit_time_entry_success(mock_repo, mock_sender):
    service = TechService(repo=mock_repo, sb_sender=mock_sender)
    req_dto = MagicMock()
    req_dto.email = "test@example.com"
    req_dto.date = "2023-01-01"
    req_dto.event_type = "DEPART_MAISON"
    req_dto.project_id = "PROJ-123"

    mock_repo.check_day_locked_for_tech.return_value = False

    await service.submit_time_entry(req_dto)
    mock_sender.send_messages.assert_called_once()


@pytest.mark.asyncio
async def test_submit_time_entry_locked(mock_repo, mock_sender):
    service = TechService(repo=mock_repo, sb_sender=mock_sender)
    req_dto = MagicMock()
    req_dto.email = "test@example.com"
    req_dto.date = "2023-01-01"

    mock_repo.check_day_locked_for_tech.return_value = True

    with pytest.raises(PermissionError):
        await service.submit_time_entry(req_dto)


@pytest.mark.asyncio
async def test_submit_time_entry_no_sender(mock_repo):
    service = TechService(repo=mock_repo, sb_sender=None)
    req_dto = MagicMock()
    mock_repo.check_day_locked_for_tech.return_value = False

    await service.submit_time_entry(req_dto)
    # Execution completes without error


@pytest.mark.asyncio
async def test_submit_time_adjustment_success(mock_repo, mock_sender):
    service = TechService(repo=mock_repo, sb_sender=mock_sender)
    req_dto = MagicMock()
    req_dto.email = "test@example.com"
    req_dto.date = "2023-01-01"
    req_dto.model_dump_json.return_value = "{}"

    mock_repo.check_day_locked_for_tech.return_value = False

    await service.submit_time_adjustment(req_dto)
    mock_sender.send_messages.assert_called_once()


@pytest.mark.asyncio
async def test_submit_time_adjustment_locked(mock_repo, mock_sender):
    service = TechService(repo=mock_repo, sb_sender=mock_sender)
    req_dto = MagicMock()
    req_dto.email = "test@example.com"
    req_dto.date = "2023-01-01"

    mock_repo.check_day_locked_for_tech.return_value = True

    with pytest.raises(PermissionError):
        await service.submit_time_adjustment(req_dto)


@pytest.mark.asyncio
async def test_submit_time_adjustment_no_sender(mock_repo):
    service = TechService(repo=mock_repo, sb_sender=None)
    req_dto = MagicMock()
    mock_repo.check_day_locked_for_tech.return_value = False

    await service.submit_time_adjustment(req_dto)
    # Execution completes without error


@pytest.mark.asyncio
async def test_check_auth_returns_true(mock_repo):
    mock_repo.check_technician_exists.return_value = True
    service = TechService(repo=mock_repo, sb_sender=None)
    result = await service.check_auth("tech@example.com")
    assert result is True
    mock_repo.check_technician_exists.assert_awaited_once_with("tech@example.com")


@pytest.mark.asyncio
async def test_check_auth_returns_false(mock_repo):
    mock_repo.check_technician_exists.return_value = False
    service = TechService(repo=mock_repo, sb_sender=None)
    result = await service.check_auth("unknown@example.com")
    assert result is False


@pytest.mark.asyncio
async def test_get_field_state_delegates_to_repository() -> None:
    # Arrange
    mock_repo = MagicMock()
    mock_repo.get_field_state_events = AsyncMock(return_value=[{"id": "event-123"}])
    service = TechService(repo=mock_repo, sb_sender=None)

    test_email = "jane.doe@example.com"
    test_date = date(2026, 6, 15)

    # Act
    result = await service.get_field_state(test_email, test_date)

    # Assert
    mock_repo.get_field_state_events.assert_called_once_with(test_email, test_date)
    assert result == [{"id": "event-123"}]

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date
from uuid import uuid4

from src.application.services.hr_service import HRService
from src.domain.models import Technician


@pytest.fixture
def mock_repo():
    return AsyncMock()


@pytest.fixture
def mock_lucca_client():
    return AsyncMock()


@pytest.fixture
def mock_pme_client():
    return AsyncMock()


@pytest.fixture
def service(mock_repo, mock_lucca_client, mock_pme_client):
    return HRService(repo=mock_repo, lucca_client=mock_lucca_client, pme_client=mock_pme_client)


@pytest.mark.asyncio
async def test_list_technicians(service, mock_repo):
    tech_mock = MagicMock()
    tech_mock.model_dump.return_value = {"id": "123"}
    mock_repo.get_all_technicians.return_value = [tech_mock]

    result = await service.list_technicians()
    assert result == [{"id": "123"}]
    mock_repo.get_all_technicians.assert_called_once()


@pytest.mark.asyncio
async def test_add_technician(service, mock_repo):
    dto_mock = MagicMock()
    tech_mock = MagicMock()
    tech_mock.model_dump.return_value = {"name": "Test"}
    mock_repo.create_technician.return_value = tech_mock

    result = await service.add_technician(dto_mock)
    assert result == {"name": "Test"}
    mock_repo.create_technician.assert_called_once_with(dto_mock)


@pytest.mark.asyncio
async def test_edit_technician(service, mock_repo):
    tech_id = uuid4()
    dto_mock = MagicMock()
    tech_mock = MagicMock()
    tech_mock.model_dump.return_value = {"name": "Updated"}
    mock_repo.update_technician.return_value = tech_mock

    result = await service.edit_technician(tech_id, dto_mock)
    assert result == {"name": "Updated"}
    mock_repo.update_technician.assert_called_once_with(tech_id, dto_mock)


@pytest.mark.asyncio
async def test_remove_technician(service, mock_repo):
    tech_id = uuid4()
    await service.remove_technician(tech_id)
    mock_repo.delete_technician.assert_called_once_with(tech_id)


@pytest.mark.asyncio
@patch("src.application.services.hr_service.PlanningAggregator")
async def test_get_planning(mock_aggregator, service, mock_repo):
    tech_mock = MagicMock()
    tech_mock.id = uuid4()
    tech_mock.email = "tech@example.com"
    mock_repo.get_all_technicians.return_value = [tech_mock]
    mock_repo.get_timesheets_for_period.return_value = ["timesheet1"]
    mock_aggregator.aggregate_for_technician.return_value = {"slots": ["slot1"]}
    mock_aggregator.merge_schedules.return_value = ["mock_planning_slot"]

    start = date(2023, 1, 1)
    end = date(2023, 1, 5)

    result = await service.get_planning("tech@example.com", start, end)

    assert result == ["slot1"]
    mock_repo.get_timesheets_for_period.assert_called_once_with(tech_mock.id, start, days=5)

    mock_aggregator.aggregate_for_technician.assert_called_once_with(
        tech_mock, ["timesheet1"], start, end, ["mock_planning_slot"]
    )


@pytest.mark.asyncio
@patch("src.application.services.hr_service.PlanningAggregator")
async def test_get_planning_unknown_email(mock_aggregator, service, mock_repo):
    tech_mock = MagicMock()
    tech_mock.email = "tech@example.com"
    mock_repo.get_all_technicians.return_value = [tech_mock]

    result = await service.get_planning("nobody@example.com", date(2023, 1, 1), date(2023, 1, 5))

    assert result == []
    mock_repo.get_timesheets_for_period.assert_not_called()


@pytest.mark.asyncio
@patch("src.application.services.hr_service.TimesheetAggregator")
async def test_get_daily_timesheet_event(mock_aggregator, service, mock_repo):
    tech_id = uuid4()
    target = date(2023, 1, 1)

    event_mock = MagicMock()
    event_mock.model_dump.return_value = {"event": "1"}
    mock_repo.get_timesheets_for_period.return_value = ["raw1"]
    mock_aggregator.extract_daily_event.return_value = [event_mock]

    result = await service.get_daily_timesheet_event(tech_id, target)

    assert result == [{"event": "1"}]
    mock_repo.get_timesheets_for_period.assert_called_once_with(tech_id, target, days=2)
    mock_aggregator.extract_daily_event.assert_called_once_with(["raw1"], target)


@pytest.mark.asyncio
async def test_update_timesheet_event(service, mock_repo):
    tech_id = uuid4()
    updates = [MagicMock()]
    await service.update_timesheet_event(tech_id, updates)
    mock_repo.update_timesheet_entries.assert_called_once_with(tech_id, updates)


@pytest.mark.asyncio
async def test_validate_events_with_ids(service, mock_repo):
    tech_id = uuid4()
    event_ids = [uuid4(), uuid4()]

    await service.validate_events(tech_id, event_ids)

    mock_repo.validate_timesheet_events.assert_awaited_once_with(tech_id, event_ids)


@pytest.mark.asyncio
async def test_validate_events_empty_list(service, mock_repo):
    tech_id = uuid4()
    await service.validate_events(tech_id, [])
    mock_repo.validate_timesheet_events.assert_not_called()


@pytest.mark.asyncio
async def test_export_excel_timesheet_success():
    repo = AsyncMock()
    lucca = AsyncMock()
    pme = AsyncMock()
    service = HRService(repo, lucca, pme)

    tech = Technician(
        id=uuid4(), name="Test", email="test@test.com", base_latitude=0, base_longitude=0
    )
    repo.get_all_technicians.return_value = [tech]
    lucca.fetch_leaves.return_value = {"lucca": "data"}
    pme.fetch_events.return_value = {"items": []}
    repo.get_timesheets_for_period.return_value = []

    with patch("src.domain.services.excel_exporter.TimesheetExcelExporter.generate") as mock_gen:
        mock_gen.return_value = b"fake_excel_bytes"
        result = await service.export_excel_timesheet(
            "test@test.com", date(2023, 1, 1), date(2023, 1, 31)
        )

        assert result == b"fake_excel_bytes"
        mock_gen.assert_called_once_with(
            "test@test.com",
            date(2023, 1, 1),
            date(2023, 1, 31),
            {"lucca": "data"},
            {"items": []},
            [],
        )


@pytest.mark.asyncio
async def test_export_excel_timesheet_not_found():
    repo = AsyncMock()
    service = HRService(repo, AsyncMock(), AsyncMock())
    repo.get_all_technicians.return_value = []

    with pytest.raises(KeyError, match="not found"):
        await service.export_excel_timesheet(
            "unknown@test.com", date(2023, 1, 1), date(2023, 1, 31)
        )


@pytest.mark.asyncio
@patch("src.application.services.hr_service.TimesheetMutationService")
async def test_delete_intervention_success(mock_mutation, service, mock_repo):
    tech_id = uuid4()
    target_date = date(2023, 1, 1)
    event_id = uuid4()

    mock_repo.get_timesheets_for_period.return_value = ["mock_entry"]
    mock_mutation.remove_intervention.return_value = ([event_id], [])

    await service.delete_intervention(tech_id, target_date, event_id)

    mock_repo.get_timesheets_for_period.assert_called_once_with(tech_id, target_date, days=1)
    mock_mutation.remove_intervention.assert_called_once_with(["mock_entry"], event_id)
    mock_repo.apply_timesheet_mutations.assert_called_once_with(tech_id, [event_id], [])


@pytest.mark.asyncio
async def test_delete_intervention_not_found(service, mock_repo):
    tech_id = uuid4()
    target_date = date(2023, 1, 1)
    event_id = uuid4()

    mock_repo.get_timesheets_for_period.return_value = []

    with pytest.raises(KeyError, match="No timesheet entries found"):
        await service.delete_intervention(tech_id, target_date, event_id)

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import date
from uuid import uuid4
from aiohttp import web
from aiohttp.test_utils import make_mocked_request

from src.domain.exceptions import ValidatedEventMutationError
from src.infrastructure.handlers.hr_handler import HRHandler


@pytest.fixture
def mock_hr_service():
    return AsyncMock()


@pytest.fixture
def hr_handler(mock_hr_service):
    return HRHandler(mock_hr_service)


def test_register_routes(hr_handler):
    app = MagicMock()
    app.router = MagicMock()
    hr_handler.register_routes(app)
    assert app.router.add_get.call_count == 4
    assert app.router.add_post.call_count == 1
    assert app.router.add_put.call_count == 2
    assert app.router.add_delete.call_count == 2
    assert app.router.add_patch.call_count == 1


@pytest.mark.asyncio
async def test_list_technicians_success(hr_handler, mock_hr_service):
    mock_hr_service.list_technicians.return_value = [{"name": "Tech A"}]
    request = make_mocked_request("GET", "/api/v1/hr/technicians")
    response = await hr_handler.list_technicians(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_list_technicians_internal_error(hr_handler, mock_hr_service):
    mock_hr_service.list_technicians.side_effect = Exception("DB error")
    request = make_mocked_request("GET", "/api/v1/hr/technicians")
    response = await hr_handler.list_technicians(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_add_technician_success(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.add_technician.return_value = {"id": str(tech_id), "name": "Tech B"}
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "name": "Tech B",
            "email": "b@example.com",
            "base_latitude": 48.1,
            "base_longitude": 2.3,
        }
    )
    response = await hr_handler.add_technician(request)
    assert response.status == 201


@pytest.mark.asyncio
async def test_add_technician_validation_error(hr_handler):
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(return_value={})
    response = await hr_handler.add_technician(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_add_technician_internal_error(hr_handler, mock_hr_service):
    mock_hr_service.add_technician.side_effect = Exception("DB error")
    request = MagicMock(spec=web.Request)
    request.json = AsyncMock(
        return_value={
            "name": "Tech B",
            "email": "b@example.com",
            "base_latitude": 48.1,
            "base_longitude": 2.3,
        }
    )
    response = await hr_handler.add_technician(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_edit_technician_success(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.edit_technician.return_value = {"id": str(tech_id), "name": "Updated"}
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(
        return_value={
            "name": "Updated",
            "email": "b@example.com",
            "base_latitude": 48.1,
            "base_longitude": 2.3,
        }
    )
    response = await hr_handler.edit_technician(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_edit_technician_invalid_uuid(hr_handler):
    request = MagicMock()
    request.match_info = {"id": "not-a-uuid"}
    request.json = AsyncMock(return_value={})
    response = await hr_handler.edit_technician(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_edit_technician_not_found(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.edit_technician.side_effect = KeyError("not found")
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(
        return_value={
            "name": "Updated",
            "email": "b@example.com",
            "base_latitude": 48.1,
            "base_longitude": 2.3,
        }
    )
    response = await hr_handler.edit_technician(request)
    assert response.status == 404


@pytest.mark.asyncio
async def test_edit_technician_validation_error(hr_handler):
    tech_id = uuid4()
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(return_value={})
    response = await hr_handler.edit_technician(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_edit_technician_internal_error(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.edit_technician.side_effect = Exception("DB error")
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(
        return_value={
            "name": "Updated",
            "email": "b@example.com",
            "base_latitude": 48.1,
            "base_longitude": 2.3,
        }
    )
    response = await hr_handler.edit_technician(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_remove_technician_success(hr_handler, mock_hr_service):
    tech_id = uuid4()
    request = make_mocked_request(
        "DELETE", f"/api/v1/hr/technicians/{tech_id}", match_info={"id": str(tech_id)}
    )
    response = await hr_handler.remove_technician(request)
    assert response.status == 204


@pytest.mark.asyncio
async def test_remove_technician_invalid_uuid(hr_handler):
    request = make_mocked_request("DELETE", "/api/v1/hr/technicians/bad", match_info={"id": "bad"})
    response = await hr_handler.remove_technician(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_remove_technician_not_found(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.remove_technician.side_effect = KeyError("not found")
    request = make_mocked_request(
        "DELETE", f"/api/v1/hr/technicians/{tech_id}", match_info={"id": str(tech_id)}
    )
    response = await hr_handler.remove_technician(request)
    assert response.status == 404


@pytest.mark.asyncio
async def test_remove_technician_internal_error(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.remove_technician.side_effect = Exception("DB error")
    request = make_mocked_request(
        "DELETE", f"/api/v1/hr/technicians/{tech_id}", match_info={"id": str(tech_id)}
    )
    response = await hr_handler.remove_technician(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_get_planning_success(hr_handler, mock_hr_service):
    mock_hr_service.get_planning.return_value = []
    request = make_mocked_request(
        "GET",
        "/api/v1/hr/planning?email=tech@example.com&start_date=2026-06-01&end_date=2026-06-30",
    )
    response = await hr_handler.get_planning(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_get_planning_missing_params(hr_handler):
    request = make_mocked_request("GET", "/api/v1/hr/planning?email=tech@example.com")
    response = await hr_handler.get_planning(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_get_planning_invalid_date(hr_handler):
    request = make_mocked_request(
        "GET", "/api/v1/hr/planning?email=tech@example.com&start_date=bad&end_date=2026-06-30"
    )
    response = await hr_handler.get_planning(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_get_planning_internal_error(hr_handler, mock_hr_service):
    mock_hr_service.get_planning.side_effect = Exception("DB error")
    request = make_mocked_request(
        "GET",
        "/api/v1/hr/planning?email=tech@example.com&start_date=2026-06-01&end_date=2026-06-30",
    )
    response = await hr_handler.get_planning(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_get_timesheet_success(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.get_daily_timesheet_event.return_value = []
    request = make_mocked_request(
        "GET",
        f"/api/v1/hr/technicians/{tech_id}/timesheet?date=2026-06-01",
        match_info={"id": str(tech_id)},
    )
    response = await hr_handler.get_timesheet(request)
    assert response.status == 200


@pytest.mark.asyncio
async def test_get_timesheet_missing_date(hr_handler):
    tech_id = uuid4()
    request = make_mocked_request(
        "GET",
        f"/api/v1/hr/technicians/{tech_id}/timesheet",
        match_info={"id": str(tech_id)},
    )
    response = await hr_handler.get_timesheet(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_get_timesheet_invalid_date(hr_handler):
    tech_id = uuid4()
    request = make_mocked_request(
        "GET",
        f"/api/v1/hr/technicians/{tech_id}/timesheet?date=bad",
        match_info={"id": str(tech_id)},
    )
    response = await hr_handler.get_timesheet(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_get_timesheet_internal_error(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.get_daily_timesheet_event.side_effect = Exception("DB error")
    request = make_mocked_request(
        "GET",
        f"/api/v1/hr/technicians/{tech_id}/timesheet?date=2026-06-01",
        match_info={"id": str(tech_id)},
    )
    response = await hr_handler.get_timesheet(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_update_timesheet_event_success(hr_handler, mock_hr_service):
    tech_id = uuid4()
    entry_id = uuid4()
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(
        return_value=[
            {
                "id": str(entry_id),
                "action_type": "INTERVENTION",
                "start_time": "2026-06-01T08:00:00",
                "end_time": "2026-06-01T10:00:00",
                "status": "PENDING",
            }
        ]
    )
    response = await hr_handler.update_timesheet_event(request)
    assert response.status == 204


@pytest.mark.asyncio
async def test_update_timesheet_event_validation_error(hr_handler):
    tech_id = uuid4()
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(return_value=[{"invalid": "data"}])
    response = await hr_handler.update_timesheet_event(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_update_timesheet_event_internal_error(hr_handler, mock_hr_service):
    tech_id = uuid4()
    entry_id = uuid4()
    mock_hr_service.update_timesheet_event.side_effect = Exception("DB error")
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(
        return_value=[
            {
                "id": str(entry_id),
                "action_type": "INTERVENTION",
                "start_time": "2026-06-01T08:00:00",
                "end_time": "2026-06-01T10:00:00",
                "status": "PENDING",
            }
        ]
    )
    response = await hr_handler.update_timesheet_event(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_validate_timesheet_events_success(hr_handler, mock_hr_service):
    tech_id = uuid4()
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(return_value={"event_ids": [str(uuid4())]})
    response = await hr_handler.validate_timesheet_events(request)
    assert response.status == 204


@pytest.mark.asyncio
async def test_validate_timesheet_events_invalid_uuid(hr_handler):
    tech_id = uuid4()
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(return_value={"event_ids": ["not-a-uuid"]})
    response = await hr_handler.validate_timesheet_events(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_validate_timesheet_events_internal_error(hr_handler, mock_hr_service):
    tech_id = uuid4()
    mock_hr_service.validate_events.side_effect = Exception("DB error")
    request = MagicMock()
    request.match_info = {"id": str(tech_id)}
    request.json = AsyncMock(return_value={"event_ids": [str(uuid4())]})
    response = await hr_handler.validate_timesheet_events(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_remove_timesheet_intervention_success(hr_handler, mock_hr_service):
    tech_id = uuid4()
    event_id = uuid4()
    request = make_mocked_request(
        "DELETE",
        f"/api/v1/hr/technicians/{tech_id}/timesheet/event/{event_id}?date=2026-06-01",
        match_info={"id": str(tech_id), "event_id": str(event_id)},
    )
    response = await hr_handler.remove_timesheet_intervention(request)
    assert response.status == 204


@pytest.mark.asyncio
async def test_remove_timesheet_intervention_missing_date(hr_handler):
    tech_id = uuid4()
    event_id = uuid4()
    request = make_mocked_request(
        "DELETE",
        f"/api/v1/hr/technicians/{tech_id}/timesheet/event/{event_id}",
        match_info={"id": str(tech_id), "event_id": str(event_id)},
    )
    response = await hr_handler.remove_timesheet_intervention(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_remove_timesheet_intervention_invalid_uuid(hr_handler):
    request = make_mocked_request(
        "DELETE",
        "/api/v1/hr/technicians/bad/timesheet/event/bad?date=2026-06-01",
        match_info={"id": "bad", "event_id": "bad"},
    )
    response = await hr_handler.remove_timesheet_intervention(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_remove_timesheet_intervention_not_found(hr_handler, mock_hr_service):
    tech_id = uuid4()
    event_id = uuid4()
    mock_hr_service.delete_intervention.side_effect = KeyError("not found")
    request = make_mocked_request(
        "DELETE",
        f"/api/v1/hr/technicians/{tech_id}/timesheet/event/{event_id}?date=2026-06-01",
        match_info={"id": str(tech_id), "event_id": str(event_id)},
    )
    response = await hr_handler.remove_timesheet_intervention(request)
    assert response.status == 404


@pytest.mark.asyncio
async def test_remove_timesheet_intervention_validated_event(hr_handler, mock_hr_service):
    tech_id = uuid4()
    event_id = uuid4()
    mock_hr_service.delete_intervention.side_effect = ValidatedEventMutationError("locked")
    request = make_mocked_request(
        "DELETE",
        f"/api/v1/hr/technicians/{tech_id}/timesheet/event/{event_id}?date=2026-06-01",
        match_info={"id": str(tech_id), "event_id": str(event_id)},
    )
    response = await hr_handler.remove_timesheet_intervention(request)
    assert response.status == 403


@pytest.mark.asyncio
async def test_remove_timesheet_intervention_internal_error(hr_handler, mock_hr_service):
    tech_id = uuid4()
    event_id = uuid4()
    mock_hr_service.delete_intervention.side_effect = Exception("DB error")
    request = make_mocked_request(
        "DELETE",
        f"/api/v1/hr/technicians/{tech_id}/timesheet/event/{event_id}?date=2026-06-01",
        match_info={"id": str(tech_id), "event_id": str(event_id)},
    )
    response = await hr_handler.remove_timesheet_intervention(request)
    assert response.status == 500


@pytest.mark.asyncio
async def test_export_timesheet_success(hr_handler, mock_hr_service):
    mock_hr_service.export_excel_timesheet.return_value = b"fake_excel_data"

    request = make_mocked_request(
        "GET",
        "/api/v1/hr/timesheet/export?email=test@test.fr&start_date=2023-01-01&end_date=2023-01-31",
    )

    response = await hr_handler.export_timesheet(request)

    assert response.status == 200
    assert (
        response.content_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert response.body == b"fake_excel_data"
    mock_hr_service.export_excel_timesheet.assert_awaited_once_with(
        "test@test.fr", date(2023, 1, 1), date(2023, 1, 31)
    )


@pytest.mark.asyncio
async def test_export_timesheet_missing_params(hr_handler):
    request = make_mocked_request("GET", "/api/v1/hr/timesheet/export?email=test@test.fr")
    response = await hr_handler.export_timesheet(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_export_timesheet_invalid_dates(hr_handler):
    request = make_mocked_request(
        "GET",
        "/api/v1/hr/timesheet/export?email=test@test.fr&start_date=bad-date&end_date=2023-01-31",
    )
    response = await hr_handler.export_timesheet(request)
    assert response.status == 400


@pytest.mark.asyncio
async def test_export_timesheet_not_found(hr_handler, mock_hr_service):
    mock_hr_service.export_excel_timesheet.side_effect = KeyError("Not found")
    request = make_mocked_request(
        "GET",
        "/api/v1/hr/timesheet/export?email=unknown@test.fr&start_date=2023-01-01&end_date=2023-01-31",
    )
    response = await hr_handler.export_timesheet(request)
    assert response.status == 404


@pytest.mark.asyncio
async def test_export_timesheet_internal_error(hr_handler, mock_hr_service):
    mock_hr_service.export_excel_timesheet.side_effect = Exception("DB error")
    request = make_mocked_request(
        "GET",
        "/api/v1/hr/timesheet/export?email=test@test.fr&start_date=2023-01-01&end_date=2023-01-31",
    )
    response = await hr_handler.export_timesheet(request)
    assert response.status == 500

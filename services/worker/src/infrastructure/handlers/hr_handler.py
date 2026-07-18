import logging
from datetime import date
from uuid import UUID
from aiohttp import web
from pydantic import ValidationError

from src.domain.exceptions import ValidatedEventMutationError
from src.application.services.hr_service import HRService
from src.domain.models import TimesheetEntryUpdate, TechnicianCreate
from src.infrastructure.docs.swagger_utils import swagger_from_file

logger = logging.getLogger(__name__)


class HRHandler:
    """HTTP handler for HR-related endpoints."""

    def __init__(self, hr_service: HRService):
        self._hr_service = hr_service

    def register_routes(self, app: web.Application) -> None:
        path = "/api/v1/hr/technicians"
        app.router.add_get(path, self.list_technicians)
        app.router.add_post(path, self.add_technician)
        app.router.add_put(f"{path}/{{id}}", self.edit_technician)
        app.router.add_delete(f"{path}/{{id}}", self.remove_technician)

        app.router.add_get("/api/v1/hr/planning", self.get_planning)

        app.router.add_get(f"{path}/{{id}}/timesheet", self.get_timesheet)
        app.router.add_put(f"{path}/{{id}}/timesheet/event", self.update_timesheet_event)

        app.router.add_patch(f"{path}/{{id}}/timesheet/validate", self.validate_timesheet_events)

        app.router.add_get("/api/v1/hr/timesheet/export", self.export_timesheet)

        app.router.add_delete(
            "/api/v1/hr/technicians/{id}/timesheet/event/{event_id}",
            self.remove_timesheet_intervention,
        )

    @swagger_from_file("hr_get_techs.yaml")
    async def list_technicians(self, request: web.Request) -> web.Response:
        try:
            result = await self._hr_service.list_technicians()
            return web.json_response(result)
        except Exception:
            logger.exception("Failed to fetch technicians")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_post_tech.yaml")
    async def add_technician(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            tech_dto = TechnicianCreate(**data)
            result = await self._hr_service.add_technician(tech_dto)
            return web.json_response(result, status=201)
        except ValidationError as err:
            return web.json_response(
                {"error": "Validation failed", "details": err.errors()}, status=400
            )
        except Exception:
            logger.exception("Failed to add technician")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_put_tech.yaml")
    async def edit_technician(self, request: web.Request) -> web.Response:
        try:
            tech_id = UUID(request.match_info["id"])
            data = await request.json()
            tech_dto = TechnicianCreate(**data)

            result = await self._hr_service.edit_technician(tech_id, tech_dto)
            return web.json_response(result)

        except ValidationError as err:
            return web.json_response(
                {"error": "Validation failed", "details": err.errors()}, status=400
            )
        except ValueError:
            return web.json_response({"error": "Invalid UUID format"}, status=400)
        except KeyError:
            return web.json_response({"error": "Technician not found"}, status=404)
        except Exception:
            logger.exception("Failed to update technician")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_delete_tech.yaml")
    async def remove_technician(self, request: web.Request) -> web.Response:
        try:
            tech_id = UUID(request.match_info["id"])
            await self._hr_service.remove_technician(tech_id)
            return web.Response(status=204)
        except ValueError:
            return web.json_response({"error": "Invalid UUID format"}, status=400)
        except KeyError:
            return web.json_response({"error": "Technician not found"}, status=404)
        except Exception:
            logger.exception("Failed to delete technician")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_get_planning.yaml")
    async def get_planning(self, request: web.Request) -> web.Response:
        try:
            email = request.query.get("email", "").strip()
            start_str = request.query.get("start_date") or request.query.get("start")
            end_str = request.query.get("end_date") or request.query.get("end")

            if not email or not start_str or not end_str:
                return web.json_response({"error": "Missing email, start or end"}, status=400)

            start_date = date.fromisoformat(start_str)
            end_date = date.fromisoformat(end_str)

            result = await self._hr_service.get_planning(email, start_date, end_date)
            return web.json_response(result)

        except ValueError as err:
            return web.json_response({"error": f"Invalid format: {str(err)}"}, status=400)
        except Exception:
            logger.exception("Failed to fetch planning")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_get_timesheet.yaml")
    async def get_timesheet(self, request: web.Request) -> web.Response:
        try:
            technician_id = UUID(request.match_info["id"])
            target_date_str = request.query.get("date")

            if not target_date_str:
                return web.json_response({"error": "Missing date parameter"}, status=400)

            target_date = date.fromisoformat(target_date_str)

            result = await self._hr_service.get_daily_timesheet_event(technician_id, target_date)
            return web.json_response(result)

        except ValueError as err:
            return web.json_response({"error": f"Invalid format: {str(err)}"}, status=400)
        except Exception:
            logger.exception("Failed to fetch timesheets")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_update_timesheet.yaml")
    async def update_timesheet_event(self, request: web.Request) -> web.Response:
        try:
            technician_id = UUID(request.match_info["id"])
            data = await request.json()
            updates = [TimesheetEntryUpdate(**item) for item in data]

            await self._hr_service.update_timesheet_event(technician_id, updates)
            return web.Response(status=204)

        except ValidationError as err:
            return web.json_response(
                {"error": "Validation failed", "details": err.errors()}, status=400
            )
        except Exception:
            logger.exception("Failed to update timesheet event")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_validate_timesheet.yaml")
    async def validate_timesheet_events(self, request: web.Request) -> web.Response:
        try:
            technician_id = UUID(request.match_info["id"])
            data = await request.json()

            event_ids = [UUID(eid) for eid in data.get("event_ids", [])]

            await self._hr_service.validate_events(technician_id, event_ids)
            return web.Response(status=204)

        except ValueError:
            return web.json_response({"error": "Invalid UUID format"}, status=400)
        except Exception:
            logger.exception("Failed to validate timesheet events")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_export_timesheet.yaml")
    async def export_timesheet(self, request: web.Request) -> web.Response:
        try:
            email = request.query.get("email", "").strip()
            start_str = request.query.get("start_date") or request.query.get("start")
            end_str = request.query.get("end_date") or request.query.get("end")

            if not email or not start_str or not end_str:
                return web.json_response(
                    {"error": "Missing 'email', 'start_date', or 'end_date' query parameters"},
                    status=400,
                )

            start_date = date.fromisoformat(start_str)
            end_date = date.fromisoformat(end_str)

            excel_bytes = await self._hr_service.export_excel_timesheet(email, start_date, end_date)

            filename = f"timesheet_{email}_{start_str}_{end_str}.xlsx"
            return web.Response(
                body=excel_bytes,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'},
            )

        except KeyError:
            return web.json_response({"error": "Technician not found"}, status=404)
        except ValueError as err:
            return web.json_response({"error": f"Invalid format: {str(err)}"}, status=400)
        except Exception:
            logger.exception("Failed to export timesheet as Excel")
            return web.json_response({"error": "Internal server error"}, status=500)

    @swagger_from_file("hr_remove_timesheet_intervention.yaml")
    async def remove_timesheet_intervention(self, request: web.Request) -> web.Response:
        try:
            tech_id = UUID(request.match_info["id"])
            event_id = UUID(request.match_info["event_id"])
            target_date_str = request.query.get("date")

            if not target_date_str:
                return web.json_response({"error": "Missing date parameter"}, status=400)

            target_date = date.fromisoformat(target_date_str)

            await self._hr_service.delete_intervention(tech_id, target_date, event_id)
            return web.Response(status=204)

        except ValueError as err:
            return web.json_response(
                {"error": f"Invalid format or validation rule violated: {str(err)}"}, status=400
            )
        except KeyError as err:
            return web.json_response({"error": str(err)}, status=404)
        except ValidatedEventMutationError as err:
            return web.json_response({"error": str(err)}, status=403)
        except Exception:
            logger.exception("Failed to remove timesheet intervention")
            return web.json_response({"error": "Internal server error"}, status=500)

import logging
from datetime import datetime
from aiohttp import web
from pydantic import ValidationError

from src.application.services.tech_service import TechService
from src.domain.models import ManualTimeAdjustmentMessage, FieldTimeEntryRequest
from src.infrastructure.docs.swagger_utils import swagger_from_file

logger = logging.getLogger(__name__)


class TechHandler:
    """HTTP handler for technician-related endpoints."""

    def __init__(self, tech_service: TechService):
        self._tech_service = tech_service

    def register_routes(self, app: web.Application) -> None:
        app.router.add_get("/api/v1/tech/field/state", self.handle_get_field_state)
        app.router.add_post("/api/v1/tech/field/time-entry", self.handle_post_time_entry)
        app.router.add_post("/api/v1/tech/field/time-adjustment", self.handle_post_time_adjustment)

        app.router.add_get("/api/v1/tech/auth", self.check_auth_status)

    @swagger_from_file("tech_get_field_state.yml")
    async def handle_get_field_state(self, request: web.Request) -> web.Response:
        tech_email = request.query.get("email")
        date_str = request.query.get("date")

        if not tech_email or not date_str:
            return web.json_response(
                {"status": "error", "message": "Missing email or date"}, status=400
            )

        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            events = await self._tech_service.get_field_state(tech_email, target_date)
            return web.json_response({"status": "success", "events": events})

        except ValueError:
            return web.json_response(
                {"status": "error", "message": "Invalid date format. Expected YYYY-MM-DD"},
                status=400,
            )
        except KeyError:
            return web.json_response(
                {"status": "error", "message": "Technician not found"}, status=404
            )
        except Exception:
            logger.exception("Field state retrieval error")
            return web.json_response({"status": "error", "message": "Internal error"}, status=500)

    @swagger_from_file("tech_post_time_entry.yml")
    async def handle_post_time_entry(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            req_dto = FieldTimeEntryRequest(**data)

            await self._tech_service.submit_time_entry(req_dto)

            return web.json_response(
                {"status": "success", "message": "Pointage acheminé au Service Bus"}, status=202
            )

        except PermissionError as err:
            return web.json_response({"status": "error", "message": str(err)}, status=403)
        except ValidationError as err:
            return web.json_response(
                {"status": "error", "message": f"Payload invalide: {err.errors()}"}, status=400
            )
        except Exception:
            logger.exception("Time entry dispatch error")
            return web.json_response({"status": "error", "message": "Internal error"}, status=500)

    @swagger_from_file("tech_post_time_adjustment.yml")
    async def handle_post_time_adjustment(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            req_dto = ManualTimeAdjustmentMessage(**data)

            await self._tech_service.submit_time_adjustment(req_dto)

            return web.json_response(
                {"status": "success", "message": "Formulaire acheminé au Service Bus"}, status=202
            )

        except PermissionError as err:
            return web.json_response({"status": "error", "message": str(err)}, status=403)
        except ValidationError as err:
            return web.json_response(
                {"status": "error", "message": f"Formulaire invalide: {err.errors()}"}, status=400
            )
        except Exception:
            logger.exception("Time adjustment dispatch error")
            return web.json_response({"status": "error", "message": "Internal error"}, status=500)

    @swagger_from_file("tech_auth.yml")
    async def check_auth_status(self, request: web.Request) -> web.Response:
        try:
            email = request.query.get("email", "").strip().lower()
            if not email:
                return web.json_response({"is_technician": False})

            is_tech = await self._tech_service.check_auth(email)

            return web.json_response({"is_technician": is_tech})
        except Exception:
            logger.exception("Failed to verify technician auth status")
            return web.json_response({"error": "Internal server error"}, status=500)

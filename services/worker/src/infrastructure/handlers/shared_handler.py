import logging
from datetime import date
from uuid import UUID

from aiohttp import web
from src.application.interfaces import SharedRepository
from src.infrastructure.docs.swagger_utils import swagger_from_file

logger = logging.getLogger(__name__)


class SharedHandler:
    def __init__(self, repo: SharedRepository):
        self._repo = repo

    def register_routes(self, app: web.Application) -> None:
        app.router.add_post("/api/v1/shared/database-purge", self.handle_database_purge)

    @swagger_from_file("database_purge.yml")
    async def handle_database_purge(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()

            start_str = data.get("start_date")
            end_str = data.get("end_date")
            if not start_str or not end_str:
                return web.json_response(
                    {"status": "error", "message": "Missing 'start_date' or 'end_date'"},
                    status=400,
                )

            start_date = date.fromisoformat(start_str)
            end_date = date.fromisoformat(end_str)
            if start_date > end_date:
                return web.json_response(
                    {"status": "error", "message": "'start_date' must not be after 'end_date'"},
                    status=400,
                )

            raw_tech_ids = data.get("tech_ids")
            tech_ids = None
            if raw_tech_ids is not None:
                if not isinstance(raw_tech_ids, list) or not raw_tech_ids:
                    return web.json_response(
                        {
                            "status": "error",
                            "message": "'tech_ids' must be a non-empty list or null for all",
                        },
                        status=400,
                    )
                tech_ids = [UUID(tid) for tid in raw_tech_ids]

            deleted_count = await self._repo.purge_timesheets(tech_ids, start_date, end_date)
            return web.json_response(
                {
                    "status": "success",
                    "message": f"{deleted_count} timesheet entries purged",
                    "deleted_count": deleted_count,
                }
            )
        except (ValueError, TypeError):
            return web.json_response(
                {"status": "error", "message": "Invalid date or UUID format"}, status=400
            )
        except Exception:
            logger.exception("Error during timesheet purge")
            return web.json_response({"status": "error", "message": "Internal error"}, status=500)

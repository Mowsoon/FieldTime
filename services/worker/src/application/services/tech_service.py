import json
from datetime import datetime, timezone, date
from azure.servicebus.aio import ServiceBusSender
from azure.servicebus import ServiceBusMessage

from src.application.interfaces import TechRepository
from src.domain.models import FieldTimeEntryRequest, ManualTimeAdjustmentMessage


class TechService:
    """Application service responsible for managing technicians and their timesheets."""

    def __init__(self, repo: TechRepository, sb_sender: ServiceBusSender | None = None):
        self._repo = repo
        self._sb_sender = sb_sender

    async def get_field_state(self, email: str, target_date: date) -> list[dict]:
        return await self._repo.get_field_state_events(email, target_date)

    async def submit_time_entry(self, req_dto: FieldTimeEntryRequest) -> None:
        if await self._repo.check_day_locked_for_tech(req_dto.email, req_dto.date):
            raise PermissionError("Journée verrouillée par la validation RH")

        sb_payload = {
            "email": req_dto.email,
            "event_type": req_dto.event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "longitude": 0.0,
            "latitude": 0.0,
            "project_id": req_dto.project_id,
        }

        if self._sb_sender:
            msg = ServiceBusMessage(json.dumps(sb_payload).encode("utf-8"))
            await self._sb_sender.send_messages(msg)

    async def submit_time_adjustment(self, req_dto: ManualTimeAdjustmentMessage) -> None:
        if await self._repo.check_day_locked_for_tech(req_dto.email, req_dto.date):
            raise PermissionError("Journée verrouillée par la validation RH")

        if self._sb_sender:
            msg = ServiceBusMessage(req_dto.model_dump_json().encode("utf-8"))
            await self._sb_sender.send_messages(msg)

    async def check_auth(self, email: str) -> bool:
        return await self._repo.check_technician_exists(email)

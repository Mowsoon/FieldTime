from abc import ABC, abstractmethod
from datetime import date
from typing import List
from uuid import UUID
from src.domain.models import (
    ManualTimeAdjustmentMessage,
    Technician,
    TechnicianCreate,
    TimeEntryCreate,
    TimesheetEntry,
    TimesheetEntryUpdate,
)


class HRRepository(ABC):
    @abstractmethod
    async def get_all_technicians(self) -> list[Technician]:
        pass

    @abstractmethod
    async def create_technician(self, tech_create: TechnicianCreate) -> Technician:
        pass

    @abstractmethod
    async def update_technician(
        self, technician_id: UUID, tech_update: TechnicianCreate
    ) -> Technician:
        pass

    @abstractmethod
    async def delete_technician(self, technician_id: UUID) -> None:
        pass

    @abstractmethod
    async def get_timesheets_for_period(
        self, technician_id: UUID, start_date: date, days: int = 2
    ) -> list[TimesheetEntry]:
        pass

    @abstractmethod
    async def update_timesheet_entries(
        self, technician_id: UUID, entries: list["TimesheetEntryUpdate"]
    ) -> None:
        pass

    @abstractmethod
    async def validate_timesheet_events(self, technician_id: UUID, event_ids: list[UUID]) -> None:
        pass

    @abstractmethod
    async def apply_timesheet_mutations(
        self, technician_id: UUID, ids_to_delete: List[UUID], updates: List[TimesheetEntryUpdate]
    ) -> None:
        pass


class TechRepository(ABC):
    @abstractmethod
    async def log_time_entry(self, pointage: TimeEntryCreate) -> UUID:
        pass

    @abstractmethod
    async def log_time_adjustment(self, form: ManualTimeAdjustmentMessage) -> None:
        pass

    @abstractmethod
    def check_day_locked_for_tech(self, email: str, date: date) -> bool:
        pass

    @abstractmethod
    async def get_field_state_events(self, email: str, date: date) -> list[dict]:
        pass

    @abstractmethod
    async def check_technician_exists(self, email: str) -> bool:
        pass


class EmailSender(ABC):
    @abstractmethod
    async def send(self, recipient: str, subject: str, plain_text: str, html: str) -> None:
        pass


class SharedRepository(ABC):
    @abstractmethod
    async def purge_timesheets(
        self, tech_ids: List[UUID] | None, start_date: date, end_date: date
    ) -> int:
        pass

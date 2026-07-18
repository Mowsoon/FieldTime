from datetime import date

import pytest
from uuid import UUID
from src.application.interfaces import HRRepository, TechRepository, SharedRepository
from src.domain.models import (
    ManualTimeAdjustmentMessage,
    Technician,
    TechnicianCreate,
    TimesheetEntry,
    TimesheetEntryUpdate,
)


@pytest.mark.asyncio
async def test_technician_repository_protocol_signatures():
    class DummyHrRepository(HRRepository):
        async def get_all_technicians(self) -> list[Technician]:
            return []

        async def create_technician(self, technician: TechnicianCreate) -> Technician:
            pass  # type: ignore

        async def update_technician(
            self, technician_id: UUID, technician: TechnicianCreate
        ) -> Technician:
            pass  # type: ignore

        async def delete_technician(self, technician_id: UUID) -> None:
            pass  # type: ignore

        async def get_timesheets_for_period(
            self, technician_id: UUID, start_date: date, days: int = 2
        ) -> list[TimesheetEntry]:
            return []

        async def update_timesheet_entries(
            self, technician_id: UUID, entries: list["TimesheetEntryUpdate"]
        ) -> None:
            pass  # type: ignore

        async def validate_timesheet_events(
            self, technician_id: UUID, event_ids: list[UUID]
        ) -> None:
            pass  # type: ignore

        async def apply_timesheet_mutations(
            self,
            technician_id: UUID,
            ids_to_delete: list[UUID],
            updates: list[TimesheetEntryUpdate],
        ) -> None:
            pass  # type: ignore

    repo = DummyHrRepository()
    assert await repo.get_all_technicians() == []

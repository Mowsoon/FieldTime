import json
import logging
import datetime
from uuid import UUID
import asyncpg

from src.domain.models import (
    Technician,
    TechnicianCreate,
    TimesheetEntry,
    TimesheetEntryUpdate,
)
from src.application.interfaces import HRRepository
from src.infrastructure.db.queries.hr_queries import HRQueries
from src.infrastructure.db.mappers.hr_mapper import HRMapper

logger = logging.getLogger(__name__)


class PostgresHRRepository(HRRepository):
    """Postgres implementation of the HRRepository interface."""

    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def get_all_technicians(self) -> list[Technician]:
        async with self._pool.acquire() as conn:
            records = await conn.fetch(HRQueries.GET_ALL_TECHNICIANS)
            return [HRMapper.to_technician(dict(r)) for r in records]

    async def create_technician(self, technician: TechnicianCreate) -> Technician:
        async with self._pool.acquire() as conn:
            record = await conn.fetchrow(
                HRQueries.CREATE_TECHNICIAN,
                technician.name,
                technician.email,
                technician.base_latitude,
                technician.base_longitude,
            )
            if not record:
                raise RuntimeError("Insertion or reactivation failure.")

            logger.info("Inserted or reactivated technician: %s", technician.email)
            return HRMapper.to_technician(dict(record))

    async def update_technician(
        self, technician_id: UUID, technician: TechnicianCreate
    ) -> Technician:
        async with self._pool.acquire() as conn:
            record = await conn.fetchrow(
                HRQueries.UPDATE_TECHNICIAN,
                technician.name,
                technician.email,
                technician.base_latitude,
                technician.base_longitude,
                technician_id,
            )
            if not record:
                raise KeyError(f"Technician {technician_id} missing.")

            logger.info("Updated technician: %s", str(technician_id))
            return HRMapper.to_technician(dict(record))

    async def delete_technician(self, technician_id: UUID) -> None:
        async with self._pool.acquire() as conn:
            result = await conn.execute(HRQueries.DELETE_TECHNICIAN, technician_id)
            if result == "UPDATE 0":
                raise KeyError(f"Technician {technician_id} missing.")

            logger.info("Soft-deleted technician: %s", str(technician_id))

    async def get_timesheets_for_period(
        self, technician_id: UUID, start_date: datetime.date, days: int = 2
    ) -> list[TimesheetEntry]:

        end_date = start_date + datetime.timedelta(days=days)

        async with self._pool.acquire() as conn:
            records = await conn.fetch(
                HRQueries.GET_TIMESHEETS_PERIOD, technician_id, start_date, end_date
            )
            return [HRMapper.to_timesheet_entry(dict(r)) for r in records]

    async def update_timesheet_entries(
        self, technician_id: UUID, entries: list[TimesheetEntryUpdate]
    ) -> None:
        data = [
            (
                e.id,
                technician_id,
                e.action_type.value,
                e.start_time,
                e.end_time,
                e.status.value,
                json.dumps(e.payload) if e.payload else None,
            )
            for e in entries
        ]

        async with self._pool.acquire() as conn:
            await conn.executemany(HRQueries.UPSERT_TIMESHEETS_BATCH, data)
            logger.info(
                "Batch upserted %d timesheet entries for tech %s", len(entries), technician_id
            )

    async def validate_timesheet_events(self, technician_id: UUID, event_ids: list[UUID]) -> None:
        async with self._pool.acquire() as conn:
            result = await conn.execute(HRQueries.VALIDATE_TIMESHEETS, technician_id, event_ids)
            logger.info("Validated events for tech %s: %s", technician_id, result)

    async def apply_timesheet_mutations(
        self, technician_id: UUID, ids_to_delete: list[UUID], updates: list[TimesheetEntryUpdate]
    ) -> None:
        update_data = [
            (
                e.id,
                technician_id,
                e.action_type.value,
                e.start_time,
                e.end_time,
                e.status.value,
                json.dumps(e.payload) if e.payload else None,
            )
            for e in updates
        ]

        async with self._pool.acquire() as conn:
            async with conn.transaction():
                if ids_to_delete:
                    await conn.execute(HRQueries.DELETE_TIMESHEETS, ids_to_delete)
                if update_data:
                    await conn.executemany(HRQueries.UPSERT_TIMESHEETS_BATCH, update_data)

        logger.info(
            "Applied timesheet mutations for tech %s: %d deleted, %d updated",
            technician_id,
            len(ids_to_delete),
            len(updates),
        )

import logging
import json
import datetime
from uuid import UUID
import asyncpg

from src.domain.models import (
    TimeEntryCreate,
    ManualTimeAdjustmentMessage,
    RawEventType,
    RawEventDto,
    TimesheetDto,
)
from src.domain.services.timesheet_generator import TimesheetGenerator
from src.domain.exceptions import ValidatedEventMutationError
from src.application.interfaces import TechRepository

from src.infrastructure.db.queries.tech_queries import TechQueries
from src.infrastructure.db.mappers.event_mapper import EventMapper, RawEventInsertArgs

logger = logging.getLogger(__name__)


class PostgresTechRepository(TechRepository):
    """Postgres implementation of the TechRepository interface."""

    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def _get_tech_id(self, email: str) -> UUID:
        async with self._pool.acquire() as conn:
            tech_id = await conn.fetchval(TechQueries.GET_TECH_ID, email)
            if not tech_id:
                logger.error("Technician %s not found or inactive", email)
                raise KeyError(f"Technician {email} not found or inactive.")
            return tech_id

    async def _ensure_unlocked(self, tech_id: UUID, date_str: str, email: str) -> None:
        async with self._pool.acquire() as conn:
            if await conn.fetchval(TechQueries.CHECK_LOCK, tech_id, date_str):
                logger.warning("Hard Reject : Day %s locked for %s", date_str, email)
                raise ValidatedEventMutationError(f"Day {date_str} locked by HR validation.")

    async def _set_jwt(self, conn: asyncpg.Connection, tech_id: UUID) -> None:
        jwt_claims = json.dumps({"tech_id": str(tech_id)})
        await conn.execute("SELECT set_config('request.jwt.claims', $1, true)", jwt_claims)

    async def _insert_events(
        self, conn: asyncpg.Connection, events: list[RawEventInsertArgs]
    ) -> None:
        data = [(e.id, e.tech_id, e.event_type, e.payload, e.longitude, e.latitude) for e in events]
        await conn.executemany(TechQueries.INSERT_EVENT, data)

    async def log_time_entry(self, time_entry: TimeEntryCreate) -> UUID:
        tech_id = await self._get_tech_id(time_entry.email)
        event_arg = EventMapper.from_time_entry(tech_id, time_entry)

        async with self._pool.acquire() as conn:
            async with conn.transaction():
                await self._set_jwt(conn, tech_id)
                await self._insert_events(conn, [event_arg])

        logger.info("Saved time entry %s for %s", event_arg.event_type, time_entry.email)

        if event_arg.event_type == RawEventType.ARRIVEE_MAISON.value:
            await self.process_timesheets_window(tech_id, time_entry.timestamp.date())

        return event_arg.id

    async def log_time_adjustment(self, form: ManualTimeAdjustmentMessage) -> None:
        tech_id = await self._get_tech_id(form.email)
        await self._ensure_unlocked(tech_id, form.date, form.email)
        events = EventMapper.from_adjustment(tech_id, form)

        async with self._pool.acquire() as conn:
            async with conn.transaction():
                await self._set_jwt(conn, tech_id)
                await self._insert_events(conn, events)

        logger.info("Time adjustment form registered for %s at %s", form.email, form.date)
        await self.process_timesheets_window(tech_id, form.date)

    async def process_timesheets_window(self, tech_id: UUID, target_date: datetime.date) -> None:
        async with self._pool.acquire() as conn:
            raw_events = await self._fetch_events_in_window(conn, tech_id, target_date)
            if not raw_events:
                return

            timesheets = TimesheetGenerator.generate(raw_events)
            if timesheets:
                async with conn.transaction():
                    await self._upsert_timesheets(conn, timesheets)

        logger.info("Processed %d timesheets for %s on %s", len(timesheets), tech_id, target_date)

    async def check_day_locked_for_tech(self, email: str, date_str: str) -> bool:
        tech_id = await self._get_tech_id(email)
        async with self._pool.acquire() as conn:
            return bool(await conn.fetchval(TechQueries.CHECK_LOCK, tech_id, date_str))

    async def get_field_state_events(self, email: str, date_str: str) -> list[dict]:
        await self._get_tech_id(email)
        async with self._pool.acquire() as conn:
            records = await conn.fetch(TechQueries.GET_FIELD_STATE, email, date_str)
            return [dict(r) for r in records]

    async def _fetch_events_in_window(
        self, conn: asyncpg.Connection, tech_id: UUID, target_date: datetime.date
    ) -> list[RawEventDto]:
        records = await conn.fetch(TechQueries.FETCH_EVENTS_WINDOW, tech_id, target_date)
        return [
            RawEventDto(
                id=r["id"],
                tech_id=r["tech_id"],
                event_type=RawEventType(r["event_type"]),
                timestamp=r["timestamp"],
                project_id=r["project_id"],
            )
            for r in records
        ]

    async def _upsert_timesheets(
        self, conn: asyncpg.Connection, timesheets: list[TimesheetDto]
    ) -> None:
        data = [
            (
                ts.tech_id,
                ts.raw_event_id,
                ts.action_type.value,
                ts.start_time,
                ts.end_time,
                json.dumps(ts.payload) if ts.payload else None,
            )
            for ts in timesheets
        ]
        await conn.executemany(TechQueries.UPSERT_TIMESHEETS, data)

    async def check_technician_exists(self, email: str) -> bool:
        async with self._pool.acquire() as conn:
            exists = await conn.fetchval(TechQueries.CHECK_TECH_EXISTS, email)
            return bool(exists)

import logging
from datetime import date
from typing import List
from uuid import UUID

import asyncpg
from src.application.interfaces import SharedRepository

logger = logging.getLogger(__name__)


class PostgresSharedRepository(SharedRepository):
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def purge_timesheets(
        self, tech_ids: List[UUID] | None, start_date: date, end_date: date
    ) -> int:
        query = """
            DELETE FROM api.timesheets
            WHERE start_time::date BETWEEN $1 AND $2
              AND ($3::uuid[] IS NULL OR tech_id = ANY($3::uuid[]))
        """
        async with self._pool.acquire() as conn:
            status = await conn.execute(query, start_date, end_date, tech_ids)
            deleted_count = int(status.split()[-1])
            logger.info(
                "Purged %d timesheet rows (techs=%s, period=%s -> %s).",
                deleted_count,
                "all" if tech_ids is None else len(tech_ids),
                start_date,
                end_date,
            )
            return deleted_count

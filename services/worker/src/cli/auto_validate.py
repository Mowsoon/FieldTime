import asyncio
import logging
import asyncpg

from azure.identity.aio import DefaultAzureCredential

from src.config import Config
from src.infrastructure.db.entra_auth import EntraTokenProvider

# ------------------------------------------------------------------------------
# VALIDATION JOB
#
# This job is responsible for validating timesheet entries that have been
# created but not yet validated. It is triggered by the creation of a new
# timesheet entry in the database.
#
# The job is designed to be run periodically, typically once a day, to ensure
# that all pending timesheet entries are validated. The job is also triggered
# by the creation of a new timesheet entry, which can be useful for testing
# purposes.
# ------------------------------------------------------------------------------


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("auto_validate_job")

AUTO_VALIDATE_QUERY = """
    UPDATE api.timesheets
    SET status = 'VALIDATED',
        updated_at = NOW()
    WHERE status IN ('PENDING', 'MODIFIED')
      AND (tech_id, start_time::date) IN (
          SELECT tech_id, start_time::date
          FROM api.timesheets
          WHERE action_type = 'TRAJET_ALLER'
            AND created_at <= NOW() - INTERVAL '7 days'
      )
    RETURNING id;
"""


async def run_auto_validation() -> None:
    logger.info("Starting auto-validation job")

    credential = DefaultAzureCredential()
    token_provider = EntraTokenProvider(credential=credential)

    try:
        pool = await asyncpg.create_pool(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=token_provider.get_token,
            database=Config.DB_NAME,
            ssl=Config.DB_SSLMODE,
            min_size=1,
            max_size=2,
        )
        if not pool:
            raise RuntimeError("Failed to initialize database pool.")

        try:
            async with pool.acquire() as conn:
                records = await conn.fetch(AUTO_VALIDATE_QUERY)
                logger.info("Auto-validated %d timesheet entries", len(records))
        except Exception as e:
            logger.exception("Error during auto-validation: %s", str(e))
            raise
        finally:
            await pool.close()
    finally:
        await credential.close()


if __name__ == "__main__":
    asyncio.run(run_auto_validation())

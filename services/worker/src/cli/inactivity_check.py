import json
import logging
import asyncio
from datetime import datetime, timedelta, timezone
from azure.identity.aio import DefaultAzureCredential
from azure.servicebus.aio import ServiceBusClient
from azure.servicebus import ServiceBusMessage
from src.infrastructure.db.entra_auth import EntraTokenProvider
import asyncpg

from src.config import Config

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


class InactivityCheck:
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool

    async def get_inactive_technicians(self, days_threshold: int = 7) -> list[str]:
        query = """
            SELECT t.email
            FROM api.technicians t
            LEFT JOIN api.raw_events e
                ON t.id = e.tech_id AND e.created_at >= $1
            WHERE e.id IS NULL AND t.is_active
        """

        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_threshold)

        async with self.db_pool.acquire() as conn:
            records = await conn.fetch(query, cutoff_date)
            return [record["email"] for record in records]


class NotificationPublisher:
    def __init__(self, sb_client: ServiceBusClient, queue_name: str):
        self._sender = sb_client.get_queue_sender(queue_name)
        self._manager_email = Config.MANAGER_EMAIL

    async def publish(self, emails: list[str]) -> None:
        if not emails:
            logger.info("No emails to send. Skipping.")
            return

        payload = {
            "recipient": self._manager_email,
            "subject": "Weekly Inactivity Report",
            "inactive_technicians": emails,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        message = ServiceBusMessage(body=json.dumps(payload).encode("utf-8"))
        await self._sender.send_messages(message)
        logger.info("Inactivity report published to Service Bus successfully.")


async def run() -> None:
    logger.info("Starting inactivity check...")

    sb_namespace = Config.SERVICEBUS_FULLY_QUALIFIED_NAMESPACE
    queue_name = Config.NOTIFICATION_QUEUE_NAME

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
            sb_client = ServiceBusClient(sb_namespace, credential=credential)

            detector = InactivityCheck(pool)
            techs = await detector.get_inactive_technicians()

            async with sb_client:
                publisher = NotificationPublisher(sb_client, queue_name)
                await publisher.publish(techs)

        except Exception as e:
            logger.exception("Error during inactivity check: %s", str(e))
            raise

        finally:
            await pool.close()
    finally:
        await credential.close()
        logger.info("Inactivity check completed.")


if __name__ == "__main__":
    asyncio.run(run())

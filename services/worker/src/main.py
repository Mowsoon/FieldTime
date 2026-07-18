import asyncio
import logging
import sys
import asyncpg
from aiohttp import web

from src.config import Config
from src.domain.models import AppHealth
from src.infrastructure.db.entra_auth import EntraTokenProvider
from src.infrastructure.monitoring.health_server import HealthServer
from src.infrastructure.db.repositories.hr_repository import PostgresHRRepository
from src.infrastructure.db.repositories.tech_repository import PostgresTechRepository
from src.infrastructure.db.repositories.shared_repository import PostgresSharedRepository
from src.application.services.tech_service import TechService
from src.application.services.hr_service import HRService
from src.infrastructure.clients.lucca_client import LuccaClient
from src.infrastructure.clients.pme_client import PMEClient
from src.infrastructure.auth.swa_auth import swa_auth_middleware
from src.infrastructure.handlers.hr_handler import HRHandler
from src.infrastructure.handlers.tech_handler import TechHandler
from src.infrastructure.handlers.shared_handler import SharedHandler
from src.infrastructure.messaging.servicebus_consumer import TimeEntryMessageConsumer
from src.infrastructure.messaging.notification_consumer import NotificationMessageConsumer
from src.infrastructure.clients.acs_email_client import ACSEmailClient
from azure.servicebus.aio import ServiceBusClient
from azure.identity.aio import DefaultAzureCredential
from aiohttp_swagger3 import SwaggerDocs, SwaggerInfo, SwaggerUiSettings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


async def main() -> None:
    credential = DefaultAzureCredential()
    token_provider = EntraTokenProvider(credential=credential)

    pool = await asyncpg.create_pool(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=token_provider.get_token,
        database=Config.DB_NAME,
        ssl=Config.DB_SSLMODE,
        min_size=2,
        max_size=10,
    )
    if not pool:
        logger.critical("Failed to initialize database pool.")
        await credential.close()
        sys.exit(1)

    health_server = None
    api_runner = None
    sb_client = None
    sb_sender = None
    notification_sender = None

    try:
        health_state = AppHealth()

        health_server = HealthServer(
            health_state=health_state, host=Config.HEALTH_HOST, port=Config.HEALTH_PORT
        )
        await health_server.start()

        sb_client = ServiceBusClient(
            fully_qualified_namespace=Config.SERVICEBUS_FULLY_QUALIFIED_NAMESPACE,
            credential=credential,
        )
        sb_sender = sb_client.get_queue_sender(Config.SERVICEBUS_QUEUE_NAME)
        notification_sender = sb_client.get_queue_sender(Config.NOTIFICATION_QUEUE_NAME)

        hr_repo = PostgresHRRepository(pool=pool)
        tech_repo = PostgresTechRepository(pool=pool)
        shared_repo = PostgresSharedRepository(pool=pool)

        middlewares = [swa_auth_middleware] if Config.SWA_AUTH_ENABLED else []
        api_app = web.Application(middlewares=middlewares)

        lucca_client = LuccaClient(api_key=Config.LUCCA_API_KEY, api_url=Config.LUCCA_API_URL)
        pme_client = PMEClient(
            api_key=Config.PME_API_KEY,
            service_key=Config.PME_SERVICE_KEY,
            api_url=Config.PME_API_URL,
        )

        tech_service = TechService(repo=tech_repo, sb_sender=sb_sender)
        hr_service = HRService(repo=hr_repo, lucca_client=lucca_client, pme_client=pme_client)

        hr_handler = HRHandler(hr_service=hr_service)
        tech_handler = TechHandler(tech_service=tech_service)
        shared_handler = SharedHandler(repo=shared_repo)

        hr_handler.register_routes(api_app)
        tech_handler.register_routes(api_app)
        shared_handler.register_routes(api_app)

        SwaggerDocs(
            api_app,
            swagger_ui_settings=SwaggerUiSettings(path="/api/v1/docs"),
            info=SwaggerInfo(
                title="FieldTime API",
                version="1.0.0",
            ),
        )

        sb_consumer = TimeEntryMessageConsumer(
            namespace=Config.SERVICEBUS_FULLY_QUALIFIED_NAMESPACE,
            queue_name=Config.SERVICEBUS_QUEUE_NAME,
            repo=tech_repo,
            notification_sender=notification_sender,
        )

        email_client = ACSEmailClient(
            endpoint=Config.ACS_ENDPOINT,
            sender_address=Config.SENDER_EMAIL,
            credential=credential,
        )
        notification_consumer = NotificationMessageConsumer(
            namespace=Config.SERVICEBUS_FULLY_QUALIFIED_NAMESPACE,
            queue_name=Config.NOTIFICATION_QUEUE_NAME,
            email_sender=email_client,
        )

        async def start_background_tasks(app: web.Application) -> None:
            await sb_consumer.start()
            await notification_consumer.start()

        async def cleanup_background_tasks(app: web.Application) -> None:
            await sb_consumer.stop()
            await notification_consumer.stop()
            await email_client.close()

            if sb_sender:
                await sb_sender.close()
            if notification_sender:
                await notification_sender.close()
            if sb_client:
                await sb_client.close()

        api_app.on_startup.append(start_background_tasks)
        api_app.on_cleanup.append(cleanup_background_tasks)

        api_runner = web.AppRunner(api_app)
        await api_runner.setup()
        api_site = web.TCPSite(api_runner, Config.API_HOST, Config.API_PORT)
        await api_site.start()
        logger.info("RH API Server active on host port integration mapping.")

        while True:
            await asyncio.sleep(3600)

    except asyncio.CancelledError:
        logger.info("Task lifecycle cancellation triggered.")
    finally:
        logger.info("Executing graceful shutdown sequence.")
        if api_runner:
            await api_runner.cleanup()
        if health_server:
            await health_server.stop()
        if pool:
            await pool.close()
        await credential.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker shutdown requested via signal.")

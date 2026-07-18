import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock

from src.main import main


@pytest.mark.asyncio
@patch("src.main.DefaultAzureCredential")
@patch("src.main.ServiceBusClient")
@patch("src.main.ACSEmailClient")
@patch("src.main.NotificationMessageConsumer")
@patch("src.main.TimeEntryMessageConsumer")
@patch("src.main.web.TCPSite")
@patch("src.main.web.AppRunner")
@patch("src.main.web.Application")
@patch("src.main.SwaggerDocs")
@patch("src.main.SharedHandler")
@patch("src.main.TechHandler")
@patch("src.main.HRHandler")
@patch("src.main.PostgresSharedRepository")
@patch("src.main.PostgresTechRepository")
@patch("src.main.PostgresHRRepository")
@patch("src.main.HealthServer")
@patch("src.main.asyncpg.create_pool", new_callable=AsyncMock)
async def test_main_startup_shutdown(
    mock_create_pool,
    mock_health_server_cls,
    mock_hr_repo_cls,
    mock_tech_repo_cls,
    mock_shared_repo_cls,
    mock_hr_handler_cls,
    mock_tech_handler_cls,
    mock_shared_handler_cls,
    mock_swagger_docs_cls,
    mock_app_cls,
    mock_runner_cls,
    mock_site_cls,
    mock_consumer_cls,
    mock_notification_consumer_cls,
    mock_email_client_cls,
    mock_sb_client_cls,
    mock_credential_cls,
) -> None:
    mock_pool = MagicMock()
    mock_pool.close = AsyncMock()
    mock_create_pool.return_value = mock_pool

    mock_health_server = AsyncMock()
    mock_health_server_cls.return_value = mock_health_server

    mock_runner = AsyncMock()
    mock_runner_cls.return_value = mock_runner

    mock_site = AsyncMock()
    mock_site_cls.return_value = mock_site

    mock_consumer = AsyncMock()
    mock_consumer_cls.return_value = mock_consumer

    mock_notification_consumer = AsyncMock()
    mock_notification_consumer_cls.return_value = mock_notification_consumer

    mock_email_client = AsyncMock()
    mock_email_client_cls.return_value = mock_email_client

    mock_credential = AsyncMock()
    mock_credential_cls.return_value = mock_credential

    mock_sb_client = MagicMock()
    mock_sb_client.close = AsyncMock()

    mock_sb_sender = AsyncMock()
    mock_notification_sender = AsyncMock()
    mock_sb_client.get_queue_sender.side_effect = [mock_sb_sender, mock_notification_sender]
    mock_sb_client_cls.return_value = mock_sb_client

    mock_app = MagicMock()
    mock_app.on_startup = []
    mock_app.on_cleanup = []
    mock_app_cls.return_value = mock_app

    async def stop_loop(*args: object, **kwargs: object) -> None:
        raise asyncio.CancelledError()

    mock_site.start.side_effect = stop_loop

    await main()

    mock_create_pool.assert_called_once()
    pool_kwargs = mock_create_pool.call_args.kwargs
    assert callable(pool_kwargs["password"])
    assert "DB_PASSWORD" not in pool_kwargs
    mock_health_server.start.assert_called_once()
    mock_runner.setup.assert_called_once()
    mock_site.start.assert_called_once()
    mock_swagger_docs_cls.assert_called_once()

    for hook in mock_app.on_startup:
        await hook(mock_app)
    mock_consumer.start.assert_called_once()
    mock_notification_consumer.start.assert_called_once()

    for hook in mock_app.on_cleanup:
        await hook(mock_app)
    mock_consumer.stop.assert_called_once()
    mock_notification_consumer.stop.assert_called_once()
    mock_email_client.close.assert_called_once()
    mock_sb_sender.close.assert_called_once()
    mock_notification_sender.close.assert_called_once()
    mock_sb_client.close.assert_called_once()

    consumer_kwargs = mock_consumer_cls.call_args.kwargs
    assert consumer_kwargs["notification_sender"] is mock_notification_sender
    mock_credential.close.assert_called_once()

    mock_health_server.stop.assert_called_once()
    mock_pool.close.assert_called_once()

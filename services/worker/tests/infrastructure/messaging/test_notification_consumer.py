import json
import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from azure.servicebus.exceptions import ServiceBusError
from src.infrastructure.messaging.notification_consumer import (
    NotificationMessageConsumer,
    build_rejection_bodies,
    build_report_bodies,
)
from src.domain.models import AdjustmentRejectedMessage, InactivityReportMessage

VALID_PAYLOAD = {
    "recipient": "manager@example.com",
    "subject": "Weekly Inactivity Report",
    "inactive_technicians": ["tech1@example.com", "tech2@example.com"],
    "generated_at": "2026-07-16T08:00:00Z",
}

REJECTION_PAYLOAD = {
    "recipient": "tech@example.com",
    "date": "2026-06-01",
    "reason": "Day 2026-06-01 locked by HR validation.",
    "occurred_at": "2026-07-16T08:00:00Z",
}


@pytest.fixture
def mock_sender():
    return AsyncMock()


def test_build_report_bodies():
    report = InactivityReportMessage(
        recipient="manager@example.com",
        subject="Weekly Inactivity Report",
        inactive_technicians=["tech1@example.com", "tech2@example.com"],
        generated_at=datetime(2026, 7, 16, 8, 0, tzinfo=timezone.utc),
    )
    plain_text, html = build_report_bodies(report)

    assert "- tech1@example.com" in plain_text
    assert "- tech2@example.com" in plain_text
    assert "16/07/2026 08:00" in plain_text
    assert "<li>tech1@example.com</li>" in html
    assert "<li>tech2@example.com</li>" in html


def test_build_rejection_bodies():
    rejection = AdjustmentRejectedMessage(
        recipient="tech@example.com",
        date="2026-06-01",
        reason="Day 2026-06-01 locked by HR validation.",
        occurred_at=datetime(2026, 7, 16, 8, 0, tzinfo=timezone.utc),
    )
    plain_text, html = build_rejection_bodies(rejection)

    assert "01/06/2026" in plain_text
    assert "locked by HR validation" in plain_text
    assert "16/07/2026 08:00" in plain_text
    assert "01/06/2026" in html
    assert "locked by HR validation" in html


@pytest.mark.asyncio
async def test_process_message_rejection_success(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [json.dumps(REJECTION_PAYLOAD).encode("utf-8")]

    await consumer._process_message(msg, receiver)

    mock_sender.send.assert_called_once()
    recipient, subject, plain_text, html = mock_sender.send.call_args.args
    assert recipient == "tech@example.com"
    assert subject == "Ajustement de temps du 01/06/2026 refusé"
    assert "locked by HR validation" in plain_text
    assert "locked by HR validation" in html
    receiver.complete_message.assert_called_once_with(msg)


@pytest.mark.asyncio
async def test_consumer_start_stop_disabled(mock_sender):
    consumer = NotificationMessageConsumer("", "", mock_sender)
    await consumer.start()
    assert consumer._running is False
    await consumer.stop()


@pytest.mark.asyncio
async def test_consumer_start_stop_enabled(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)

    mock_cred = AsyncMock()
    with patch(
        "src.infrastructure.messaging.notification_consumer.DefaultAzureCredential",
        return_value=mock_cred,
    ):
        with patch.object(consumer, "_receive_message", new_callable=AsyncMock) as mock_recv:

            async def stop_loop(*args):
                consumer._running = False

            mock_recv.side_effect = stop_loop

            await consumer.start()
            assert consumer._running is True
            await asyncio.sleep(0.01)
            await consumer.stop()
            assert consumer._running is False


@pytest.mark.asyncio
async def test_consumer_stop_cancels_task(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)

    mock_cred = AsyncMock()
    with patch(
        "src.infrastructure.messaging.notification_consumer.DefaultAzureCredential",
        return_value=mock_cred,
    ):
        with patch.object(consumer, "_receive_message", new_callable=AsyncMock) as mock_recv:

            async def slow_receive(*args):
                await asyncio.sleep(10)

            mock_recv.side_effect = slow_receive

            await consumer.start()
            assert consumer._task is not None
            assert not consumer._task.done()
            await consumer.stop()
            assert consumer._task.cancelled() or consumer._task.done()


@pytest.mark.asyncio
async def test_process_message_success(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [json.dumps(VALID_PAYLOAD).encode("utf-8")]

    await consumer._process_message(msg, receiver)

    mock_sender.send.assert_called_once()
    recipient, subject, plain_text, html = mock_sender.send.call_args.args
    assert recipient == "manager@example.com"
    assert subject == "Weekly Inactivity Report"
    assert "tech1@example.com" in plain_text
    assert "tech2@example.com" in html
    receiver.complete_message.assert_called_once_with(msg)


@pytest.mark.asyncio
async def test_process_message_json_error(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [b"invalid_json"]

    await consumer._process_message(msg, receiver)
    mock_sender.send.assert_not_called()
    receiver.dead_letter_message.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_validation_error(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [b'{"recipient": "not-an-email"}']

    await consumer._process_message(msg, receiver)
    mock_sender.send.assert_not_called()
    receiver.dead_letter_message.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_runtime_error(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    mock_sender.send.side_effect = RuntimeError("ACS unavailable")
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [json.dumps(VALID_PAYLOAD).encode("utf-8")]

    await consumer._process_message(msg, receiver)
    receiver.abandon_message.assert_called_once()


@pytest.mark.asyncio
async def test_receive_message_success(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    consumer._running = True

    mock_msg = MagicMock()

    class AsyncIteratorMock:
        def __aiter__(self):
            return self

        async def __anext__(self):
            if consumer._running:
                return mock_msg
            raise StopAsyncIteration

    mock_receiver = AsyncIteratorMock()

    mock_receiver_cm = AsyncMock()
    mock_receiver_cm.__aenter__.return_value = mock_receiver

    mock_client = MagicMock()
    mock_client.get_queue_receiver.return_value = mock_receiver_cm

    mock_client_cm = AsyncMock()
    mock_client_cm.__aenter__.return_value = mock_client

    with (
        patch(
            "src.infrastructure.messaging.notification_consumer.ServiceBusClient",
            return_value=mock_client_cm,
        ),
        patch.object(consumer, "_process_message", new_callable=AsyncMock) as mock_process,
    ):

        def toggle_running(*args, **kwargs):
            consumer._running = False

        mock_process.side_effect = toggle_running

        await consumer._receive_message(MagicMock())
        mock_process.assert_called_once_with(mock_msg, mock_receiver)


@pytest.mark.asyncio
async def test_receive_message_break_on_stop(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    consumer._running = False

    mock_msg = MagicMock()

    class AsyncIteratorMock:
        def __aiter__(self):
            return self

        async def __anext__(self):
            return mock_msg

    mock_receiver = AsyncIteratorMock()

    mock_receiver_cm = AsyncMock()
    mock_receiver_cm.__aenter__.return_value = mock_receiver

    mock_client = MagicMock()
    mock_client.get_queue_receiver.return_value = mock_receiver_cm

    mock_client_cm = AsyncMock()
    mock_client_cm.__aenter__.return_value = mock_client

    with (
        patch(
            "src.infrastructure.messaging.notification_consumer.ServiceBusClient",
            return_value=mock_client_cm,
        ),
        patch.object(consumer, "_process_message", new_callable=AsyncMock) as mock_process,
    ):
        await consumer._receive_message(MagicMock())
        mock_process.assert_not_called()


@pytest.mark.asyncio
async def test_receive_message_servicebus_error(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)

    with (
        patch(
            "src.infrastructure.messaging.notification_consumer.ServiceBusClient"
        ) as mock_client_cls,
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep,
    ):
        mock_client_cls.side_effect = ServiceBusError("Test SB Error")

        await consumer._receive_message(MagicMock())
        mock_sleep.assert_called_once_with(5.0)


@pytest.mark.asyncio
async def test_receive_message_unexpected_error(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)

    with (
        patch(
            "src.infrastructure.messaging.notification_consumer.ServiceBusClient"
        ) as mock_client_cls,
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep,
    ):
        mock_client_cls.side_effect = Exception("Test Unexpected Error")

        await consumer._receive_message(MagicMock())
        mock_sleep.assert_called_once_with(5.0)


@pytest.mark.asyncio
async def test_consume_loop_cancellation(mock_sender):
    consumer = NotificationMessageConsumer("ns", "q", mock_sender)
    consumer._running = True

    with (
        patch(
            "src.infrastructure.messaging.notification_consumer.DefaultAzureCredential"
        ) as mock_cred_cls,
        patch.object(consumer, "_receive_message", new_callable=AsyncMock) as mock_recv,
    ):
        mock_cred = AsyncMock()
        mock_cred_cls.return_value = mock_cred
        mock_recv.side_effect = asyncio.CancelledError()

        await consumer._consume_loop()
        mock_cred.close.assert_called_once()

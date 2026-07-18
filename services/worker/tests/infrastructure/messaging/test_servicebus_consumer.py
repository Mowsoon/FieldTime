import json
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from azure.servicebus.exceptions import ServiceBusError
from src.infrastructure.messaging.servicebus_consumer import TimeEntryMessageConsumer

from src.domain.exceptions import ValidatedEventMutationError
from src.domain.models import TimeEntryCreate


@pytest.fixture
def mock_repo():
    return AsyncMock()


@pytest.mark.asyncio
async def test_consumer_start_stop_disabled(mock_repo):
    consumer = TimeEntryMessageConsumer("", "", mock_repo)
    await consumer.start()
    assert consumer._running is False
    await consumer.stop()


@pytest.mark.asyncio
async def test_consumer_start_stop_enabled(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)

    mock_cred = AsyncMock()
    with patch(
        "src.infrastructure.messaging.servicebus_consumer.DefaultAzureCredential",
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
async def test_consumer_stop_cancels_task(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)

    mock_cred = AsyncMock()
    with patch(
        "src.infrastructure.messaging.servicebus_consumer.DefaultAzureCredential",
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
async def test_process_message_success(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [
        b'{"email":"t@p.fr","event_type":"DEPART","timestamp":"2026-06-01T08:00:00Z","longitude":1.0,"latitude":2.0}'
    ]

    await consumer._process_message(msg, receiver)
    mock_repo.log_time_entry.assert_called_once()
    receiver.complete_message.assert_called_once_with(msg)


@pytest.mark.asyncio
async def test_process_message_json_error(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [b"invalid_json"]

    await consumer._process_message(msg, receiver)
    receiver.dead_letter_message.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_runtime_error(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
    mock_repo.log_time_entry.side_effect = Exception("DB error")
    receiver = AsyncMock()
    msg = MagicMock()
    msg.body = [
        b'{"email":"t@p.fr","event_type":"DEPART","timestamp":"2026-06-01T08:00:00Z","longitude":1.0,"latitude":2.0}'
    ]

    await consumer._process_message(msg, receiver)
    receiver.abandon_message.assert_called_once()


@pytest.mark.asyncio
async def test_receive_message_success(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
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
            "src.infrastructure.messaging.servicebus_consumer.ServiceBusClient",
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
async def test_receive_message_break_on_stop(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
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
            "src.infrastructure.messaging.servicebus_consumer.ServiceBusClient",
            return_value=mock_client_cm,
        ),
        patch.object(consumer, "_process_message", new_callable=AsyncMock) as mock_process,
    ):
        await consumer._receive_message(MagicMock())
        mock_process.assert_not_called()


@pytest.mark.asyncio
async def test_receive_message_servicebus_error(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)

    with (
        patch(
            "src.infrastructure.messaging.servicebus_consumer.ServiceBusClient"
        ) as mock_client_cls,
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep,
    ):
        mock_client_cls.side_effect = ServiceBusError("Test SB Error")

        await consumer._receive_message(MagicMock())
        mock_sleep.assert_called_once_with(5.0)


@pytest.mark.asyncio
async def test_receive_message_unexpected_error(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)

    with (
        patch(
            "src.infrastructure.messaging.servicebus_consumer.ServiceBusClient"
        ) as mock_client_cls,
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep,
    ):
        mock_client_cls.side_effect = Exception("Test Unexpected Error")

        await consumer._receive_message(MagicMock())
        mock_sleep.assert_called_once_with(5.0)


@pytest.mark.asyncio
async def test_process_message_adjustment(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
    receiver = AsyncMock()
    msg = MagicMock()
    payload = {
        "email": "tech@example.com",
        "is_incremental": True,
        "date": "2026-06-01",
        "interventions": [],
    }
    msg.body = [json.dumps(payload).encode("utf-8")]

    await consumer._process_message(msg, receiver)
    mock_repo.log_time_adjustment.assert_called_once()
    receiver.complete_message.assert_called_once_with(msg)


@pytest.mark.asyncio
async def test_process_message_home_departure_hour_routes_to_adjustment(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
    receiver = AsyncMock()
    msg = MagicMock()
    payload = {
        "email": "tech@example.com",
        "event_type": "DEPART_MAISON",
        "timestamp": "2026-06-01T06:30:00+00:00",
        "longitude": 2.35,
        "latitude": 48.85,
        "home_departure_hour": "2026-06-01T06:30:00+00:00",
        "interventions": [],
    }
    msg.body = [json.dumps(payload).encode("utf-8")]

    await consumer._process_message(msg, receiver)

    mock_repo.log_time_entry.assert_not_called()
    receiver.dead_letter_message.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_locked_day_completes_and_notifies(mock_repo):
    notification_sender = AsyncMock()
    consumer = TimeEntryMessageConsumer(
        "ns", "q", mock_repo, notification_sender=notification_sender
    )
    mock_repo.log_time_adjustment.side_effect = ValidatedEventMutationError(
        "Day 2026-06-01 locked by HR validation."
    )
    receiver = AsyncMock()
    msg = MagicMock()
    payload = {
        "email": "tech@example.com",
        "is_incremental": True,
        "date": "2026-06-01",
        "interventions": [],
    }
    msg.body = [json.dumps(payload).encode("utf-8")]

    await consumer._process_message(msg, receiver)

    receiver.complete_message.assert_called_once_with(msg)
    receiver.dead_letter_message.assert_not_called()

    notification_sender.send_messages.assert_called_once()
    sent = notification_sender.send_messages.call_args.args[0]
    rejection = json.loads(b"".join(sent.body).decode("utf-8"))
    assert rejection["recipient"] == "tech@example.com"
    assert rejection["date"] == "2026-06-01"
    assert "locked by HR validation" in rejection["reason"]


@pytest.mark.asyncio
async def test_process_message_locked_day_without_sender(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
    mock_repo.log_time_adjustment.side_effect = ValidatedEventMutationError("locked")
    receiver = AsyncMock()
    msg = MagicMock()
    payload = {
        "email": "tech@example.com",
        "is_incremental": True,
        "date": "2026-06-01",
        "interventions": [],
    }
    msg.body = [json.dumps(payload).encode("utf-8")]

    await consumer._process_message(msg, receiver)

    receiver.complete_message.assert_called_once_with(msg)
    receiver.dead_letter_message.assert_not_called()


@pytest.mark.asyncio
async def test_consume_loop_cancellation(mock_repo):
    consumer = TimeEntryMessageConsumer("ns", "q", mock_repo)
    consumer._running = True

    with (
        patch(
            "src.infrastructure.messaging.servicebus_consumer.DefaultAzureCredential"
        ) as mock_cred_cls,
        patch.object(consumer, "_receive_message", new_callable=AsyncMock) as mock_recv,
    ):
        mock_cred = AsyncMock()
        mock_cred_cls.return_value = mock_cred
        mock_recv.side_effect = asyncio.CancelledError()

        await consumer._consume_loop()
        mock_cred.close.assert_called_once()

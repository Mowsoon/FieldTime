import json
import logging
import asyncio
import datetime
from typing import Optional
from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import ServiceBusClient, ServiceBusReceiver, ServiceBusSender
from azure.servicebus.exceptions import ServiceBusError
from azure.identity.aio import DefaultAzureCredential
from pydantic import ValidationError
from src.domain.exceptions import ValidatedEventMutationError
from src.domain.models import (
    AdjustmentRejectedMessage,
    ManualTimeAdjustmentMessage,
    TimeEntryCreate,
)
from src.application.interfaces import TechRepository

logger = logging.getLogger(__name__)


class TimeEntryMessageConsumer:
    """ServiceBus consumer responsible for processing time entry messages."""

    def __init__(
        self,
        namespace: str,
        queue_name: str,
        repo: TechRepository,
        notification_sender: Optional[ServiceBusSender] = None,
    ):
        self._namespace = namespace
        self._queue_name = queue_name
        self._repo = repo
        self._notification_sender = notification_sender
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        if not self._namespace or not self._queue_name:
            logger.warning("ServiceBus connection details missing, Consumer disabled.")
            return
        self._running = True
        self._task = asyncio.create_task(self._consume_loop())
        logger.info("ServiceBus consumer started.")

    async def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("ServiceBus consumer stopped.")

    async def _consume_loop(self) -> None:
        credential = DefaultAzureCredential()
        try:
            while self._running:
                await self._receive_message(credential)
        except asyncio.CancelledError:
            pass
        finally:
            await credential.close()

    async def _receive_message(self, credential: DefaultAzureCredential) -> None:
        try:
            async with ServiceBusClient(self._namespace, credential=credential) as client:
                async with client.get_queue_receiver(self._queue_name) as receiver:
                    async for message in receiver:
                        if not self._running:
                            break
                        await self._process_message(message, receiver)
        except ServiceBusError as err:
            logger.error("ServiceBus connection error: %s", str(err))
            await asyncio.sleep(5.0)
        except Exception as err:
            logger.error("Unexpected error in consumer loop: %s", str(err))
            await asyncio.sleep(5.0)

    async def _process_message(self, msg, receiver: ServiceBusReceiver) -> None:
        try:
            body_bytes = b"".join(msg.body)
            payload = json.loads(body_bytes.decode("utf-8"))

            if "interventions" in payload and (
                "is_incremental" in payload or "home_departure_hour" in payload
            ):
                form = ManualTimeAdjustmentMessage(**payload)
                await self._repo.log_time_adjustment(form)
            else:
                pointage = TimeEntryCreate(**payload)
                await self._repo.log_time_entry(pointage)

            await receiver.complete_message(msg)
            logger.info("Successfully processed message %s", msg.message_id)

        except ValidatedEventMutationError as err:
            logger.warning("Business rule rejection for message %s: %s", msg.message_id, str(err))
            await self._publish_rejection(payload, str(err))
            await receiver.complete_message(msg)
        except (
            json.JSONDecodeError,
            ValidationError,
            TypeError,
            ValueError,
            KeyError,
            PermissionError,
        ) as err:
            logger.error(
                "Validation or business error for message %s: %s", msg.message_id, str(err)
            )
            await receiver.dead_letter_message(
                msg, reason="ProcessingError", error_description=str(err)
            )
        except Exception as err:
            logger.error("Runtime error processing message %s: %s", msg.message_id, str(err))
            await receiver.abandon_message(msg)

    async def _publish_rejection(self, payload: dict, reason: str) -> None:
        if not self._notification_sender:
            logger.warning("Notification sender not configured, rejection email skipped.")
            return

        rejection = AdjustmentRejectedMessage(
            recipient=payload["email"],
            date=payload["date"],
            reason=reason,
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
        sb_msg = ServiceBusMessage(rejection.model_dump_json().encode("utf-8"))
        await self._notification_sender.send_messages(sb_msg)
        logger.info("Rejection notification queued for %s", rejection.recipient)

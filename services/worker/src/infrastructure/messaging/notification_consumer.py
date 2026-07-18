import json
import logging
import asyncio
from typing import Optional
from azure.servicebus.aio import ServiceBusClient, ServiceBusReceiver
from azure.servicebus.exceptions import ServiceBusError
from azure.identity.aio import DefaultAzureCredential
from pydantic import ValidationError
from src.domain.models import AdjustmentRejectedMessage, InactivityReportMessage
from src.application.interfaces import EmailSender

logger = logging.getLogger(__name__)


def build_rejection_bodies(rejection: AdjustmentRejectedMessage) -> tuple[str, str]:
    """Builds the (plain_text, html) bodies for an adjustment rejection email."""
    date_str = rejection.date.strftime("%d/%m/%Y")
    occurred_str = rejection.occurred_at.strftime("%d/%m/%Y %H:%M")
    plain_text = (
        "Bonjour,\n\n"
        f"Votre ajustement de temps du {date_str} a été refusé :\n\n"
        f"{rejection.reason}\n\n"
        f"Rejet enregistré le {occurred_str} (UTC).\n"
    )

    html = (
        "<html><body>"
        "<p>Bonjour,</p>"
        f"<p>Votre ajustement de temps du {date_str} a été refusé :</p>"
        f"<p>{rejection.reason}</p>"
        f"<p>Rejet enregistré le {occurred_str} (UTC).</p>"
        "</body></html>"
    )
    return plain_text, html


def build_report_bodies(report: InactivityReportMessage) -> tuple[str, str]:
    """Builds the (plain_text, html) bodies for an inactivity report email."""
    tech_lines = "\n".join(f"- {email}" for email in report.inactive_technicians)
    plain_text = (
        "Bonjour,\n\n"
        "Les techniciens suivants n'ont remonté aucun pointage sur la période :\n\n"
        f"{tech_lines}\n\n"
        f"Rapport généré le {report.generated_at.strftime('%d/%m/%Y %H:%M')} (UTC).\n"
    )

    tech_items = "".join(f"<li>{email}</li>" for email in report.inactive_technicians)
    html = (
        "<html><body>"
        "<p>Bonjour,</p>"
        "<p>Les techniciens suivants n'ont remonté aucun pointage sur la période :</p>"
        f"<ul>{tech_items}</ul>"
        f"<p>Rapport généré le {report.generated_at.strftime('%d/%m/%Y %H:%M')} (UTC).</p>"
        "</body></html>"
    )
    return plain_text, html


class NotificationMessageConsumer:
    """ServiceBus consumer sending notification queue messages as emails via ACS."""

    def __init__(self, namespace: str, queue_name: str, email_sender: EmailSender):
        self._namespace = namespace
        self._queue_name = queue_name
        self._email_sender = email_sender
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        if not self._namespace or not self._queue_name:
            logger.warning("ServiceBus connection details missing, Notification consumer disabled.")
            return
        self._running = True
        self._task = asyncio.create_task(self._consume_loop())
        logger.info("Notification consumer started.")

    async def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Notification consumer stopped.")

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
            logger.error("Unexpected error in notification consumer loop: %s", str(err))
            await asyncio.sleep(5.0)

    async def _process_message(self, msg, receiver: ServiceBusReceiver) -> None:
        try:
            body_bytes = b"".join(msg.body)
            payload = json.loads(body_bytes.decode("utf-8"))

            if "inactive_technicians" in payload:
                report = InactivityReportMessage(**payload)
                plain_text, html = build_report_bodies(report)
                await self._email_sender.send(report.recipient, report.subject, plain_text, html)
            else:
                rejection = AdjustmentRejectedMessage(**payload)
                subject = f"Ajustement de temps du {rejection.date.strftime('%d/%m/%Y')} refusé"
                plain_text, html = build_rejection_bodies(rejection)
                await self._email_sender.send(rejection.recipient, subject, plain_text, html)

            await receiver.complete_message(msg)
            logger.info("Successfully processed notification %s", msg.message_id)

        except (json.JSONDecodeError, ValidationError, TypeError, KeyError) as err:
            logger.error("Invalid notification message %s: %s", msg.message_id, str(err))
            await receiver.dead_letter_message(
                msg, reason="ProcessingError", error_description=str(err)
            )
        except Exception as err:
            logger.error("Runtime error processing notification %s: %s", msg.message_id, str(err))
            await receiver.abandon_message(msg)

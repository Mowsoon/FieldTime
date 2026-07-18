import logging
from azure.communication.email.aio import EmailClient
from azure.core.credentials_async import AsyncTokenCredential
from src.application.interfaces import EmailSender

logger = logging.getLogger(__name__)


class ACSEmailClient(EmailSender):
    """Sends transactional emails through Azure Communication Services."""

    def __init__(self, endpoint: str, sender_address: str, credential: AsyncTokenCredential):
        self._sender_address = sender_address
        self._client = EmailClient(endpoint, credential)

    async def send(self, recipient: str, subject: str, plain_text: str, html: str) -> None:
        message = {
            "senderAddress": self._sender_address,
            "recipients": {"to": [{"address": recipient}]},
            "content": {
                "subject": subject,
                "plainText": plain_text,
                "html": html,
            },
        }

        poller = await self._client.begin_send(message)
        result = await poller.result()

        status = result.get("status") if isinstance(result, dict) else None
        if status != "Succeeded":
            raise RuntimeError(f"ACS email send failed with status: {status}")

        logger.info("Email sent to %s (operation %s)", recipient, result.get("id"))

    async def close(self) -> None:
        await self._client.close()

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.infrastructure.clients.acs_email_client import ACSEmailClient


@pytest.fixture
def mock_email_client():
    with patch("src.infrastructure.clients.acs_email_client.EmailClient") as mock_cls:
        instance = MagicMock()
        instance.begin_send = AsyncMock()
        instance.close = AsyncMock()
        mock_cls.return_value = instance
        yield instance


def make_client() -> ACSEmailClient:
    return ACSEmailClient("https://acs.test", "noreply@test.azurecomm.net", MagicMock())


@pytest.mark.asyncio
async def test_send_success(mock_email_client):
    poller = AsyncMock()
    poller.result.return_value = {"status": "Succeeded", "id": "op-123"}
    mock_email_client.begin_send.return_value = poller

    client = make_client()
    await client.send("manager@example.com", "Report", "plain body", "<p>html body</p>")

    message = mock_email_client.begin_send.call_args.args[0]
    assert message["senderAddress"] == "noreply@test.azurecomm.net"
    assert message["recipients"]["to"][0]["address"] == "manager@example.com"
    assert message["content"]["subject"] == "Report"
    assert message["content"]["plainText"] == "plain body"
    assert message["content"]["html"] == "<p>html body</p>"


@pytest.mark.asyncio
async def test_send_failed_status(mock_email_client):
    poller = AsyncMock()
    poller.result.return_value = {"status": "Failed", "id": "op-123"}
    mock_email_client.begin_send.return_value = poller

    client = make_client()
    with pytest.raises(RuntimeError, match="Failed"):
        await client.send("manager@example.com", "Report", "plain", "<p>html</p>")


@pytest.mark.asyncio
async def test_send_unexpected_result_type(mock_email_client):
    poller = AsyncMock()
    poller.result.return_value = None
    mock_email_client.begin_send.return_value = poller

    client = make_client()
    with pytest.raises(RuntimeError, match="None"):
        await client.send("manager@example.com", "Report", "plain", "<p>html</p>")


@pytest.mark.asyncio
async def test_close(mock_email_client):
    client = make_client()
    await client.close()
    mock_email_client.close.assert_called_once()

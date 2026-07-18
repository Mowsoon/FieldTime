import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from aiohttp import ClientSession
from src.infrastructure.clients.lucca_client import LuccaClient


@pytest.mark.asyncio
async def test_fetch_leaves_network_call():
    with patch.object(ClientSession, "get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json = AsyncMock(return_value={"items": []})
        mock_get.return_value.__aenter__.return_value = mock_resp

        client = LuccaClient(api_key="key", api_url="http://test")
        res = await client.fetch_leaves("2026-01-01", "2026-01-02")
        assert "items" in res


@pytest.mark.asyncio
async def test_fetch_leaves_with_email_adds_owner_filter():
    with patch.object(ClientSession, "get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json = AsyncMock(return_value={"items": []})
        mock_get.return_value.__aenter__.return_value = mock_resp

        client = LuccaClient(api_key="key", api_url="http://test")
        await client.fetch_leaves("2026-01-01", "2026-01-02", email="Tech@Example.com")

        _, kwargs = mock_get.call_args
        assert kwargs["params"]["owner.mail"] == "tech@example.com"

import pytest
from unittest.mock import patch
from src.infrastructure.clients.pme_client import PMEClient


class MockResponse:
    def __init__(self, data):
        self.data = data

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    def raise_for_status(self):
        pass

    async def json(self):
        return self.data


class MockSession:
    def __init__(self):
        self.post_calls = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    def post(self, *args, **kwargs):
        self.post_calls += 1
        if self.post_calls == 1:
            return MockResponse({"access_token": "mock-token-pme"})
        return MockResponse({"items": []})

    def get(self, *args, **kwargs):
        return MockResponse({"items": [{"key": 84}]})


class MockSessionNoResource:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    def post(self, *args, **kwargs):
        return MockResponse({"access_token": "mock-token"})

    def get(self, *args, **kwargs):
        return MockResponse({"items": []})


@pytest.mark.asyncio
async def test_fetch_events_lifecycle():
    client = PMEClient(api_key="k", service_key="s", api_url="http://pme")

    with patch("aiohttp.ClientSession", return_value=MockSession()):
        res = await client.fetch_events("2026-01-01", "2026-01-02", "tech@example.com")
        assert res == {"items": []}


@pytest.mark.asyncio
async def test_fetch_events_no_resource_returns_empty():
    client = PMEClient(api_key="k", service_key="s", api_url="http://pme")

    with patch("aiohttp.ClientSession", return_value=MockSessionNoResource()):
        res = await client.fetch_events("2026-01-01", "2026-01-02", "nobody@example.com")
        assert res == {"items": []}

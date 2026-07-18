import pytest
from unittest.mock import MagicMock
from aiohttp import web
from src.domain.models import AppHealth
from src.infrastructure.monitoring.health_server import HealthServer


@pytest.mark.asyncio
async def test_health_server_lifecycle():
    health_state = AppHealth()
    server = HealthServer(health_state=health_state, host="127.0.0.1", port=9005)
    await server.start()

    req = MagicMock(spec=web.Request)
    resp = await server.handle_health(req)
    assert resp.status == 200
    await server.stop()


@pytest.mark.asyncio
async def test_health_server_stop_without_start():
    server = HealthServer(health_state=AppHealth(), host="127.0.0.1", port=9006)
    await server.stop()
    assert server.runner is None

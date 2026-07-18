from aiohttp import web
from src.domain.models import AppHealth


class HealthServer:
    """Server responsible for exposing the health of the application via HTTP."""

    def __init__(self, health_state: AppHealth, host: str, port: int):
        self.health_state = health_state
        self.host = host
        self.port = port
        self.runner = None

    async def start(self) -> None:
        app = web.Application()
        app.router.add_get("/health", self.handle_health)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, self.host, self.port)
        await site.start()

    async def handle_health(self, request: web.Request) -> web.Response:
        return web.json_response({"status": self.health_state.status})

    async def stop(self) -> None:
        if self.runner:
            await self.runner.cleanup()

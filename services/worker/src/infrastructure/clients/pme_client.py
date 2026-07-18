import logging
import aiohttp

logger = logging.getLogger(__name__)


class PMEClient:
    """Infrastructure client responsible for interacting with the PlanningPME API."""

    def __init__(self, api_key: str, service_key: str, api_url: str):
        self.api_key = api_key
        self.service_key = service_key
        self.base_url = api_url

    async def _get_auth_token(self, session: aiohttp.ClientSession) -> str:
        endpoint = f"{self.base_url}/token"
        headers = {"X-APPKEY": self.api_key}
        data = {
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": self.service_key,
        }
        async with session.post(endpoint, headers=headers, data=data) as response:
            response.raise_for_status()
            token_data = await response.json()
            return token_data.get("access_token", "")

    async def _get_resource_id(
        self, session: aiohttp.ClientSession, token: str, email: str
    ) -> int | None:
        endpoint = f"{self.base_url}/api/resource"
        params = {
            "search": email,
            "lookup": "email",
            "pageSize": "1",
            "jsonWritingType": "Normal",
        }
        headers = {"X-APPKEY": self.api_key, "Authorization": f"Bearer {token}"}
        async with session.get(endpoint, headers=headers, params=params) as response:
            response.raise_for_status()
            data = await response.json()
            items = data.get("items", [])
            return items[0].get("key") if items else None

    async def fetch_events(self, start_date: str, end_date: str, email: str) -> dict:
        async with aiohttp.ClientSession() as session:
            token = await self._get_auth_token(session)
            resource_id = await self._get_resource_id(session, token, email)

            if not resource_id:
                logger.warning("No resource found for email %s", email)
                return {"items": []}

            endpoint = f"{self.base_url}/api/do/list"
            params = {"jsonWritingType": "Data", "withFields": "true"}
            headers = {
                "X-APPKEY": self.api_key,
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            }
            body = {
                "dateFrom": f"{start_date}T00:00:00",
                "dateTo": f"{end_date}T23:59:59",
                "resources": [resource_id],
            }
            logger.info("Requesting PlanningPME data mapping.")
            async with session.post(
                endpoint, headers=headers, params=params, json=body
            ) as response:
                response.raise_for_status()
                return await response.json()

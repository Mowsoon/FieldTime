import logging
import aiohttp

logger = logging.getLogger(__name__)


class LuccaClient:
    """Infrastructure client responsible for interacting with the Lucca API."""

    def __init__(self, api_key: str, api_url: str):
        self.base_url = api_url
        self.headers = {
            "Authorization": f"lucca application={api_key}",
            "Accept": "application/json",
        }

    async def fetch_leaves(self, start_date: str, end_date: str, email: str | None = None) -> dict:
        endpoint = f"{self.base_url}/leavePeriods"
        params = {
            "startsOn": f"between,{start_date},{end_date}",
            "fields": "id,"
            "ownerId,"
            "owner[name,mail],"
            "startsOn,"
            "endsOn,"
            "leaves["
            "date,"
            "isAm,"
            "isActive,"
            "cancellationDate,"
            "leaveAccount[name]"
            "]",
        }
        if email:
            params["owner.mail"] = email.lower()

        logger.info("Requesting Lucca leave periods: %s to %s", start_date, end_date)
        async with aiohttp.ClientSession(headers=self.headers) as session:
            async with session.get(endpoint, params=params) as response:
                response.raise_for_status()
                return await response.json()

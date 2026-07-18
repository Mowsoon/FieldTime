from azure.core.credentials_async import AsyncTokenCredential

AZURE_POSTGRES_SCOPE = "https://ossrdbms-aad.database.windows.net/.default"


class EntraTokenProvider:
    """Issues Entra ID access tokens used as PostgreSQL passwords.

    asyncpg invokes ``get_token`` for every new connection of the pool,
    so expired tokens are transparently replaced on reconnection while
    the underlying credential caches valid tokens between calls.
    """

    def __init__(self, credential: AsyncTokenCredential) -> None:
        self._credential = credential

    async def get_token(self) -> str:
        access_token = await self._credential.get_token(AZURE_POSTGRES_SCOPE)
        return access_token.token

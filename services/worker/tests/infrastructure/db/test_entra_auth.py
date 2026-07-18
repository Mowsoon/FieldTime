from unittest.mock import AsyncMock, MagicMock

import pytest

from src.infrastructure.db.entra_auth import AZURE_POSTGRES_SCOPE, EntraTokenProvider


@pytest.mark.asyncio
async def test_get_token_returns_credential_access_token() -> None:
    credential = AsyncMock()
    credential.get_token.return_value = MagicMock(token="entra-jwt")

    provider = EntraTokenProvider(credential=credential)

    assert await provider.get_token() == "entra-jwt"
    credential.get_token.assert_awaited_once_with(AZURE_POSTGRES_SCOPE)

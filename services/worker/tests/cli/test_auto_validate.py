from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.cli.auto_validate import run_auto_validation


def _make_pool(conn: AsyncMock) -> MagicMock:
    acquire_ctx = MagicMock()
    acquire_ctx.__aenter__ = AsyncMock(return_value=conn)
    acquire_ctx.__aexit__ = AsyncMock(return_value=False)

    pool = MagicMock()
    pool.acquire.return_value = acquire_ctx
    pool.close = AsyncMock()
    return pool


@pytest.mark.asyncio
@patch("src.cli.auto_validate.asyncpg.create_pool", new_callable=AsyncMock)
@patch("src.cli.auto_validate.DefaultAzureCredential")
async def test_run_auto_validation_success(mock_credential_cls, mock_create_pool) -> None:
    mock_credential = AsyncMock()
    mock_credential_cls.return_value = mock_credential

    conn = AsyncMock()
    conn.fetch.return_value = [{"id": 1}, {"id": 2}]
    pool = _make_pool(conn)
    mock_create_pool.return_value = pool

    await run_auto_validation()

    assert callable(mock_create_pool.call_args.kwargs["password"])
    conn.fetch.assert_awaited_once()
    pool.close.assert_awaited_once()
    mock_credential.close.assert_awaited_once()


@pytest.mark.asyncio
@patch("src.cli.auto_validate.asyncpg.create_pool", new_callable=AsyncMock)
@patch("src.cli.auto_validate.DefaultAzureCredential")
async def test_run_auto_validation_pool_failure(mock_credential_cls, mock_create_pool) -> None:
    mock_credential = AsyncMock()
    mock_credential_cls.return_value = mock_credential
    mock_create_pool.return_value = None

    with pytest.raises(RuntimeError):
        await run_auto_validation()

    mock_credential.close.assert_awaited_once()


@pytest.mark.asyncio
@patch("src.cli.auto_validate.asyncpg.create_pool", new_callable=AsyncMock)
@patch("src.cli.auto_validate.DefaultAzureCredential")
async def test_run_auto_validation_query_error(mock_credential_cls, mock_create_pool) -> None:
    mock_credential = AsyncMock()
    mock_credential_cls.return_value = mock_credential

    conn = AsyncMock()
    conn.fetch.side_effect = ValueError("boom")
    pool = _make_pool(conn)
    mock_create_pool.return_value = pool

    with pytest.raises(ValueError):
        await run_auto_validation()

    pool.close.assert_awaited_once()
    mock_credential.close.assert_awaited_once()

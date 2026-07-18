import base64
import json

import pytest
from unittest.mock import AsyncMock, MagicMock
from aiohttp import web

from src.infrastructure.auth.swa_auth import (
    PRINCIPAL_HEADER,
    extract_roles,
    required_role,
    swa_auth_middleware,
)


def encode_principal(roles):
    principal = {"identityProvider": "aad", "userId": "u1", "userRoles": roles}
    return base64.b64encode(json.dumps(principal).encode()).decode()


def make_request(path, headers=None):
    req = MagicMock(spec=web.Request)
    req.path = path
    req.headers = headers or {}
    return req


def make_handler():
    return AsyncMock(return_value=web.Response(status=200))


def test_required_role_tech_routes():
    assert required_role("/api/v1/tech/field/state") == "authenticated"
    assert required_role("/api/v1/tech/auth") == "authenticated"


def test_required_role_hr_planning():
    assert required_role("/api/v1/hr/planning") == "authenticated"


def test_required_role_rh_routes():
    assert required_role("/api/v1/hr/technicians") == "fieldtime_rh"
    assert required_role("/api/v1/shared/database-purge") == "fieldtime_rh"
    assert required_role("/api/v1/docs") == "fieldtime_rh"


def test_required_role_non_api_path():
    assert required_role("/health") is None


def test_extract_roles_valid_header():
    req = make_request(
        "/api/v1/hr/planning", {PRINCIPAL_HEADER: encode_principal(["authenticated"])}
    )
    assert extract_roles(req) == ["authenticated"]


def test_extract_roles_missing_header():
    assert extract_roles(make_request("/api/v1/hr/planning")) is None


def test_extract_roles_invalid_base64():
    req = make_request("/api/v1/hr/planning", {PRINCIPAL_HEADER: "not-base64!!"})
    assert extract_roles(req) is None


def test_extract_roles_invalid_json():
    raw = base64.b64encode(b"not json").decode()
    req = make_request("/api/v1/hr/planning", {PRINCIPAL_HEADER: raw})
    assert extract_roles(req) is None


def test_extract_roles_non_list_roles():
    raw = base64.b64encode(json.dumps({"userRoles": "admin"}).encode()).decode()
    req = make_request("/api/v1/hr/planning", {PRINCIPAL_HEADER: raw})
    assert extract_roles(req) is None


@pytest.mark.asyncio
async def test_middleware_rejects_missing_principal():
    handler = make_handler()
    res = await swa_auth_middleware(make_request("/api/v1/hr/technicians"), handler)
    assert res.status == 401
    handler.assert_not_called()


@pytest.mark.asyncio
async def test_middleware_rejects_insufficient_role():
    req = make_request(
        "/api/v1/hr/technicians",
        {PRINCIPAL_HEADER: encode_principal(["anonymous", "authenticated"])},
    )
    handler = make_handler()
    res = await swa_auth_middleware(req, handler)
    assert res.status == 403
    handler.assert_not_called()


@pytest.mark.asyncio
async def test_middleware_allows_rh_role():
    req = make_request(
        "/api/v1/hr/technicians",
        {PRINCIPAL_HEADER: encode_principal(["authenticated", "fieldtime_rh"])},
    )
    handler = make_handler()
    res = await swa_auth_middleware(req, handler)
    assert res.status == 200
    handler.assert_called_once()


@pytest.mark.asyncio
async def test_middleware_allows_authenticated_on_tech_routes():
    req = make_request(
        "/api/v1/tech/field/state",
        {PRINCIPAL_HEADER: encode_principal(["anonymous", "authenticated"])},
    )
    handler = make_handler()
    res = await swa_auth_middleware(req, handler)
    assert res.status == 200
    handler.assert_called_once()


@pytest.mark.asyncio
async def test_middleware_skips_non_api_paths():
    handler = make_handler()
    res = await swa_auth_middleware(make_request("/health"), handler)
    assert res.status == 200
    handler.assert_called_once()

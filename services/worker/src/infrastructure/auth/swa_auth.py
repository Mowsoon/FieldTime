import base64
import binascii
import json
import logging
from typing import Awaitable, Callable

from aiohttp import web

logger = logging.getLogger(__name__)

Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]

PRINCIPAL_HEADER = "X-MS-CLIENT-PRINCIPAL"

# Miroir des règles de rôles de staticwebapp.config.json : la règle la plus
# spécifique d'abord, toute route /api/* non listée exige le rôle RH.
ROUTE_ROLES: list[tuple[str, str]] = [
    ("/api/v1/tech/", "authenticated"),
    ("/api/v1/hr/planning", "authenticated"),
    ("/api/", "fieldtime_rh"),
]


def required_role(path: str) -> str | None:
    for prefix, role in ROUTE_ROLES:
        if path == prefix.rstrip("/") or path.startswith(prefix):
            return role
    return None


def extract_roles(request: web.Request) -> list[str] | None:
    """Decode the client principal forwarded by the Static Web App proxy.

    Returns the user's roles, or None when the header is absent or malformed.
    """
    raw = request.headers.get(PRINCIPAL_HEADER)
    if not raw:
        return None
    try:
        principal = json.loads(base64.b64decode(raw, validate=True))
        roles = principal.get("userRoles", [])
    except (binascii.Error, json.JSONDecodeError, UnicodeDecodeError, AttributeError):
        logger.warning("Rejected request with malformed %s header", PRINCIPAL_HEADER)
        return None
    if not isinstance(roles, list) or not all(isinstance(r, str) for r in roles):
        return None
    return roles


@web.middleware
async def swa_auth_middleware(request: web.Request, handler: Handler) -> web.StreamResponse:
    role = required_role(request.path)
    if role is None:
        return await handler(request)

    roles = extract_roles(request)
    if roles is None:
        return web.json_response({"error": "Unauthorized"}, status=401)
    if role not in roles:
        return web.json_response({"error": "Forbidden"}, status=403)

    return await handler(request)

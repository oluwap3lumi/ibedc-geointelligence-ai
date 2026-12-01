"""Development session authentication and API role dependencies."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from time import time
from typing import Annotated, Literal, Protocol, cast

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, SecretStr

from app.core.config import Settings
from app.core.request_limits import PeerLimit

Role = Literal["viewer", "analyst", "admin"]
COOKIE = "ibedc_auth"
EXPORT_ROLES = frozenset({"analyst", "admin"})


@dataclass(frozen=True)
class Identity:
    """A verified role bound to one authentication session."""

    role: Role
    session_id: str


class IdentityProvider(Protocol):
    """Resolve an identity from a verified credential."""

    def authenticate(self, credential: str) -> Identity | None:
        """Return the verified identity when the credential is current."""
        ...


class DevSessions:
    """Issue short-lived signed cookies for explicitly configured local test users."""

    def __init__(self, settings: Settings) -> None:
        configured = {
            "viewer": settings.auth_dev_viewer_password,
            "analyst": settings.auth_dev_analyst_password,
            "admin": settings.auth_dev_admin_password,
        }
        key = settings.auth_signing_key
        if key is None or len(key.get_secret_value().encode()) < 32:
            raise ValueError("Dev authentication requires a signing key of at least 32 bytes")
        self.key = key.get_secret_value().encode()
        self.passwords = {
            role: value.get_secret_value().encode()
            for role, value in configured.items()
            if value is not None and value.get_secret_value()
        }
        if (
            not self.passwords
            or any(not 16 <= len(value) <= 256 for value in self.passwords.values())
            or len(set(self.passwords.values())) != len(self.passwords)
            or self.key in self.passwords.values()
        ):
            raise ValueError("Configure distinct dev passwords of 16 to 256 bytes")
        self.ttl = settings.auth_session_seconds

    def _sign(self, value: str) -> str:
        return hmac.new(self.key, value.encode(), hashlib.sha256).hexdigest()

    def issue(self, role: Role, password: SecretStr) -> str | None:
        """Sign a session after checking the configured account credential."""
        candidate = password.get_secret_value().encode()
        expected = self.passwords.get(role)
        if expected is None or len(candidate) > 256 or not hmac.compare_digest(expected, candidate):
            return None
        payload = f"{role}.{int(time()) + self.ttl}.{secrets.token_hex(16)}"
        return f"{payload}.{self._sign(payload)}"

    def authenticate(self, credential: str) -> Identity | None:
        """Check signature, expiry and role before trusting session claims."""
        if len(credential) > 128 or not credential.isascii():
            return None
        payload, _, signature = credential.rpartition(".")
        if not hmac.compare_digest(self._sign(payload), signature):
            return None
        role, expires, session_id = payload.split(".")
        if int(expires) <= time() or role not in self.passwords:
            return None
        return Identity(cast(Role, role), session_id)


class DevLogin(BaseModel):
    """One of the three configurable local test accounts."""

    username: Role
    password: SecretStr


class SessionInfo(BaseModel):
    """The active role, without the signed credential."""

    role: Role


def authenticate(request: Request) -> Identity:
    """Require a verified session for application data routes."""
    provider: IdentityProvider | None = request.app.state.identity_provider
    if provider is None:
        if request.app.state.synthetic_auth:
            synthetic_identity = Identity("admin", "synthetic")
            request.state.audit_identity = synthetic_identity
            return synthetic_identity
        raise HTTPException(503, "Authentication is unavailable")
    identity = provider.authenticate(request.cookies.get(COOKIE, ""))
    if identity is None:
        raise HTTPException(401, "Sign in to continue")
    request.state.audit_identity = identity
    return identity


Authenticated = Annotated[Identity, Depends(authenticate)]


def require_analyst(identity: Authenticated) -> None:
    """Require analyst or administrator access."""
    if identity.role not in EXPORT_ROLES:
        raise HTTPException(403, "Analyst access is required")


def require_admin(identity: Authenticated) -> None:
    """Require administrator access."""
    if identity.role != "admin":
        raise HTTPException(403, "Administrator access is required")


def create_auth_router(settings: Settings, provider: DevSessions | None) -> APIRouter:
    """Expose account status and local-only sign-in."""
    router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
    login_limit = PeerLimit(settings.auth_login_requests_per_minute, "Sign-in limit reached")

    @router.post("/login", response_model=SessionInfo)
    async def login(body: DevLogin, request: Request, response: Response) -> SessionInfo:
        if provider is None:
            raise HTTPException(404, "Development sign-in is unavailable")
        origin = request.headers.get("origin")
        if origin and origin not in settings.cors_origins:
            raise HTTPException(403, "Origin is not allowed")
        login_limit.check(request)
        credential = provider.issue(body.username, body.password)
        if credential is None:
            raise HTTPException(401, "Invalid sign-in credentials")
        request.state.audit_identity = provider.authenticate(credential)
        response.headers["Cache-Control"] = "no-store"
        response.set_cookie(
            COOKIE,
            credential,
            max_age=provider.ttl,
            path="/api/v1",
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="strict",
        )
        return SessionInfo(role=body.username)

    @router.get("/session", response_model=SessionInfo)
    async def session(identity: Authenticated, response: Response) -> SessionInfo:
        response.headers["Cache-Control"] = "no-store"
        return SessionInfo(role=identity.role)

    return router

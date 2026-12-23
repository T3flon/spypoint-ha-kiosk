"""Minimal async client for the (unofficial) SpyPoint cloud API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout
from yarl import URL

API_BASE = "https://restapi.spypoint.com/api/v3"
TIMEOUT = ClientTimeout(total=30)


class SpypointError(Exception):
    """SpyPoint could not be reached or gave an unexpected answer."""


class SpypointAuthError(SpypointError):
    """SpyPoint rejected the username or password."""


@dataclass(frozen=True, slots=True)
class Camera:
    """A trail camera."""

    id: str
    name: str
    model: str | None = None


@dataclass(frozen=True, slots=True)
class Photo:
    """A photo. The URL is signed and expires, so keep it out of the repr."""

    id: str
    taken: datetime
    url: str = field(repr=False)


class SpypointClient:
    """Log in to SpyPoint and fetch cameras and photos."""

    def __init__(self, session: ClientSession, username: str, password: str) -> None:
        """Initialize the client."""
        self._session = session
        self._username = username
        self._password = password
        self._token: str | None = None

    async def async_login(self) -> None:
        """Log in and remember the access token."""
        self._token = None
        status, body = await self._send(
            "POST",
            "/user/login",
            {"username": self._username, "password": self._password},
        )
        if status == HTTPStatus.UNAUTHORIZED:
            raise SpypointAuthError("Invalid username or password")
        if status != HTTPStatus.OK or not isinstance(body, dict):
            raise SpypointError(f"Login failed with HTTP status {status}")
        if not (token := body.get("token")):
            raise SpypointError("Login response contained no token")
        self._token = token

    async def async_get_cameras(self) -> list[Camera]:
        """Return the cameras of the account."""
        body = await self._request("GET", "/camera/all")
        if not isinstance(body, list):
            raise SpypointError("Unexpected camera list")
        return [_parse_camera(item) for item in body if item.get("id")]

    async def async_get_photos(self, camera_id: str, limit: int) -> list[Photo]:
        """Return the newest photos of a camera, newest first."""
        body = await self._request(
            "POST",
            "/photo/all",
            {
                "camera": [camera_id],
                "dateEnd": "2100-01-01T00:00:00.000Z",
                "favorite": False,
                "hd": False,
                "limit": limit,
                "tag": [],
            },
        )
        if not isinstance(body, dict):
            raise SpypointError("Unexpected photo list")
        photos = [
            photo for item in body.get("photos") or [] if (photo := _parse_photo(item))
        ]
        photos.sort(key=lambda photo: photo.taken, reverse=True)
        return photos[:limit]

    async def async_download(self, photo: Photo) -> bytes:
        """Download a photo.

        The access token is deliberately not sent: the file is on a different
        host and the URL already carries its own signature. That signature
        breaks if the URL is re-encoded, hence encoded=True.
        """
        try:
            async with self._session.get(
                URL(photo.url, encoded=True), timeout=TIMEOUT
            ) as response:
                if response.status != HTTPStatus.OK:
                    raise SpypointError(
                        f"Photo download failed with HTTP status {response.status}"
                    )
                content = await response.read()
        except (ClientError, TimeoutError) as err:
            # Not str(err): it may contain the signed URL.
            raise SpypointError(
                f"Photo download failed: {type(err).__name__}"
            ) from None
        if not content:
            raise SpypointError("Photo download was empty")
        return content

    async def _request(
        self, method: str, path: str, json: dict[str, Any] | None = None
    ) -> Any:
        """Send an authenticated request; log in again once if the token expired."""
        fresh_login = self._token is None
        if fresh_login:
            await self.async_login()
        status, body = await self._send(method, path, json)
        if status == HTTPStatus.UNAUTHORIZED and not fresh_login:
            await self.async_login()
            status, body = await self._send(method, path, json)
        if status != HTTPStatus.OK:
            raise SpypointError(f"Request to {path} failed with HTTP status {status}")
        return body

    async def _send(
        self, method: str, path: str, json: dict[str, Any] | None = None
    ) -> tuple[int, Any]:
        """Send one request and return its status and, if successful, its JSON."""
        headers = {"Accept": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        try:
            async with self._session.request(
                method, f"{API_BASE}{path}", json=json, headers=headers, timeout=TIMEOUT
            ) as response:
                if response.status != HTTPStatus.OK:
                    return response.status, None
                return response.status, await response.json()
        except (ClientError, TimeoutError, ValueError) as err:
            raise SpypointError(
                f"Request to {path} failed: {type(err).__name__}"
            ) from err


def _parse_camera(item: dict[str, Any]) -> Camera:
    name = (item.get("config") or {}).get("name")
    model = (item.get("status") or {}).get("model")
    return Camera(
        id=item["id"], name=name or f"SpyPoint {item['id'][-4:]}", model=model
    )


def _parse_photo(item: dict[str, Any]) -> Photo | None:
    """Parse a photo; return None if it has no usable date or image."""
    large = item.get("large") or {}
    host, path = large.get("host"), large.get("path")
    if not (item.get("id") and host and path):
        return None
    try:
        taken = datetime.fromisoformat(item["date"])
    except (KeyError, TypeError, ValueError):
        return None
    if taken.tzinfo is None:
        taken = taken.replace(tzinfo=UTC)
    return Photo(id=item["id"], taken=taken, url=f"https://{host}/{path}")

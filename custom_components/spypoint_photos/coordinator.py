"""Fetch new photos from SpyPoint at a regular interval."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_SCAN_INTERVAL, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Camera, SpypointAuthError, SpypointClient, SpypointError
from .const import (
    CONF_PHOTO_COUNT,
    DEFAULT_PHOTO_COUNT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LOGGER,
)

type SpypointConfigEntry = ConfigEntry[SpypointCoordinator]


@dataclass(frozen=True, slots=True)
class LoadedPhoto:
    """A photo together with its downloaded image."""

    id: str
    taken: datetime
    image: bytes


@dataclass(frozen=True, slots=True)
class CameraPhotos:
    """A camera and its newest photos, newest first."""

    camera: Camera
    photos: list[LoadedPhoto]


class SpypointCoordinator(DataUpdateCoordinator[dict[str, CameraPhotos]]):
    """Keep the newest photos of every camera in memory."""

    config_entry: SpypointConfigEntry

    def __init__(self, hass: HomeAssistant, entry: SpypointConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                minutes=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.photo_count: int = int(
            entry.options.get(CONF_PHOTO_COUNT, DEFAULT_PHOTO_COUNT)
        )
        self.client = SpypointClient(
            async_get_clientsession(hass),
            entry.data[CONF_USERNAME],
            entry.data[CONF_PASSWORD],
        )

    async def _async_update_data(self) -> dict[str, CameraPhotos]:
        """Fetch the photo lists and download photos not seen before."""
        try:
            return {
                camera.id: await self._async_get_camera_photos(camera)
                for camera in await self.client.async_get_cameras()
            }
        except SpypointAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except SpypointError as err:
            raise UpdateFailed(str(err)) from err

    async def _async_get_camera_photos(self, camera: Camera) -> CameraPhotos:
        known: dict[str, LoadedPhoto] = {}
        if self.data and (previous := self.data.get(camera.id)):
            known = {photo.id: photo for photo in previous.photos}

        photos: list[LoadedPhoto] = []
        for photo in await self.client.async_get_photos(camera.id, self.photo_count):
            if (loaded := known.get(photo.id)) is None:
                try:
                    image = await self.client.async_download(photo)
                except SpypointError as err:
                    # Skip it for now; the next update tries again.
                    LOGGER.warning(
                        "Could not load a photo of camera %s: %s", camera.name, err
                    )
                    continue
                loaded = LoadedPhoto(photo.id, photo.taken, image)
            photos.append(loaded)
        return CameraPhotos(camera, photos)

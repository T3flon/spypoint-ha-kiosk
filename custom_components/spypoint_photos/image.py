"""Image entities with the newest photos of each camera."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Camera
from .const import DOMAIN
from .coordinator import LoadedPhoto, SpypointConfigEntry, SpypointCoordinator

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpypointConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the photo slots, also for cameras that are added later."""
    coordinator = entry.runtime_data
    _remove_surplus_slots(hass, entry, coordinator.photo_count)
    known: set[str] = set()

    @callback
    def add_new_cameras() -> None:
        new = coordinator.data.keys() - known
        known.update(new)
        async_add_entities(
            SpypointPhoto(hass, coordinator, coordinator.data[camera_id].camera, slot)
            for camera_id in new
            for slot in range(1, coordinator.photo_count + 1)
        )

    add_new_cameras()
    entry.async_on_unload(coordinator.async_add_listener(add_new_cameras))


def _remove_surplus_slots(
    hass: HomeAssistant, entry: SpypointConfigEntry, count: int
) -> None:
    """Remove entities left over after the number of photos was reduced."""
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if int(entity.unique_id.rpartition("_")[2]) > count:
            registry.async_remove(entity.entity_id)


class SpypointPhoto(CoordinatorEntity[SpypointCoordinator], ImageEntity):
    """The n-th newest photo of a camera; slot 1 is the newest."""

    _attr_has_entity_name = True

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: SpypointCoordinator,
        camera: Camera,
        slot: int,
    ) -> None:
        """Initialize the photo slot."""
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, hass)
        self._camera_id = camera.id
        self._slot = slot
        self._photo: LoadedPhoto | None = None
        self._attr_unique_id = f"{camera.id}_photo_{slot}"
        self._attr_translation_key = "latest_photo" if slot == 1 else "photo"
        self._attr_translation_placeholders = {"number": str(slot)}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, camera.id)},
            manufacturer="SpyPoint",
            model=camera.model,
            name=camera.name,
        )
        self._update_photo()

    @property
    def available(self) -> bool:
        """Keep showing the last photo while SpyPoint cannot be reached.

        This also lets automations tell a new photo from a recovered connection.
        """
        return self._photo is not None or super().available

    async def async_image(self) -> bytes | None:
        """Return the photo."""
        return self._photo.image if self._photo else None

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_photo()
        super()._handle_coordinator_update()

    def _update_photo(self) -> None:
        data = self.coordinator.data.get(self._camera_id)
        photos = data.photos if data else []
        self._photo = photos[self._slot - 1] if len(photos) >= self._slot else None
        self._attr_image_last_updated = self._photo.taken if self._photo else None

"""Test the photo entities."""

import pytest
from homeassistant.components.image import async_get_image
from homeassistant.setup import async_setup_component

from .conftest import photo

LATEST = "image.wald_latest_photo"


@pytest.fixture
async def coordinator(hass, cloud, entry):
    """Set up the integration."""
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data


async def _content(hass, entity_id):
    return (await async_get_image(hass, entity_id)).content[2:]


async def _refresh(hass, coordinator):
    await coordinator.async_refresh()
    await hass.async_block_till_done()


async def test_newest_first(hass, coordinator, cloud):
    assert await _content(hass, LATEST) == b"p3"
    assert await _content(hass, "image.wald_photo_2") == b"p2"
    assert await _content(hass, "image.wald_photo_3") == b"p1"
    assert hass.states.get(LATEST).state == "2026-12-20T10:03:00+00:00"


async def test_download_keeps_signature_and_hides_token(coordinator, cloud):
    for _, url, _, headers in cloud.calls("s3.amazonaws.com"):
        assert "AK%2Fus" in str(url)
        assert not headers or "Authorization" not in headers


async def test_new_photo_moves_others(hass, coordinator, cloud):
    cloud.photos = [photo(4), photo(3), photo(2)]
    cloud.apply()
    await _refresh(hass, coordinator)
    assert await _content(hass, LATEST) == b"p4"
    assert await _content(hass, "image.wald_photo_2") == b"p3"
    # Known photos are not downloaded again.
    assert len(cloud.calls("s3.amazonaws.com")) == 1


async def test_outage_keeps_photos(hass, coordinator, cloud):
    cloud.api_status = 500
    cloud.apply()
    await _refresh(hass, coordinator)
    assert not coordinator.last_update_success
    assert await _content(hass, LATEST) == b"p3"
    assert hass.states.get(LATEST).state == "2026-12-20T10:03:00+00:00"


async def test_failed_download_is_retried(hass, coordinator, cloud, caplog):
    cloud.photos = [photo(4), photo(3), photo(2)]
    cloud.broken = {"p4"}
    cloud.apply()
    await _refresh(hass, coordinator)
    assert await _content(hass, LATEST) == b"p3"
    assert "X-Amz" not in caplog.text

    cloud.broken = set()
    cloud.apply()
    await _refresh(hass, coordinator)
    assert await _content(hass, LATEST) == b"p4"


async def test_expired_token(hass, coordinator, cloud):
    cloud.api_status = 401
    cloud.apply()
    await _refresh(hass, coordinator)
    assert len(cloud.calls("/user/login")) == 1
    cloud.api_status = 200
    cloud.apply()
    await _refresh(hass, coordinator)
    assert coordinator.last_update_success


async def test_camera_added_later(hass, coordinator, cloud):
    cloud.cameras.append({"id": "cam2", "config": {"name": "Wiese"}})
    cloud.apply()
    await _refresh(hass, coordinator)
    assert await _content(hass, "image.wiese_latest_photo") == b"p3"


async def test_camera_without_photos(hass, cloud, entry):
    cloud.photos = []
    cloud.apply()
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(LATEST).state == "unknown"


async def test_served_over_http(hass, coordinator, hass_client):
    assert await async_setup_component(hass, "http", {})
    client = await hass_client()
    response = await client.get(f"/api/image_proxy/{LATEST}")
    assert response.status == 200
    assert await response.read() == b"\xff\xd8p3"

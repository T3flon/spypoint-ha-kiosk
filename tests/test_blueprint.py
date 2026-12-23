"""Test the notification blueprint."""

import shutil
from pathlib import Path
from types import SimpleNamespace

import voluptuous as vol
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.template import render_complex
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockModule,
    mock_integration,
    mock_platform,
)

from .conftest import photo

NAME = "spypoint_photos/new_photo.yaml"
# Same fields as the device action of the real mobile_app integration.
ACTION_SCHEMA = cv.DEVICE_ACTION_BASE_SCHEMA.extend(
    {
        vol.Required("type"): "notify",
        vol.Required("message"): cv.template,
        vol.Optional("title"): cv.template,
        vol.Optional("data"): cv.template_complex,
    }
)
SOURCE = Path(__file__).parents[1] / "blueprints/automation" / NAME


async def test_notifies_only_for_newer_photos(hass, cloud, entry, tmp_path):
    hass.config.config_dir = str(tmp_path)
    target = tmp_path / "blueprints/automation" / NAME
    target.parent.mkdir(parents=True)
    shutil.copy(SOURCE, target)

    phone_entry = MockConfigEntry(domain="mobile_app")
    phone_entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=phone_entry.entry_id, identifiers={("mobile_app", "x")}
    )

    sent = []

    async def notify(hass, config, variables, context):
        sent.append(
            {
                key: render_complex(config[key], variables)
                for key in ("title", "message", "data")
            }
        )

    mock_integration(hass, MockModule("mobile_app"))
    mock_platform(
        hass,
        "mobile_app.device_action",
        SimpleNamespace(
            ACTION_SCHEMA=ACTION_SCHEMA, async_call_action_from_config=notify
        ),
    )

    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "use_blueprint": {
                    "path": NAME,
                    "input": {
                        "photo": ["image.wald_latest_photo"],
                        "phone": phone.id,
                    },
                }
            }
        },
    )
    await hass.async_block_till_done()
    assert hass.states.async_all("automation")[0].state == "on"

    async def refresh(*numbers):
        cloud.photos = [photo(number) for number in numbers]
        cloud.apply()
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert sent == []  # start

    await refresh(4, 3, 2)
    assert len(sent) == 1
    assert sent[0]["title"] == "Wald"
    assert sent[0]["data"] == {"image": "/api/image_proxy/image.wald_latest_photo"}

    await refresh(3, 2)  # latest photo deleted
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(sent) == 1

    await refresh()  # all deleted, then a first photo
    await refresh(5)
    assert len(sent) == 2

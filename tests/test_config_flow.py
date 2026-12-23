"""Test setting up the integration in the UI."""

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.spypoint_photos.const import DOMAIN

ACCOUNT = {"username": " Me@Example.com ", "password": "secret"}


async def _submit(hass, data=ACCOUNT):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(result["flow_id"], data)


async def test_only_account_needed(hass, cloud):
    result = await _submit(hass)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"username": "Me@Example.com", "password": "secret"}
    assert len(hass.states.async_all("image")) == 7


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ({"login_status": 401}, "invalid_auth"),
        ({"login_status": 500}, "cannot_connect"),
        ({"api_status": 500}, "cannot_connect"),
        ({"cameras": []}, "no_cameras"),
    ],
)
async def test_errors_can_be_corrected(hass, cloud, change, error):
    good = {key: getattr(cloud, key) for key in change}
    vars(cloud).update(change)
    cloud.apply()
    result = await _submit(hass)
    assert result["errors"] == {"base": error}

    vars(cloud).update(good)
    cloud.apply()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_account_only_once(hass, cloud, entry):
    result = await _submit(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_changed_password(hass, cloud, entry):
    cloud.login_status = 401
    cloud.apply()
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    (flow,) = hass.config_entries.flow.async_progress()
    assert flow["step_id"] == "reauth_confirm"

    cloud.login_status = 200
    cloud.apply()
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"password": "new"}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reauth_successful"
    assert entry.data["password"] == "new"
    assert hass.states.get("image.wald_latest_photo")


async def test_fewer_photos(hass, cloud, entry):
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(hass.states.async_all("image")) == 3

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"photo_count": 1, "scan_interval": 60}
    )
    await hass.async_block_till_done()
    assert hass.states.async_entity_ids("image") == ["image.wald_latest_photo"]
    assert entry.runtime_data.update_interval.total_seconds() == 3600

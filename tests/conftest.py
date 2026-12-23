"""Fake SpyPoint cloud for the tests."""

from __future__ import annotations

import pytest
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.spypoint_photos.api import API_BASE
from custom_components.spypoint_photos.const import DOMAIN

S3 = "https://s3.amazonaws.com/"


def photo(number: int) -> dict:
    """Return a photo as the API describes it; a higher number is newer."""
    return {
        "id": f"p{number}",
        "date": f"2026-12-20T10:{number:02}:00.000Z",
        "large": {
            "host": "s3.amazonaws.com",
            "path": f"bucket/PICT{number}.jpg?X-Amz-Credential=AK%2Fus&X-Amz-Signature=s",
        },
    }


class FakeCloud:
    """Answers of the SpyPoint cloud."""

    def __init__(self, mock) -> None:
        self.mock = mock
        self.cameras = [
            {"id": "cam1", "config": {"name": "Wald"}, "status": {"model": "FLEX"}}
        ]
        self.photos = [photo(1), photo(2), photo(3)]
        self.login_status = 200
        self.api_status = 200
        self.broken: set[str] = set()
        self.apply()

    def apply(self) -> None:
        """Register the current answers."""
        self.mock.clear_requests()
        self.mock.post(
            f"{API_BASE}/user/login", status=self.login_status, json={"token": "tok"}
        )
        self.mock.get(
            f"{API_BASE}/camera/all", status=self.api_status, json=self.cameras
        )
        self.mock.post(
            f"{API_BASE}/photo/all",
            status=self.api_status,
            json={"photos": self.photos},
        )
        for item in self.photos:
            self.mock.get(
                S3 + item["large"]["path"],
                status=403 if item["id"] in self.broken else 200,
                content=b"\xff\xd8" + item["id"].encode(),
            )

    def calls(self, text: str) -> list:
        """Return the calls whose URL contains the text."""
        return [call for call in self.mock.mock_calls if text in str(call[1])]


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations):
    """Load integrations from custom_components."""


@pytest.fixture
def cloud(aioclient_mock) -> FakeCloud:
    """Return the fake cloud."""
    return FakeCloud(aioclient_mock)


@pytest.fixture
def entry(hass) -> MockConfigEntry:
    """Return a config entry for the fake account."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="me@example.com",
        unique_id="me@example.com",
        data={CONF_USERNAME: "me@example.com", CONF_PASSWORD: "secret"},
        options={"photo_count": 3, "scan_interval": 30},
    )
    entry.add_to_hass(hass)
    return entry

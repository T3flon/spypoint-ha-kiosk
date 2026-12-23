"""Constants for the SpyPoint Photos integration."""

import logging

DOMAIN = "spypoint_photos"
LOGGER = logging.getLogger(__package__)

CONF_PHOTO_COUNT = "photo_count"

DEFAULT_PHOTO_COUNT = 7
MIN_PHOTO_COUNT = 1
MAX_PHOTO_COUNT = 20

# Minutes
DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 10
MAX_SCAN_INTERVAL = 1440

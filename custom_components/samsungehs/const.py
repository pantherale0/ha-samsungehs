"""Constants for samsungehs."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "samsungehs"

# Settings (FSVs, modes, flags) are not broadcast and rarely change, so they
# are polled far less often than live values. Minutes, set in the options.
CONF_SETTINGS_POLL_INTERVAL = "settings_poll_interval"
DEFAULT_SETTINGS_POLL_INTERVAL = 15
MIN_SETTINGS_POLL_INTERVAL = 1
MAX_SETTINGS_POLL_INTERVAL = 1440

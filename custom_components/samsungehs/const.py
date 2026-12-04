"""Constants for samsungehs."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "samsungehs"

# Control writes are confirmed by reading the value back from the unit.
WRITE_RETRIES = 1  # resends if the unit did not apply the value
WRITE_VERIFY_READS = 3  # read-backs per send
WRITE_VERIFY_DELAY = 1.0  # seconds before each read-back; the unit applies in 1-2 s

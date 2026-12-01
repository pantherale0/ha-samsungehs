"""Adds config flow for Samsung EHS."""

import re

import probatio as vol
from homeassistant import config_entries
from homeassistant.const import CONF_DEVICE
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_SETTINGS_POLL_INTERVAL,
    DEFAULT_SETTINGS_POLL_INTERVAL,
    DOMAIN,
    MAX_SETTINGS_POLL_INTERVAL,
    MIN_SETTINGS_POLL_INTERVAL,
)

MAIN_STEP_USER = vol.Schema(
    {
        vol.Required(
            CONF_DEVICE,
        ): selector.SerialPortSelector()
    },
)

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(
            CONF_SETTINGS_POLL_INTERVAL, default=DEFAULT_SETTINGS_POLL_INTERVAL
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=MIN_SETTINGS_POLL_INTERVAL,
                max=MAX_SETTINGS_POLL_INTERVAL,
                step=1,
                unit_of_measurement="min",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
    }
)

SUB_STEP_USER = vol.Schema(
    {
        vol.Required("address"): selector.TextSelector(),
    }
)

ADDRESS_SEPARATORS = re.compile(r"[\s.:-]")
ADDRESS_FORMAT = re.compile(r"[0-9A-F]{6}")


def normalize_address(address: str) -> str | None:
    """Return a NASA address as six upper-case hex digits, or None if invalid."""
    # Accept the dotted form shown by Samsung tools, e.g. 20.00.00.
    address = ADDRESS_SEPARATORS.sub("", address).upper()
    return address if ADDRESS_FORMAT.fullmatch(address) else None


class SamsungEhsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Samsung EHS."""

    VERSION = 2

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,  # noqa: ARG004
    ) -> config_entries.OptionsFlow:
        """Return the options flow."""
        return SamsungEhsOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: config_entries.ConfigEntry
    ) -> dict[str, type[config_entries.ConfigSubentryFlow]]:
        """Return the supported sub entry types for this config entry."""
        return {CONF_DEVICE: SamsungEhsDeviceSubentry}

    async def async_step_reconfigure(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle a flow reconfiguration."""
        if user_input is not None:
            await self.async_set_unique_id(unique_id=user_input[CONF_DEVICE])
            self._async_abort_entries_match({CONF_DEVICE: user_input[CONF_DEVICE]})
            return self.async_update_reload_and_abort(
                self._get_reconfigure_entry(),
                unique_id=user_input[CONF_DEVICE],
                data_updates={CONF_DEVICE: user_input[CONF_DEVICE]},
            )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                MAIN_STEP_USER,
                user_input or {},
            ),
        )

    async def async_step_user(
        self,
        user_input: dict | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Handle a flow initialized by the user."""
        _errors = {}
        if user_input is not None:
            await self.async_set_unique_id(unique_id=user_input[CONF_DEVICE])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input[CONF_DEVICE],
                data=user_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                MAIN_STEP_USER,
                user_input or {},
            ),
            errors=_errors,
        )


class SamsungEhsDeviceSubentry(config_entries.ConfigSubentryFlow):
    """Sub entry config flow for devices on the Samsung EHS protocol."""

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> config_entries.SubentryFlowResult:
        """Handle a flow initialized by the user."""
        _errors = {}
        if user_input is not None:
            address = normalize_address(user_input["address"])
            if address is not None:
                return self.async_create_entry(
                    title=address,
                    data={},
                    unique_id=address,
                )
            _errors["address"] = "invalid_address"

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                SUB_STEP_USER,
                user_input or {},
            ),
            errors=_errors,
        )


class SamsungEhsOptionsFlow(config_entries.OptionsFlow):
    """Options for Samsung EHS."""

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        """Set how often settings are read."""
        if user_input is not None:
            return self.async_create_entry(
                data={
                    CONF_SETTINGS_POLL_INTERVAL: int(
                        user_input[CONF_SETTINGS_POLL_INTERVAL]
                    )
                }
            )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA, self.config_entry.options
            ),
        )

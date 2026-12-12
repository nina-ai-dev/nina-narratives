"""The households' one config entry (Home Assistant's model: devices belong to the config entry that registered them),
made from configuration.yaml's homebench: on its first start, or by hand."""
from __future__ import annotations

from homeassistant import config_entries

from .const import DOMAIN


class HomeBenchFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_import(self, data=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title='HomeBench households', data={})

    async def async_step_user(self, user_input=None):
        return await self.async_step_import(user_input)

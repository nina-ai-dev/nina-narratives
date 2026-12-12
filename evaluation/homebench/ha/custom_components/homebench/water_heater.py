from . import keep_platform


async def async_setup_entry(hass, entry, async_add_entities):
    keep_platform(hass, 'water_heater')

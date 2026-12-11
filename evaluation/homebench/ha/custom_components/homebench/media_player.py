from . import keep_platform


async def async_setup_platform(hass, config, add_entities, discovery_info=None):
    keep_platform(hass, 'media_player')

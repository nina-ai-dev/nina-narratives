"""A HomeBench appliance as Home Assistant models one (its developer docs: core/integrations/device-registry,
core/entities, architecture/core/registries): a device in the device registry (its identifiers, name, manufacturer,
model, and its area), and its entities in the state machine, where its state lives. The entity that is the device's
main feature has no name of its own (it is the device's); a setting of it (an aroma diffuser's intensity) is an
entity named for that setting, of the config category."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, EntityCategory

from .const import DOMAIN
from .model import Device, model_of, name_of, spoken


def device_key(d: Device) -> str:
    return 'hb_%s_%s' % (d.room, d.kind)


class HBEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, d: Device, key: str = '', name: str | None = None, category: EntityCategory | None = None):
        self.d = d
        d.entities.append(self)
        self._attr_name = name                  # None: the device's main feature, named as the device
        self._attr_entity_category = category
        self._attr_unique_id = device_key(d) + (('_' + key) if key else '')
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, device_key(d))}, name=name_of(d),
                                            manufacturer='HomeBench', model=model_of(d), suggested_area=spoken(d.room))

    def done(self):
        self.d.changed()

from __future__ import annotations

from homeassistant.helpers.entity import Entity

from .model import Device, name_of


class HBEntity(Entity):
    _attr_should_poll = False

    def __init__(self, d: Device, suffix: str = '', key: str = ''):
        self.d = d
        d.entities.append(self)
        self._attr_name = name_of(d, suffix)
        self._attr_unique_id = 'hb_%s_%s%s' % (d.room, d.kind, ('_' + key) if key else '')

    @property
    def extra_state_attributes(self):
        return {'homebench': {'room': self.d.room, 'device': self.d.kind, **self.d.bench()}}

    def done(self):
        self.d.changed()

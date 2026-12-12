"""A HomeBench household's devices as records the entities share: HomeBench's own state and attributes, kept in its
own terms, so the household's final state is read back as the benchmark wrote it (homebench.state)."""
from __future__ import annotations

import copy


def num(v, default=0.0):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return default


class Device:
    """One device of a room: kind (HomeBench's device name), state, attributes {name: {value, lowest, highest, options}}."""

    def __init__(self, room: str, kind: str, raw: dict):
        self.room, self.kind = room, kind
        self.initial = {'state': raw.get('state'),
                        'attributes': {k.strip(): copy.deepcopy(v) for k, v in (raw.get('attributes') or {}).items()
                                       if isinstance(v, dict)}}
        self.reset()
        self.entities = []          # the HA entities showing it

    def reset(self):
        self.state = self.initial['state']
        self.attrs = copy.deepcopy(self.initial['attributes'])

    def has(self, name):
        return name in self.attrs

    def value(self, name, default=None):
        return self.attrs.get(name, {}).get('value', default)

    def options(self, name):
        return list(self.attrs.get(name, {}).get('options') or [])

    def bounds(self, name):
        a = self.attrs.get(name, {})
        return num(a.get('lowest'), 0), num(a.get('highest'), 100)

    def set(self, name, value):
        """A value set as HomeBench would: an option among its options, a number within its range (clamped)."""
        a = self.attrs.get(name)
        if a is None:
            return
        if 'options' in a:
            if value in a['options']:
                a['value'] = value
            return
        if 'lowest' in a or 'highest' in a:
            lo, hi = self.bounds(name)
            a['value'] = int(round(min(hi, max(lo, num(value, lo)))))
            return
        a['value'] = value

    def bench(self):
        return {'state': self.state, 'attributes': {k: {'value': v.get('value')} for k, v in self.attrs.items()}}

    def changed(self):
        for e in self.entities:
            if e.hass is not None:
                e.async_write_ha_state()


def spoken(room: str) -> str:
    return room.replace('_', ' ').strip().capitalize()


WORDS = {'air_conditioner': 'air conditioner', 'air_purifiers': 'air purifier', 'dehumidifiers': 'dehumidifier',
         'water_heater': 'water heater', 'garage_door': 'garage door', 'media_player': 'media player'}


def name_of(d: Device) -> str:
    """The device's name (its entities' names follow it: the main feature's is this, a setting's is this and its own)."""
    return '%s %s' % (spoken(d.room), WORDS.get(d.kind, d.kind.replace('_', ' ')))


# Each kind's device model (the device registry's model: what the device is, as its maker would say): what tells a
# purifier from a fan and a diffuser from a switch, where Home Assistant has no domain or device class for it.
MODELS = {'light': 'Light', 'air_conditioner': 'Air conditioner', 'heating': 'Heater', 'water_heater': 'Water heater',
          'fan': 'Fan', 'air_purifiers': 'Air purifier', 'humidifier': 'Humidifier', 'dehumidifiers': 'Dehumidifier',
          'curtain': 'Curtain', 'blinds': 'Blinds', 'garage_door': 'Garage door opener', 'media_player': 'Media player',
          'aromatherapy': 'Aroma diffuser', 'trash': 'Trash can'}


def model_of(d: Device) -> str:
    return MODELS.get(d.kind, d.kind.replace('_', ' ').capitalize())

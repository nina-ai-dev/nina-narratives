"""HomeBench households in Home Assistant (nina-narratives evaluation/homebench): a household's rooms as areas and
its devices as native entities of every kind the benchmark names, exposed to Assist (so to HA's MCP server), for a
Nina's run of the benchmark against a real Home Assistant. No real device is touched: these entities are records.

    homebench:            # configuration.yaml; households in <config>/homebench/homes.jsonl (HomeBench's home_status)

Home Assistant's own model (its developer docs: core/integrations/device-registry, core/entities,
architecture/core/registries): one config entry (made from configuration.yaml), each appliance a device in the device
registry (identifiers, name, manufacturer, model) placed in its room's area, its entities in the state machine (where
its state lives) inheriting the device's area.

A household may name its floors ({"floors": {"Ground": ["living_room", …]}} beside home_status: HomeBench's own
households have none): each a floor in the floor registry, its rooms' areas on it.

Services: homebench.load {home_id} (a new household: its areas and entities made anew; the same one: its states
reset), homebench.state (the household as HomeBench writes it: {room: {device: {state, attributes}}}),
homebench.clear (none left)."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er, floor_registry as fr
from homeassistant.components.homeassistant.exposed_entities import async_expose_entity

from .model import Device, spoken

from .const import DOMAIN
PLATFORMS = ['light', 'climate', 'water_heater', 'fan', 'humidifier', 'cover', 'media_player', 'switch', 'number',
             'sensor', 'button']
_LOG = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    data = hass.data[DOMAIN] = {'platforms': {}, 'devices': [], 'entities': [], 'home': None, 'entry': None}
    if DOMAIN in config and not hass.config_entries.async_entries(DOMAIN):
        hass.async_create_task(hass.config_entries.flow.async_init(DOMAIN, context={'source': SOURCE_IMPORT}, data={}))
    store = Path(hass.config.path(DOMAIN))

    def read(home_id):
        with open(store / 'homes.jsonl') as f:
            for line in f:
                if line.strip():
                    h = json.loads(line)
                    if int(h['home_id']) == home_id:
                        return h
        raise vol.Invalid('no household %s in %s' % (home_id, store / 'homes.jsonl'))

    def ours_file():
        return store / 'areas.json'

    async def clear():
        for e in data['entities']:
            await e.async_remove(force_remove=True)
        data['entities'], data['devices'], data['home'] = [], [], None
        ents = er.async_get(hass)
        for entry in [x for x in ents.entities.values() if x.platform == DOMAIN]:
            ents.async_remove(entry.entity_id)
        devs = dr.async_get(hass)
        for e in hass.config_entries.async_entries(DOMAIN):
            for dev in dr.async_entries_for_config_entry(devs, e.entry_id):
                devs.async_remove_device(dev.id)
        areas = ar.async_get(hass)
        ours = await hass.async_add_executor_job(lambda: json.loads(ours_file().read_text()) if ours_file().exists() else {})
        if isinstance(ours, list):          # the file of before the floors
            ours = {'areas': ours}
        for aid in ours.get('areas') or []:
            if areas.async_get_area(aid):
                areas.async_delete(aid)
        floors = fr.async_get(hass)
        for fid in ours.get('floors') or []:
            if floors.async_get_floor(fid):
                floors.async_delete(fid)
        await hass.async_add_executor_job(ours_file().write_text, '{}')

    async def load(call: ServiceCall):
        home_id = int(call.data['home_id'])
        if data['home'] == home_id:
            for d in data['devices']:
                d.reset()
                d.changed()
            return
        for _ in range(100):
            if len(data['platforms']) == len(PLATFORMS):
                break
            await asyncio.sleep(0.1)
        home = await hass.async_add_executor_job(read, home_id)
        status = home['home_status']
        await clear()
        from . import kinds
        areas, registry, made, ours = ar.async_get(hass), dr.async_get(hass), [], {'areas': [], 'floors': []}
        floors, floor_of = fr.async_get(hass), {}
        for level, (fname, rooms) in enumerate((home.get('floors') or {}).items()):
            floor = floors.async_get_floor_by_name(fname)
            if floor is None:
                floor = floors.async_create(fname, level=level)
                ours['floors'].append(floor.floor_id)
            floor_of.update({r: floor.floor_id for r in rooms})
        for room, devs in status.items():
            name = spoken(room)
            area = areas.async_get_area_by_name(name)
            if area is None:
                area = areas.async_create(name)
                ours['areas'].append(area.id)
            if room in floor_of:
                areas.async_update(area.id, floor_id=floor_of[room])
            for kind, raw in devs.items():
                if not isinstance(raw, dict) or 'state' not in raw:
                    continue
                d = Device(room, kind, raw)
                es = kinds.entities(d)
                if not es:
                    continue
                data['devices'].append(d)
                made += [(area.id, p, e) for p, e in es]
        await hass.async_add_executor_job(ours_file().write_text, json.dumps(ours))
        for p in PLATFORMS:
            batch = [e for _, q, e in made if q == p]
            if batch:
                await data['platforms'][p].async_add_entities(batch)
        from .entity import device_key
        placed = set()
        for area_id, _, e in made:
            key = device_key(e.d)
            if key not in placed:       # the device in its room; its entities in the device's area (none of their own)
                dev = registry.async_get_device(identifiers={(DOMAIN, key)})
                if dev is not None:
                    registry.async_update_device(dev.id, area_id=area_id)
                    placed.add(key)
            if e.entity_id:
                async_expose_entity(hass, 'conversation', e.entity_id, True)
        data['entities'] = [e for _, _, e in made]
        data['home'] = home_id
        _LOG.info('homebench: household %s, %d devices, %d entities', home_id, len(data['devices']), len(made))

    async def state(call: ServiceCall):
        out = {}
        for d in data['devices']:
            out.setdefault(d.room, {})[d.kind] = d.bench()
        return {'home_id': data['home'], 'home_status': out}

    async def clear_call(call: ServiceCall):
        await clear()

    hass.services.async_register(DOMAIN, 'load', load, schema=vol.Schema({vol.Required('home_id'): vol.Coerce(int)}))
    hass.services.async_register(DOMAIN, 'state', state, supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, 'clear', clear_call)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data[DOMAIN]['entry'] = entry.entry_id
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data[DOMAIN]['platforms'] = {}
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


def keep_platform(hass: HomeAssistant, name: str):
    from homeassistant.helpers import entity_platform
    hass.data[DOMAIN]['platforms'][name] = entity_platform.async_get_current_platform()

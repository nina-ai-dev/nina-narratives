"""The five-room apartment as Home Assistant's registries list it (sitl/real/home5/apartment.json): the input of
Nina's home discovery (the user, 2026-11-29: discover the apartment's topology and devices from Home Assistant and
map them on the rules' fixed slots). Invented, as a real install looks: areas with aliases, devices in areas, their
entities (named by the device, some overriding the area), and the noise a real one has: a disabled lamp, a hidden
light group, diagnostic and update entities, a phone with no area, the sun and the weather.

    python sitl/real/home5/make_apartment.py      write apartment.json beside this file
"""
import json
from pathlib import Path

FLOORS = [{"floor_id": "flat", "name": "Flat", "level": 0, "aliases": [], "icon": None}]
AREAS = [  # area_id, name, aliases
    ("living_room", "Living room", ["lounge"]),
    ("bedroom", "Bedroom", ["master bedroom"]),
    ("kids_room", "Kids' room", ["nursery"]),
    ("guest_room", "Guest room", []),
    ("office", "Office", ["study"]),
    ("kitchen", "Kitchen", []),
    ("bathroom", "Bathroom", []),
    ("hallway", "Hallway", ["hall", "entrance"]),
]
# device: id, area, name, manufacturer, model, [(entity_id, original_name, state, attributes, extra registry fields)]
DEVICES = [
    ("d_lr_ceiling", "living_room", "Living room ceiling", "Signify", "Hue White Ambiance",
     [("light.living_room_ceiling", None, "off", {"supported_color_modes": ["color_temp"]}, {})]),
    ("d_lr_floor", "living_room", "Floor lamp", "IKEA", "TRADFRI bulb",
     [("light.floor_lamp", None, "off", {"supported_color_modes": ["brightness"]}, {})]),
    ("d_lr_tv", "living_room", "LG TV", "LG", "OLED55",
     [("media_player.lg_tv", None, "off", {"device_class": "tv"}, {})]),
    ("d_lr_vent", "living_room", "Living room recuperator", "Vents", "TwinFresh Expert",
     [("fan.living_room_recuperator_supply_fan", "Supply fan", "off", {"preset_modes": ["normal", "night", "boost"]}, {}),
      ("fan.living_room_recuperator_extract_fan", "Extract fan", "off", {"preset_modes": ["normal", "night", "boost"]}, {}),
      ("switch.living_room_recuperator_heater", "Heater", "off", {}, {}),
      ("switch.living_room_recuperator_winter", "Winter", "off", {}, {}),
      ("sensor.living_room_recuperator_filter", "Filter life", "87", {"unit_of_measurement": "%"}, {"entity_category": "diagnostic"})]),
    ("d_lr_climate", "living_room", "Living room thermometer", "Xiaomi", "LYWSD03MMC",
     [("sensor.living_room_temperature", "Temperature", "21.4", {"device_class": "temperature", "unit_of_measurement": "°C"}, {}),
      ("sensor.living_room_humidity", "Humidity", "44", {"device_class": "humidity", "unit_of_measurement": "%"}, {}),
      ("sensor.living_room_thermometer_battery", "Battery", "71", {"device_class": "battery", "unit_of_measurement": "%"}, {"entity_category": "diagnostic"})]),
    ("d_lr_radar", "living_room", "Living room presence", "Aqara", "FP2",
     [("binary_sensor.living_room_presence", "Presence", "off", {"device_class": "occupancy"}, {})]),
    ("d_br_ceiling", "bedroom", "Bedroom ceiling", "Signify", "Hue White",
     [("light.bedroom_ceiling", None, "off", {"supported_color_modes": ["brightness"]}, {})]),
    ("d_br_bedside", "bedroom", "Bedside lamp", "Signify", "Hue Go",
     [("light.bedside_lamp", None, "off", {"supported_color_modes": ["xy"]}, {})]),
    ("d_br_tv", "bedroom", "Bedroom TV", "Xiaomi", "Mi TV",
     [("media_player.bedroom_tv", None, "off", {"device_class": "tv"}, {})]),
    ("d_br_vent", "bedroom", "Bedroom recuperator", "Vents", "TwinFresh Expert",
     [("fan.bedroom_recuperator_supply_fan", "Supply fan", "off", {"preset_modes": ["normal", "night", "boost"]}, {}),
      ("fan.bedroom_recuperator_extract_fan", "Extract fan", "off", {"preset_modes": ["normal", "night", "boost"]}, {}),
      ("switch.bedroom_recuperator_heater", "Heater", "off", {}, {}),
      ("switch.bedroom_recuperator_winter", "Winter", "off", {}, {})]),
    ("d_br_climate", "bedroom", "Bedroom thermometer", "Xiaomi", "LYWSD03MMC",
     [("sensor.bedroom_temperature", "Temperature", "20.1", {"device_class": "temperature", "unit_of_measurement": "°C"}, {}),
      ("sensor.bedroom_humidity", "Humidity", "48", {"device_class": "humidity", "unit_of_measurement": "%"}, {})]),
    ("d_kr_ceiling", "kids_room", "Kids' room ceiling", "IKEA", "TRADFRI bulb",
     [("light.kids_room_ceiling", None, "off", {"supported_color_modes": ["brightness"]}, {})]),
    ("d_kr_night", "kids_room", "Night light", "IKEA", "TRADFRI bulb",
     [("light.night_light", None, "off", {"supported_color_modes": ["brightness"]}, {})]),
    ("d_kr_climate", "kids_room", "Kids' room thermometer", "Xiaomi", "LYWSD03MMC",
     [("sensor.kids_room_temperature", "Temperature", "22.0", {"device_class": "temperature", "unit_of_measurement": "°C"}, {})]),
    ("d_gr_ceiling", "guest_room", "Guest room ceiling", "IKEA", "TRADFRI bulb",
     [("light.guest_room_ceiling", None, "off", {"supported_color_modes": ["brightness"]}, {})]),
    ("d_of_desk", "office", "Desk lamp", "Yeelight", "LED Screen Light Bar",
     [("light.desk_lamp", None, "off", {"supported_color_modes": ["color_temp"]}, {})]),
    ("d_ki_ceiling", "kitchen", "Kitchen ceiling", "Signify", "Hue White",
     [("light.kitchen_ceiling", None, "off", {"supported_color_modes": ["brightness"]}, {}),
      # a second light of the device, placed by its entity in the hallway (the entity's area overrides the device's)
      ("light.kitchen_ceiling_2", "Hall spot", "off", {"supported_color_modes": ["brightness"]}, {"area_id": "hallway"})]),
    ("d_ki_counter", "kitchen", "Counter strip", "Govee", "H6159",
     [("light.counter_strip", None, "off", {"supported_color_modes": ["rgb"]}, {})]),
    ("d_ki_echo", "kitchen", "Kitchen Echo Dot", "Amazon", "Echo Dot (5th Gen)",
     [("media_player.kitchen_echo_dot", None, "idle", {}, {}),
      ("sensor.kitchen_echo_dot_temperature", "Temperature", "22.6", {"device_class": "temperature", "unit_of_measurement": "°C"}, {}),
      ("binary_sensor.kitchen_echo_dot_motion", "Motion", "off", {"device_class": "motion"}, {})]),
    ("d_ba_mirror", "bathroom", "Mirror light", "Shelly", "Plus 1",
     [("light.mirror_light", None, "off", {"supported_color_modes": ["onoff"]}, {})]),
    ("d_ba_fan", "bathroom", "Bathroom extractor", "Shelly", "Plus 1",
     [("fan.bathroom_extractor", None, "off", {}, {})]),
    ("d_ha_light", "hallway", "Hallway light", "Shelly", "Dimmer 2",
     [("light.hallway", None, "off", {"supported_color_modes": ["brightness"]}, {}),
      ("binary_sensor.hallway_motion", "Motion", "off", {"device_class": "motion"}, {})]),
    # the noise: a disabled lamp, a phone with no area, an update entity, the router
    ("d_old_lamp", "living_room", "Old lamp", "Tuya", "Smart bulb",
     [("light.old_lamp", None, "unavailable", {}, {"disabled_by": "user"})]),
    ("d_phone", None, "Pixel 9", "Google", "Pixel 9",
     [("sensor.pixel_9_battery_level", "Battery level", "64", {"device_class": "battery", "unit_of_measurement": "%"}, {}),
      ("device_tracker.pixel_9", None, "home", {"source_type": "router"}, {})]),
    ("d_router", None, "Router", "TP-Link", "Archer AX55",
     [("update.router_firmware", "Firmware", "off", {}, {"entity_category": "config"}),
      ("switch.router_guest_wifi", "Guest Wi-Fi", "off", {}, {"entity_category": "config"})]),
]
# entities with no device: a hidden group of every light, the sun, the weather, the person, an automation
LOOSE = [
    ("light.all_lights", "All lights", "off", {"entity_id": []}, {"hidden_by": "user", "platform": "group"}),
    ("sun.sun", "Sun", "above_horizon", {}, {"platform": "sun"}),
    ("weather.forecast_home", "Forecast Home", "cloudy", {"temperature": 7.0}, {"platform": "met"}),
    ("person.resident", "Resident", "home", {}, {"platform": "person"}),
    ("automation.hallway_night_light", "Hallway night light", "on", {}, {"platform": "automation"}),
]


def build():
    areas = [{"aliases": al, "area_id": a, "floor_id": "flat", "icon": None, "labels": [], "name": n, "picture": None}
             for a, n, al in AREAS]
    devices, entities, states = [], [], []
    n = 0

    def entity(eid, dev, original, extra, plat):
        nonlocal n
        n += 1
        e = {"area_id": None, "categories": {}, "config_entry_id": "ce_" + plat, "device_id": dev, "disabled_by": None,
             "entity_category": None, "entity_id": eid, "has_entity_name": dev is not None, "hidden_by": None,
             "icon": None, "id": "e%03d" % n, "labels": [], "name": None, "options": {}, "original_name": original,
             "platform": plat, "translation_key": None, "unique_id": "u%03d" % n}
        e.update({k: v for k, v in extra.items() if k != "platform"})
        return e

    for did, area, name, man, model, ents in DEVICES:
        plat = man.lower().split()[0]
        devices.append({"area_id": area, "config_entries": ["ce_" + plat], "connections": [], "disabled_by": None,
                        "entry_type": None, "id": did, "identifiers": [[plat, did]], "labels": [], "manufacturer": man,
                        "model": model, "name": name, "name_by_user": None, "via_device_id": None})
        for eid, original, state, attrs, extra in ents:
            entities.append(entity(eid, did, original, extra, plat))
            if extra.get("disabled_by"):
                continue   # a disabled entity has no state
            friendly = name + (" " + original if original else "")
            states.append({"entity_id": eid, "state": state, "attributes": {"friendly_name": friendly, **attrs}})
    for eid, name, state, attrs, extra in LOOSE:
        entities.append(entity(eid, None, name, extra, extra.get("platform", "")))
        states.append({"entity_id": eid, "state": state, "attributes": {"friendly_name": name, **attrs}})
    return {"_doc": __doc__.strip().splitlines()[0], "registry": {"floors": FLOORS, "areas": areas, "devices": devices,
            "entities": entities}, "states": states}


if __name__ == "__main__":
    out = Path(__file__).with_name("apartment.json")
    out.write_text(json.dumps(build(), indent=1, ensure_ascii=False) + "\n")
    a = build()["registry"]
    print("wrote", out, "areas", len(a["areas"]), "devices", len(a["devices"]), "entities", len(a["entities"]))

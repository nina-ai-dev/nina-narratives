"""Each HomeBench device kind as Home Assistant's native entities. What HA can say of a device (its domain's features)
is set from the device's own attributes; what it cannot (a fan's swing directions) stays in the record only."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.components.cover import CoverDeviceClass, CoverEntity, CoverEntityFeature
from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.components.humidifier import HumidifierDeviceClass, HumidifierEntity, HumidifierEntityFeature
from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_RGB_COLOR, ColorMode, LightEntity
from homeassistant.components.media_player import MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState
from homeassistant.components.number import NumberEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.components.water_heater import WaterHeaterEntity, WaterHeaterEntityFeature
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.util.percentage import ordered_list_item_to_percentage, percentage_to_ordered_list_item

from .entity import HBEntity
from .model import Device, num

HVAC_OK = {'cool', 'heat', 'fan_only', 'dry', 'auto', 'heat_cool'}


def frac(d: Device, name: str) -> float:
    lo, hi = d.bounds(name)
    return 0.0 if hi <= lo else (num(d.value(name), lo) - lo) / (hi - lo)


def put(d: Device, name: str, f: float):
    lo, hi = d.bounds(name)
    d.set(name, lo + f * (hi - lo))


class HBLight(HBEntity, LightEntity):
    def __init__(self, d):
        super().__init__(d)
        mode = ColorMode.RGB if d.has('color') else ColorMode.BRIGHTNESS if d.has('brightness') else ColorMode.ONOFF
        self._attr_supported_color_modes, self._attr_color_mode = {mode}, mode

    @property
    def is_on(self):
        return self.d.state == 'on'

    @property
    def brightness(self):
        if self.d.has('brightness'):
            return round(255 * frac(self.d, 'brightness'))
        return 255 if self.is_on else None

    @property
    def rgb_color(self):
        v = self.d.value('color')
        return tuple(int(x) for x in v) if isinstance(v, list) and len(v) == 3 else None

    async def async_turn_on(self, **kw):
        self.d.state = 'on'
        if ATTR_BRIGHTNESS in kw:
            put(self.d, 'brightness', kw[ATTR_BRIGHTNESS] / 255)
        if ATTR_RGB_COLOR in kw and self.d.has('color'):
            self.d.attrs['color']['value'] = list(kw[ATTR_RGB_COLOR])
        self.done()

    async def async_turn_off(self, **kw):
        self.d.state = 'off'
        self.done()


class HBClimate(HBEntity, ClimateEntity):
    _attr_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(self, d):
        super().__init__(d)
        opts = d.options('mode')
        # what the device is, as Home Assistant tells it: an air conditioner can cool, a heater heats and cannot
        # (nina-ha-plugin's ha_device tells cooling from heating by these modes)
        self.modes = [m for m in opts if m in HVAC_OK]
        if d.kind == 'heating':
            self.modes = ['heat'] + [m for m in self.modes if m not in ('heat', 'cool', 'heat_cool')]
        elif 'cool' not in self.modes:
            self.modes = ['cool'] + self.modes
        self._attr_hvac_modes = [HVACMode.OFF] + [HVACMode(m) for m in self.modes]
        self.presets = [m for m in opts if m not in HVAC_OK]
        f = ClimateEntityFeature.TURN_ON | ClimateEntityFeature.TURN_OFF
        if d.has('temperature'):
            f |= ClimateEntityFeature.TARGET_TEMPERATURE
            self._attr_min_temp, self._attr_max_temp = d.bounds('temperature')
            self._attr_target_temperature_step = 1
        if d.has('fan_speed'):
            f |= ClimateEntityFeature.FAN_MODE
            self._attr_fan_modes = d.options('fan_speed')
        if d.has('swing'):
            f |= ClimateEntityFeature.SWING_MODE
            self._attr_swing_modes = d.options('swing')
        if self.presets:
            f |= ClimateEntityFeature.PRESET_MODE
            self._attr_preset_modes = self.presets
        self._attr_supported_features = f

    @property
    def hvac_mode(self):
        if self.d.state != 'on':
            return HVACMode.OFF
        m = self.d.value('mode')
        return HVACMode(m) if m in self.modes else HVACMode(self.modes[0])

    @property
    def target_temperature(self):
        return num(self.d.value('temperature')) if self.d.has('temperature') else None

    @property
    def fan_mode(self):
        return self.d.value('fan_speed')

    @property
    def swing_mode(self):
        return self.d.value('swing')

    @property
    def preset_mode(self):
        m = self.d.value('mode')
        return m if m in self.presets else None

    async def async_set_hvac_mode(self, hvac_mode):
        if hvac_mode == HVACMode.OFF:
            self.d.state = 'off'
        else:
            self.d.state = 'on'
            self.d.set('mode', hvac_mode.value)
        self.done()

    async def async_turn_on(self):
        self.d.state = 'on'
        self.done()

    async def async_turn_off(self):
        self.d.state = 'off'
        self.done()

    async def async_set_temperature(self, **kw):
        if ATTR_TEMPERATURE in kw:
            self.d.set('temperature', kw[ATTR_TEMPERATURE])
        if kw.get('hvac_mode') is not None:
            await self.async_set_hvac_mode(kw['hvac_mode'])
        self.done()

    async def async_set_fan_mode(self, fan_mode):
        self.d.set('fan_speed', fan_mode)
        self.done()

    async def async_set_swing_mode(self, swing_mode):
        self.d.set('swing', swing_mode)
        self.done()

    async def async_set_preset_mode(self, preset_mode):
        self.d.set('mode', preset_mode)
        self.done()


class HBWaterHeater(HBEntity, WaterHeaterEntity):
    _attr_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(self, d):
        super().__init__(d)
        f = WaterHeaterEntityFeature.ON_OFF
        if d.has('temperature'):
            f |= WaterHeaterEntityFeature.TARGET_TEMPERATURE
            self._attr_min_temp, self._attr_max_temp = d.bounds('temperature')
        if d.options('mode'):
            f |= WaterHeaterEntityFeature.OPERATION_MODE
            self._attr_operation_list = d.options('mode') + ['off']
        self._attr_supported_features = f

    @property
    def current_operation(self):
        return (self.d.value('mode') or 'on') if self.d.state == 'on' else 'off'

    @property
    def state(self):
        return self.current_operation

    @property
    def target_temperature(self):
        return num(self.d.value('temperature')) if self.d.has('temperature') else None

    async def async_turn_on(self, **kw):
        self.d.state = 'on'
        self.done()

    async def async_turn_off(self, **kw):
        self.d.state = 'off'
        self.done()

    async def async_set_operation_mode(self, operation_mode):
        if operation_mode == 'off':
            self.d.state = 'off'
        else:
            self.d.state = 'on'
            self.d.set('mode', operation_mode)
        self.done()

    async def async_set_temperature(self, **kw):
        if ATTR_TEMPERATURE in kw:
            self.d.set('temperature', kw[ATTR_TEMPERATURE])
        self.done()


class HBFan(HBEntity, FanEntity):
    def __init__(self, d):
        super().__init__(d)
        self.sp = 'speed' if d.has('speed') else 'fan_speed' if d.has('fan_speed') else None
        self.speeds = [o for o in d.options(self.sp) if o != 'auto'] if self.sp else []
        self.presets = d.options('mode') + (['auto'] if self.sp and 'auto' in d.options(self.sp) and 'auto' not in d.options('mode') else [])
        f = FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
        if self.speeds:
            f |= FanEntityFeature.SET_SPEED
            self._attr_speed_count = len(self.speeds)
        if self.presets:
            f |= FanEntityFeature.PRESET_MODE
            self._attr_preset_modes = self.presets
        self._attr_supported_features = f

    @property
    def is_on(self):
        return self.d.state == 'on'

    @property
    def percentage(self):
        v = self.d.value(self.sp) if self.sp else None
        return ordered_list_item_to_percentage(self.speeds, v) if v in self.speeds else None

    @property
    def preset_mode(self):
        m = self.d.value('mode')
        if m in self.presets:
            return m
        return 'auto' if self.sp and self.d.value(self.sp) == 'auto' and 'auto' in self.presets else None

    async def async_turn_on(self, percentage=None, preset_mode=None, **kw):
        self.d.state = 'on'
        if percentage is not None:
            await self.async_set_percentage(percentage)
        if preset_mode is not None:
            await self.async_set_preset_mode(preset_mode)
        self.done()

    async def async_turn_off(self, **kw):
        self.d.state = 'off'
        self.done()

    async def async_set_percentage(self, percentage):
        if percentage == 0:
            self.d.state = 'off'
        elif self.speeds:
            self.d.state = 'on'
            self.d.set(self.sp, percentage_to_ordered_list_item(self.speeds, percentage))
        self.done()

    async def async_set_preset_mode(self, preset_mode):
        if preset_mode in self.d.options('mode'):
            self.d.set('mode', preset_mode)
        elif self.sp:
            self.d.set(self.sp, preset_mode)
        self.done()


class HBHumidifier(HBEntity, HumidifierEntity):
    def __init__(self, d):
        super().__init__(d)
        self._attr_device_class = HumidifierDeviceClass.DEHUMIDIFIER if d.kind == 'dehumidifiers' else HumidifierDeviceClass.HUMIDIFIER
        if d.options('mode'):
            self._attr_supported_features = HumidifierEntityFeature.MODES
            self._attr_available_modes = d.options('mode')
        if d.has('intensity'):
            self._attr_min_humidity, self._attr_max_humidity = d.bounds('intensity')

    @property
    def is_on(self):
        return self.d.state == 'on'

    @property
    def target_humidity(self):
        return num(self.d.value('intensity')) if self.d.has('intensity') else None

    @property
    def mode(self):
        return self.d.value('mode')

    async def async_turn_on(self, **kw):
        self.d.state = 'on'
        self.done()

    async def async_turn_off(self, **kw):
        self.d.state = 'off'
        self.done()

    async def async_set_humidity(self, humidity):
        self.d.set('intensity', humidity)
        self.done()

    async def async_set_mode(self, mode):
        self.d.set('mode', mode)
        self.done()


class HBCover(HBEntity, CoverEntity):
    def __init__(self, d):
        super().__init__(d)
        self._attr_device_class = {'curtain': CoverDeviceClass.CURTAIN, 'blinds': CoverDeviceClass.BLIND,
                                   'garage_door': CoverDeviceClass.GARAGE}.get(d.kind)
        f = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE
        if d.has('degree'):
            f |= CoverEntityFeature.SET_POSITION
        self._attr_supported_features = f

    @property
    def is_closed(self):
        return self.d.state == 'closed'

    @property
    def current_cover_position(self):
        return round(100 * frac(self.d, 'degree')) if self.d.has('degree') else None

    async def async_open_cover(self, **kw):
        self.d.state = 'open'
        self.done()

    async def async_close_cover(self, **kw):
        self.d.state = 'closed'
        self.done()

    async def async_set_cover_position(self, **kw):
        p = kw.get('position', 0)
        put(self.d, 'degree', p / 100)
        self.d.state = 'open' if p > 0 else 'closed'
        self.done()


class HBMedia(HBEntity, MediaPlayerEntity):
    _attr_supported_features = (MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.PAUSE | MediaPlayerEntityFeature.STOP
                                | MediaPlayerEntityFeature.VOLUME_SET | MediaPlayerEntityFeature.VOLUME_STEP
                                | MediaPlayerEntityFeature.PLAY_MEDIA)

    @property
    def state(self):
        return {'playing': MediaPlayerState.PLAYING, 'paused': MediaPlayerState.PAUSED}.get(self.d.state, MediaPlayerState.IDLE)

    @property
    def volume_level(self):
        return frac(self.d, 'volume') if self.d.has('volume') else None

    @property
    def media_title(self):
        return self.d.value('song')

    @property
    def media_artist(self):
        return self.d.value('artist')

    async def async_media_play(self):
        self.d.state = 'playing'
        self.done()

    async def async_media_pause(self):
        self.d.state = 'paused'
        self.done()

    async def async_media_stop(self):
        self.d.state = 'stopped'
        self.done()

    async def async_set_volume_level(self, volume):
        put(self.d, 'volume', volume)
        self.done()

    async def async_play_media(self, media_type, media_id, **kw):
        # HomeBench's set_song / set_artist / set_style: what was asked is kept by its kind (a type HA does not name: song)
        key = {'music': 'song', 'artist': 'artist', 'genre': 'style', 'style': 'style'}.get(str(media_type), 'song')
        self.d.attrs.setdefault(key, {})['value'] = media_id
        self.d.state = 'playing'
        self.done()


class HBSwitch(HBEntity, SwitchEntity):
    @property
    def is_on(self):
        return self.d.state == 'on'

    async def async_turn_on(self, **kw):
        self.d.state = 'on'
        self.done()

    async def async_turn_off(self, **kw):
        self.d.state = 'off'
        self.done()


class HBNumber(HBEntity, NumberEntity):
    def __init__(self, d, name):
        super().__init__(d, ' ' + name, name)
        self.key = name
        self._attr_native_min_value, self._attr_native_max_value = d.bounds(name)
        self._attr_native_step = 1

    @property
    def native_value(self):
        return num(self.d.value(self.key))

    async def async_set_native_value(self, value):
        self.d.set(self.key, value)
        self.done()


class HBTrash(HBEntity, SensorEntity):
    @property
    def native_value(self):
        return self.d.state


class HBPack(HBEntity, ButtonEntity):
    def __init__(self, d):
        super().__init__(d, ' pack', 'pack')

    async def async_press(self):
        self.d.state = 'empty'          # HomeBench's pack: the bag taken, the bin empty
        self.done()


# The kinds Home Assistant has no domain or device class for are told by a label on their entities, as a household
# marks them (nina-ha-plugin's ha_device: a purifier is a fan labelled so, an aroma diffuser a switch and numbers).
LABELS = {'air_purifiers': 'air purifier', 'aromatherapy': 'aroma diffuser'}


def entities(d: Device):
    k = d.kind
    if k == 'light':
        return [('light', HBLight(d))]
    if k in ('air_conditioner', 'heating'):
        return [('climate', HBClimate(d))]
    if k == 'water_heater':
        return [('water_heater', HBWaterHeater(d))]
    if k in ('fan', 'air_purifiers'):
        return [('fan', HBFan(d))]
    if k in ('humidifier', 'dehumidifiers'):
        return [('humidifier', HBHumidifier(d))]
    if k in ('curtain', 'blinds', 'garage_door'):
        return [('cover', HBCover(d))]
    if k == 'media_player':
        return [('media_player', HBMedia(d))]
    if k == 'aromatherapy':
        return [('switch', HBSwitch(d))] + [('number', HBNumber(d, a)) for a in ('intensity', 'interval') if d.has(a)]
    if k == 'trash':
        return [('sensor', HBTrash(d)), ('button', HBPack(d))]
    return []

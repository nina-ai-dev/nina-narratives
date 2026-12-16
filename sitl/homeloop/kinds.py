"""What a Home Assistant entity is and can do, in her model's closed vocabularies (methodology/HOME-MODEL.md §3):
kind (the entity's domain, refined by its device class), capability (from its supported features), its levels and
modes (Home Assistant's own attribute names, with the entity's own bounds and options), its readings (from its state),
and the service that carries each command. Home Assistant's feature bits are its entity classes' (core/entities).
"""

KINDS = ('light', 'climate', 'fan', 'humidifier', 'dehumidifier', 'shade', 'door', 'water_heater', 'player', 'switch')
CAPABILITIES = ('power', 'level', 'mode', 'motion', 'halt', 'playback')      # a setting has: value
# the kind's common word, for a device named exactly as its room
WORD = {'light': 'light', 'climate': 'climate', 'fan': 'fan', 'humidifier': 'humidifier', 'dehumidifier': 'dehumidifier',
        'shade': 'shade', 'door': 'door', 'water_heater': 'water_heater', 'player': 'player', 'switch': 'switch',
        'sensor': 'sensor'}
# a domain whose entity is a setting when it is of the config category
SETTING_DOMAINS = ('number', 'select', 'switch')
# a cover that lets someone in is a door (a lasting deed); the others shade
DOORS = ('garage', 'door', 'gate')


def kind_of(domain, device_class):
    """The kind, or None: not modelled (a sensor is a reading, a lock or a vacuum has no kind yet)."""
    if domain == 'cover':
        return 'door' if device_class in DOORS else 'shade'
    if domain == 'humidifier':
        return 'dehumidifier' if device_class == 'dehumidifier' else 'humidifier'
    if domain == 'media_player':
        return 'player'
    if domain == 'binary_sensor':     # a window's contact: read, never carried (window_open); no other contact yet
        return 'sensor' if device_class == 'window' else None
    return domain if domain in KINDS else None


def _opts(attrs, key):
    return [str(o) for o in (attrs.get(key) or [])]


FEW = 64        # a level of more values than this takes any value within its bounds, as far as the world goes


def grid(lo, hi, step):
    """The values of a level that moves in steps from `lo` to `hi`, when they are few; else None."""
    try:
        lo, hi, step = float(lo), float(hi), float(step)
    except (TypeError, ValueError):
        return None
    if step <= 0 or (hi - lo) / step > FEW:
        return None
    return [round(lo + i * step, 6) for i in range(int((hi - lo) / step + 1e-9) + 1)]


def speeds(step):
    """A fan's percentages, as Home Assistant says them (whole numbers: 33, 66, 100 for three speeds), when its
    speeds are few; else None."""
    try:
        n = round(100 / float(step))
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    return [0] + [(i * 100) // n for i in range(1, n + 1)] if 0 < n <= FEW else None


def features(domain, attrs):
    """(capabilities, levels, modes) of an entity. A level: {service, field, min, max}; a mode: {service, field,
    options} (options None: Home Assistant checks the value itself)."""
    f = int(attrs.get('supported_features') or 0)
    caps, levels, modes = [], {}, {}

    def level(name, service, field, lo, hi, takes=None):
        levels[name] = {'service': service, 'field': field, 'min': lo, 'max': hi}
        if takes:
            levels[name]['takes'] = takes       # the few values it takes: the world orders the nearest

    def mode(name, service, field, options):
        if options is None or options:
            modes[name] = {'service': service, 'field': field, 'options': options}

    if domain == 'light':
        caps.append('power')
        cm = set(attrs.get('supported_color_modes') or [])
        if cm - {'onoff'}:
            level('brightness', 'light.turn_on', 'brightness_pct', 0, 100)
        if cm & {'rgb', 'rgbw', 'rgbww', 'hs', 'xy'}:
            mode('rgb_color', 'light.turn_on', 'rgb_color', None)
        if f & 4:
            mode('effect', 'light.turn_on', 'effect', _opts(attrs, 'effect_list'))
    elif domain == 'switch':
        caps.append('power')
    elif domain == 'climate':
        if f & (128 | 256):
            caps.append('power')
        if f & 1:
            level('temperature', 'climate.set_temperature', 'temperature', attrs.get('min_temp'), attrs.get('max_temp'),
                  grid(attrs.get('min_temp'), attrs.get('max_temp'), attrs.get('target_temp_step')))
        if f & 4:
            level('humidity', 'climate.set_humidity', 'humidity', attrs.get('min_humidity'), attrs.get('max_humidity'))
        mode('hvac_mode', 'climate.set_hvac_mode', 'hvac_mode', _opts(attrs, 'hvac_modes'))
        if f & 16:
            mode('preset_mode', 'climate.set_preset_mode', 'preset_mode', _opts(attrs, 'preset_modes'))
        if f & 8:
            mode('fan_mode', 'climate.set_fan_mode', 'fan_mode', _opts(attrs, 'fan_modes'))
        if f & 32:
            mode('swing_mode', 'climate.set_swing_mode', 'swing_mode', _opts(attrs, 'swing_modes'))
    elif domain == 'fan':
        caps.append('power')
        if f & 1:
            level('percentage', 'fan.set_percentage', 'percentage', 0, 100, speeds(attrs.get('percentage_step')))
        if f & 8:
            mode('preset_mode', 'fan.set_preset_mode', 'preset_mode', _opts(attrs, 'preset_modes'))
        if f & 2:
            mode('oscillating', 'fan.oscillate', 'oscillating', ['True', 'False'])
        if f & 4:
            mode('direction', 'fan.set_direction', 'direction', ['forward', 'reverse'])
    elif domain == 'humidifier':
        caps.append('power')
        level('humidity', 'humidifier.set_humidity', 'humidity', attrs.get('min_humidity', 0), attrs.get('max_humidity', 100))
        if f & 1:
            mode('mode', 'humidifier.set_mode', 'mode', _opts(attrs, 'available_modes'))
    elif domain == 'cover':
        if f & (1 | 2):
            caps.append('motion')
        if f & 8:
            caps.append('halt')         # it can stop midway
        if f & 4:
            level('position', 'cover.set_cover_position', 'position', 0, 100)
    elif domain == 'water_heater':
        if f & 8:
            caps.append('power')
        if f & 1:
            level('temperature', 'water_heater.set_temperature', 'temperature', attrs.get('min_temp'), attrs.get('max_temp'))
        if f & 2:
            mode('operation_mode', 'water_heater.set_operation_mode', 'operation_mode', _opts(attrs, 'operation_list'))
    elif domain == 'media_player':
        if f & (128 | 256):
            caps.append('power')
        if f & (1 | 16384):
            caps.append('playback')
        if f & 4096:
            caps.append('halt')
        if f & 4:
            level('volume_level', 'media_player.volume_set', 'volume_level', 0, 1)
        if f & 2048:
            mode('source', 'media_player.select_source', 'source', _opts(attrs, 'source_list'))
        if f & 65536:
            mode('sound_mode', 'media_player.select_sound_mode', 'sound_mode', _opts(attrs, 'sound_mode_list'))
    if levels:
        caps.append('level')
    if modes:
        caps.append('mode')
    return [c for c in CAPABILITIES if c in caps], levels, modes


OFF = {'climate': ('off',), 'water_heater': ('off',), 'media_player': ('off', 'standby')}


def readings(domain, state, caps):
    """The entity's state as her rules' readings, one of each family the device has: ok | missing; is_on | is_off;
    open | shut; playing | paused | idle."""
    if state in (None, 'unavailable', 'unknown'):
        out = ['missing']
        state = None
    else:
        out = ['ok']
    if 'power' in caps:
        on = state is not None and state not in OFF.get(domain, ('off',))
        out.append('is_on' if on else 'is_off')
    if 'motion' in caps:
        out.append('open' if state in ('open', 'opening') else 'shut')
    if 'playback' in caps:
        out.append(state if state in ('playing', 'paused') else 'idle')
    return out


FAMILIES = (('ok', 'missing'), ('is_on', 'is_off'), ('open', 'shut'), ('playing', 'paused', 'idle'))


def read(domain, caps, device_class=None):
    """How the entity's state is read, as its provider tells the world (metis-worlds home.DDevice.Read): variable →
    Home Assistant's state → the value ('*': any other state). A window's contact reads window_open, the sensor the
    devices port names (signs(window_open, airing))."""
    out = {}
    if domain == 'binary_sensor' and device_class == 'window':
        out['window_open'] = {'on': 'on', 'off': 'off'}
    if 'power' in caps:
        out['power'] = {**{s: 'off' for s in OFF.get(domain, ('off',))}, '*': 'on'}
    if 'motion' in caps:
        out['motion'] = {'open': 'open', 'opening': 'open', '*': 'shut'}
    if 'playback' in caps:
        out['playback'] = {'playing': 'playing', 'paused': 'paused', '*': 'idle'}
    return out


# a level or a mode → the attribute of the state it is read from ('': the state itself). brightness_pct is the
# provider's own (Home Assistant keeps 0..255 and takes a percentage: the provider says the percentage)
FROM = {'brightness': 'brightness_pct', 'position': 'current_position', 'hvac_mode': '', 'operation_mode': ''}


def told(state):
    """A state as the provider hands it to the world: the attributes it reads in its own units, a truth value as
    the option Home Assistant's service takes."""
    a = dict(state.get('attributes') or {})
    if a.get('brightness') is not None:
        a['brightness_pct'] = round(100 * a['brightness'] / 255)
    for k, v in list(a.items()):
        if isinstance(v, bool):
            a[k] = str(v)
    return {'entity_id': state['entity_id'], 'state': str(state.get('state')), 'attributes': a}


def believed(thing, caps):
    """The world's belief about a device (home.State().Found[handle]) as the same readings `readings` gives of Home
    Assistant's state."""
    v = thing.get('Vars') or {}
    out = ['ok' if thing.get('OK') else 'missing']
    if 'power' in caps:
        out.append('is_on' if thing.get('OK') and v.get('power') == 'on' else 'is_off')
    if 'motion' in caps:
        out.append('open' if thing.get('OK') and v.get('motion') == 'open' else 'shut')
    if 'playback' in caps:
        out.append(v.get('playback') if thing.get('OK') and v.get('playback') in ('playing', 'paused') else 'idle')
    return out

# the act (the world's order) → the service that carries it (the entity's own domain's)
SERVICE = {'turn_on': 'turn_on', 'turn_off': 'turn_off',
           'open': 'open_cover', 'shut': 'close_cover', 'stop': {'cover': 'stop_cover', 'media_player': 'media_stop'},
           'play': 'media_play', 'pause': 'media_pause'}


def service(act, entity):
    """The action that carries an order's act on an entity ('cover.stop_cover')."""
    dom = entity.split('.', 1)[0]
    s = SERVICE[act]
    return '%s.%s' % (dom, s[dom] if isinstance(s, dict) else s)


def setting_call(domain, attrs, value):
    """(service, data, error) for a setting's new value, by the entity's own bounds and options."""
    if domain == 'number':
        try:
            v = float(value)
        except (TypeError, ValueError):
            return None, None, 'a number'
        lo, hi = attrs.get('min'), attrs.get('max')
        if (lo is not None and v < float(lo)) or (hi is not None and v > float(hi)):
            return None, None, 'between %s and %s' % (lo, hi)
        return 'number.set_value', {'value': v}, None
    if domain == 'select':
        if str(value) not in _opts(attrs, 'options'):
            return None, None, 'one of ' + ', '.join(_opts(attrs, 'options'))
        return 'select.select_option', {'option': str(value)}, None
    if domain == 'switch':
        if str(value) not in ('on', 'off'):
            return None, None, 'on or off'
        return 'switch.turn_' + str(value), {}, None
    return None, None, 'no setting of mine'


def set_call(dev, what, value):
    """(capability, service, data, error) for `what` (a level's or a mode's name, Home Assistant's own) of a device."""
    if what in dev['levels']:
        lv = dev['levels'][what]
        try:
            v = float(value)
        except (TypeError, ValueError):
            return 'level', None, None, '%s is a number' % what
        if (lv['min'] is not None and v < float(lv['min'])) or (lv['max'] is not None and v > float(lv['max'])):
            return 'level', None, None, '%s is between %s and %s' % (what, lv['min'], lv['max'])
        return 'level', lv['service'], {lv['field']: int(v) if v == int(v) else v}, None
    if what in dev['modes']:
        md = dev['modes'][what]
        if md['options'] is not None and str(value) not in md['options']:
            return 'mode', None, None, '%s is one of %s' % (what, ', '.join(md['options']))
        v = value
        if md['options'] == ['True', 'False']:
            v = str(value) == 'True'
        return 'mode', md['service'], {md['field']: v}, None
    return None, None, None, None


def current(dev, state):
    """The device's levels and modes as Home Assistant has them now: {name: value}."""
    a, out = state.get('attributes') or {}, {}
    for name in dev['levels']:
        if name == 'brightness':
            b = a.get('brightness')
            out[name] = None if b is None else round(100 * b / 255)
        elif name == 'position':
            out[name] = a.get('current_position')
        else:
            out[name] = a.get(name)
    for name in dev['modes']:
        if name in ('hvac_mode', 'operation_mode') and name not in a:
            out[name] = state.get('state')
        else:
            out[name] = a.get(name)
    return out

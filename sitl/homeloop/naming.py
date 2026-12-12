"""A home's names (methodology/HOME-MODEL.md §4): a room and a device under one name each, built from where it is and
what it is, in Home Assistant's own words, as a Metis identifier. Nothing is numbered and no pool is bound.

    room    := [floor "_"] area              upper_bedroom
    device  := room "_" device               upper_bedroom_light        (a device with no area: the device part alone)
    setting := device "_" entity             ground_living_room_diffuser_intensity

The name is derived; the identity is Home Assistant's registry id, kept beside it in the home's map.
"""
import re
import unicodedata

# letters NFKD does not decompose
_PLAIN = str.maketrans({'ß': 'ss', 'ø': 'o', 'Ø': 'o', 'đ': 'd', 'Đ': 'd', 'ł': 'l', 'Ł': 'l', 'æ': 'ae', 'Æ': 'ae',
                        'œ': 'oe', 'Œ': 'oe', 'þ': 'th', 'Þ': 'th', 'ð': 'd', 'ı': 'i'})
IDENT = re.compile(r'^[a-z][a-z0-9_]*$')

# words a name must not be: the closed vocabularies of home_devices.llp, the standing members, and the language's own
RESERVED = {
    'light', 'climate', 'fan', 'humidifier', 'dehumidifier', 'shade', 'door', 'water_heater', 'player', 'switch',
    'power', 'level', 'mode', 'motion', 'halt', 'playback',
    'on', 'off', 'set', 'open', 'shut', 'stop', 'play', 'pause', 'tune',
    'nowhere', 'no_room', 'no_device', 'no_setting', 'no_floor',
    'catalog', 'type', 'types', 'pred', 'bwd', 'fwd', 'stage', 'stages', 'layers', 'include', 'namespace', 'produce',
    'provenance', 'text', 'dyn', 'home', 'serve', 'done',
}


def part(text, word):
    """One part of a name: `text` in lower-case ASCII, every run of other characters one '_'. An empty part is its
    type's `word` ('room', 'device', …)."""
    s = unicodedata.normalize('NFKD', (text or '').translate(_PLAIN))
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_') or word


def without(lead, s):
    """`s` without the words of `lead` at its front ('living_room' off 'living_room_light' → 'light'); `s` if they
    are not there; '' if nothing is left."""
    if s == lead:
        return ''
    if lead and s.startswith(lead + '_'):
        return s[len(lead) + 1:]
    return s


class Names:
    """The names given in one discovery: unique across every type (a constant is one thing), never a reserved word.
    Two things that come to the same name are a finding: the second takes _2, in the registry's order."""

    def __init__(self):
        self.taken = {}             # name → what took it ('room Kitchen')
        self.findings = []

    def give(self, name, what, word):
        if name in RESERVED or name[0].isdigit():       # a word of the rules, or no identifier: its type's word in front
            name = word + '_' + name
        if name not in self.taken:
            self.taken[name] = what
            return name
        n = 2
        while '%s_%d' % (name, n) in self.taken:
            n += 1
        got = '%s_%d' % (name, n)
        self.findings.append('%s and %s come to the same name %s: the second is %s (name one of them apart in Home '
                             'Assistant)' % (self.taken[name], what, name, got))
        self.taken[got] = what
        return got


def floor_name(names, floor):
    return names.give(part(floor, 'floor'), 'floor %s' % floor, 'floor')


def room_name(names, area, floor=None):
    """`floor` is the floor's name here (already given), or None: a home of one floor, or an area on none."""
    a = part(area, 'room')
    if floor:
        a = floor + '_' + (without(floor, a) or 'room')
    return names.give(a, 'room %s' % area, 'room')


def device_name(names, device, room, area, kind):
    """`room` is the room's name (None: no area), `area` the area's own words (the device's name often repeats them:
    'Living room light' in Living room), `kind` the word for a device named exactly as its room."""
    d = part(device, 'device')
    if room:
        a = part(area, 'room')
        d = without(room, d)            # the whole room's name ('upper_bedroom_light' on the upper floor)
        while d and without(a, d) != d:  # or the area's alone, as often as it is said ('Garage garage door')
            d = without(a, d)
        return names.give(room + '_' + (d or kind), 'device %s' % device, 'device')
    return names.give(d, 'device %s' % device, 'device')


def setting_name(names, entity, device, device_words):
    """`entity` is the entity's own name ('Intensity'), or its full one ('Living room diffuser Intensity')."""
    e = without(part(device_words, 'device'), part(entity, 'setting')) or 'setting'
    return names.give(device + '_' + e, 'setting %s of %s' % (entity, device), 'setting')


def check(names):
    """Every name a valid identifier, none reserved: the list of those that are not (empty: right)."""
    return [n for n in names if not IDENT.match(n) or n in RESERVED]

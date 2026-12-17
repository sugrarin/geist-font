import openstep_plist

SINGLE_LINE_KEYS = {'pos', 'scale', 'origin', 'fillColor', 'slant', 'unicode'}


def _tuplify(o, key=None):
    if isinstance(o, dict):
        return {k: _tuplify(v, k) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        if key == 'nodes':
            return [tuple(n) for n in o]
        items = [_tuplify(v) for v in o]
        return tuple(items) if key in SINGLE_LINE_KEYS else items
    return o


def load(path):
    with open(path) as f:
        return openstep_plist.loads(f.read(), use_numbers=True)


def dumps(obj):
    return openstep_plist.dumps(_tuplify(obj), indent=0, single_line_tuples=True, sort_keys=False, escape_newlines=False, unicode_escape=False) + '\n'


def save(path, obj):
    with open(path, 'w') as f:
        f.write(dumps(obj))


KERN_START = '\nkerningLTR = {\n'
KERN_END = '\n};\nmetrics = (\n'


def load_kerning(fontinfo_text):
    start = fontinfo_text.index(KERN_START) + 1
    end = fontinfo_text.index(KERN_END) + 3
    return openstep_plist.loads('{\n' + fontinfo_text[start:end] + '\n}', use_numbers=True)['kerningLTR']


def replace_kerning(fontinfo_text, kerning):
    start = fontinfo_text.index(KERN_START) + 1
    end = fontinfo_text.index(KERN_END) + 3
    block = dumps({'kerningLTR': kerning})[2:-3]
    return fontinfo_text[:start] + block + fontinfo_text[end:]

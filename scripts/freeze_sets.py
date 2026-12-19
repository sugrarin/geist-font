"""Turn stylistic sets on by default in Geist Sans sources.

Each glyph touched by a frozen set swaps its drawing with the opposite
combination: `a` gets the drawing of `a.ss01`, `adieresis` that of
`adieresis.ss01.ss08`, and back. Unicode values stay with the names, so the
default glyphs show the sets. Every reference to a drawing (components,
kerning, metric keys, classes and the code of other features) is renamed with
it, so all relations between drawings stay as they were. Feature code is
renamed only for the frozen sets whose lookups run before it: a feature that
runs earlier (tnum before ss09) still sees the default names, as it did when
the set was switched on. The frozen features keep their code and now turn the
original shapes back on. Running the script again undoes the swap; --only limits
it to the given glyphs, with their suffixed variants.

    python scripts/freeze_sets.py ss01 ss08 ss09 sources/Geist.glyphspackage sources/Geist-Italic.glyphspackage
    python scripts/freeze_sets.py --only zero ss09 sources/Geist.glyphspackage
"""

import argparse
import re
from pathlib import Path

import glyphs_plist

NAME_TOKEN = re.compile(r'[A-Za-z0-9_.\-]+')
QUOTED = re.compile(r'("(?:[^"\\]|\\.)*")')


def split_name(name):
    base, *suffixes = name.split('.')
    return base, frozenset(suffixes)


def select_names(names, only):
    if only is None:
        return set(names)
    unknown = only - {split_name(name)[0] for name in names}
    if unknown:
        raise ValueError(f'no glyphs named {sorted(unknown)}')
    return {name for name in names if split_name(name)[0] in only}


def toggle_map(names, frozen):
    index = {split_name(name): name for name in names}
    mapping = {}
    for name in names:
        base, suffixes = split_name(name)
        toggled = {s for s in frozen if (base, suffixes ^ {s}) in index}
        if not toggled:
            continue
        target = (base, suffixes ^ toggled)
        if target not in index:
            raise ValueError(f'{name}: no glyph for {base} with {sorted(target[1])}')
        mapping[name] = index[target]
    for name, other in mapping.items():
        if mapping.get(other) != name:
            raise ValueError(f'{name} ↔ {other} is not a swap')
    return mapping


def rename_tokens(text, mapping):
    def rename_part(part):
        if QUOTED.fullmatch(part):
            return part
        return NAME_TOKEN.sub(lambda m: mapping.get(m.group(0), m.group(0)), part)

    return ''.join(rename_part(part) for part in QUOTED.split(text))


def feature_maps(order, names, frozen):
    maps, seen = {}, set()
    for tag in order:
        if tag in frozen:
            maps[tag] = {}
            seen.add(tag)
        else:
            maps[tag] = toggle_map(names, seen) if seen else {}
    return maps


def class_users(features):
    users = {}
    for feature in features:
        for name in re.findall(r'@([A-Za-z0-9_.]+)', feature['code']):
            users.setdefault(name, []).append(feature['tag'])
    return users


def rename_references(value, mapping):
    if isinstance(value, dict):
        renamed = {k: rename_references(v, mapping) for k, v in value.items()}
        if 'ref' in renamed:
            renamed['ref'] = mapping.get(renamed['ref'], renamed['ref'])
        return renamed
    if isinstance(value, list):
        return [rename_references(v, mapping) for v in value]
    return value


NAME_BOUND_KEYS = ('glyphname', 'unicode', 'export')


def swap_glyphs(glyphs, mapping):
    swapped = {}
    for name, glyph in glyphs.items():
        source = glyphs[mapping.get(name, name)]
        new = {k: v for k, v in source.items() if k not in NAME_BOUND_KEYS}
        for key in NAME_BOUND_KEYS:
            if key in glyph:
                new[key] = glyph[key]
        new = {k: new[k] for k in [*glyph, *source] if k in new}
        new['layers'] = rename_references(new['layers'], mapping)
        for key in ('metricLeft', 'metricRight', 'metricWidth'):
            if key in new:
                new[key] = rename_tokens(new[key], mapping)
        swapped[name] = new
    return swapped


def rename_kerning(kerning, mapping):
    return {
        master: {
            mapping.get(left, left): {mapping.get(right, right): value for right, value in rights.items()}
            for left, rights in pairs.items()
        }
        for master, pairs in kerning.items()
    }


def freeze(package, frozen, only=None):
    package = Path(package)
    paths, glyphs = {}, {}
    for path in sorted((package / 'glyphs').glob('*.glyph')):
        glyph = glyphs_plist.load(path)
        paths[glyph['glyphname']] = path
        glyphs[glyph['glyphname']] = glyph
    names = select_names(glyphs, only)
    mapping = toggle_map(names, frozen)

    for name, glyph in swap_glyphs(glyphs, mapping).items():
        if glyph != glyphs[name]:
            glyphs_plist.save(paths[name], glyph)

    fontinfo_path = package / 'fontinfo.plist'
    fontinfo = glyphs_plist.load(fontinfo_path)
    features = fontinfo['features']
    maps = feature_maps([f['tag'] for f in features], names, frozen)
    for feature in features:
        feature['code'] = rename_tokens(feature['code'], maps[feature['tag']])
    users = class_users(features)
    for item in fontinfo.get('classes', []):
        renamed = rename_tokens(item['code'], mapping)
        early = [tag for tag in users.get(item['name'], []) if maps[tag] != mapping]
        if early and set(renamed.split()) != set(item['code'].split()):
            raise ValueError(f'class {item["name"]} is used by {early}, which run before a frozen set')
        item['code'] = renamed
    for item in fontinfo.get('featurePrefixes', []):
        if rename_tokens(item['code'], mapping) != item['code']:
            raise ValueError(f'prefix {item["name"]} names swapped glyphs')
    text = glyphs_plist.dumps(fontinfo)
    kerning = rename_kerning(glyphs_plist.load_kerning(text), mapping)
    fontinfo_path.write_text(glyphs_plist.replace_kerning(text, kerning))
    return mapping


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('items', nargs='+', help='feature tags, then .glyphspackage paths')
    parser.add_argument('--only', action='append', metavar='GLYPH', help='swap only this glyph; repeatable')
    args = parser.parse_args()
    only = set(args.only) if args.only else None
    frozen = {item for item in args.items if not item.endswith('.glyphspackage')}
    for package in (item for item in args.items if item.endswith('.glyphspackage')):
        mapping = freeze(package, frozen, only)
        print(f'{package}: swapped {len(mapping)} glyphs')


if __name__ == '__main__':
    main()

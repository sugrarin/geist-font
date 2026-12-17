"""Add punctuation and math signs that line up with figures and capitals.

For each sign a `.case` glyph is added: the sign as a component, raised so
its center sits at half the cap height, and shifted along the slant in
italics. Semicolons take the offset of the matching colon, so their dots
stay level with it.

The `.case` glyphs are used in two places:
- `case`, for text set in capitals;
- `calt`, on by default, between two figures or capitals with an optional
  space on either side: 10:30, 2 + 2 = 4, A–Z.

    python scripts/case_punctuation.py sources/GeistWider.glyphspackage sources/GeistWider-Italic.glyphspackage
"""

import argparse
import math
import unicodedata
from pathlib import Path

import glyphsLib

import glyphs_plist

SIGNS = {
    'colon': 'colon',
    'semicolon': 'colon',
    'hyphen': 'hyphen',
    'endash': 'endash',
    'minus': 'minus',
    'plus': 'plus',
    'multiply': 'multiply',
    'equal': 'equal',
}
SIGN_SUFFIXES = {'ss08'}
FIGURES = {'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'}
FIGURE_SUFFIXES = {'tf', 'ss09'}
SPACES = ['space', 'nbspace']


def case_name(name):
    base, *suffixes = name.split('.')
    return '.'.join([base, 'case', *suffixes])


def raise_offset(center, cap_height, italic_angle):
    dy = round(cap_height / 2 - center)
    return round(dy * math.tan(math.radians(italic_angle))), dy


def is_lining(name, unicodes):
    base, *suffixes = name.split('.')
    if base in FIGURES:
        return set(suffixes) <= FIGURE_SUFFIXES
    codepoint = unicodes.get(base)
    return codepoint is not None and unicodedata.category(chr(codepoint)) == 'Lu'


def calt_code(lining, signs, spaces):
    rules = []
    for before in ('', '@LiningSpaces '):
        for after in ('', '@LiningSpaces '):
            rules.append(f"sub @LiningGlyphs {before}@LiningSigns' {after}@LiningGlyphs by @LiningSignsCase;")
    return '\n'.join([
        f"@LiningGlyphs = [{' '.join(lining)}];",
        f"@LiningSpaces = [{' '.join(spaces)}];",
        f"@LiningSigns = [{' '.join(signs)}];",
        f"@LiningSignsCase = [{' '.join(signs.values())}];",
        *rules,
        '',
    ])


def sign_variants(names):
    variants = {}
    for name in names:
        base, *suffixes = name.split('.')
        if base in SIGNS and set(suffixes) <= SIGN_SUFFIXES:
            variants[name] = '.'.join([SIGNS[base], *suffixes])
    return variants


def center(layer):
    bounds = layer.bounds
    return bounds.origin.y + bounds.size.height / 2


def case_glyph(font, name, reference):
    glyph = font.glyphs[name]
    layers = []
    for master in font.masters:
        layer = glyph.layers[master.id]
        dx, dy = raise_offset(center(font.glyphs[reference].layers[master.id]), master.capHeight, master.italicAngle)
        layers.append({
            'layerId': master.id,
            'shapes': [{'pos': (dx, dy), 'ref': name}],
            'width': layer.width,
        })
    new = {'glyphname': case_name(name)}
    for key in ('kernLeft', 'kernRight'):
        value = getattr(glyph, 'leftKerningGroup' if key == 'kernLeft' else 'rightKerningGroup')
        if value:
            new[key] = value
    new['layers'] = layers
    return new


def glyph_filename(name):
    return ''.join(c + '_' if c.isupper() else c for c in name) + '.glyph'


def add_to_order(path, after):
    lines = path.read_text().split('\n')
    for base, new in after.items():
        index = lines.index(f'{base},')
        lines.insert(index + 1, f'{new},')
    path.write_text('\n'.join(lines))


def add_case_punctuation(package):
    package = Path(package)
    font = glyphsLib.GSFont(str(package))
    names = [glyph.name for glyph in font.glyphs]
    if any(name.split('.')[1:2] == ['case'] and name.split('.')[0] in SIGNS for name in names):
        raise ValueError(f'{package} already has case signs')
    unicodes = {glyph.name: int(glyph.unicode, 16) for glyph in font.glyphs if glyph.unicode}
    exported = [glyph.name for glyph in font.glyphs if glyph.export]
    variants = sign_variants(names)

    for name, reference in variants.items():
        glyphs_plist.save(package / 'glyphs' / glyph_filename(case_name(name)), case_glyph(font, name, reference))
    add_to_order(package / 'order.plist', {name: case_name(name) for name in variants})

    signs = {name: case_name(name) for name in variants}
    lining = [name for name in exported if is_lining(name, unicodes)]
    fontinfo_path = package / 'fontinfo.plist'
    text = fontinfo_path.read_text()
    kerning = glyphs_plist.load_kerning(text)
    fontinfo = glyphs_plist.load(fontinfo_path)
    for feature in fontinfo['features']:
        if feature['tag'] == 'case':
            feature['code'] += ''.join(f'sub {name} by {case};\n' for name, case in signs.items() if '.ss08' not in name)
        if feature['tag'] == 'ss08':
            feature['code'] += ''.join(f'sub {case_name(name.replace(".ss08", ""))} by {case};\n' for name, case in signs.items() if '.ss08' in name)
    fontinfo['features'].append({'code': calt_code(lining, signs, SPACES), 'tag': 'calt'})
    fontinfo_path.write_text(glyphs_plist.replace_kerning(glyphs_plist.dumps(fontinfo), kerning))
    return signs, lining


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('packages', nargs='+')
    for package in parser.parse_args().packages:
        signs, lining = add_case_punctuation(package)
        print(f'{package}: {len(signs)} case signs, {len(lining)} figures and capitals')


if __name__ == '__main__':
    main()

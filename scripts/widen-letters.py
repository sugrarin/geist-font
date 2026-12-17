"""Widen every Latin and Cyrillic letter of Geist Sans horizontally.

Letters are scaled along the italic slant, so the italic angle stays the same.
Marks keep their shape and follow the scaled anchors. Kerning between two
letters scales with them; a group counts as a letter group if it holds any
letter (Geist mixes a few symbols like / \\ 7 © ¥ into letter groups).
Symbols built from letter components (₽, $, ¥, ¢, №, µ) get those components
decomposed, so they stay exactly as they were.

    python scripts/widen-letters.py 1.01 sources/Geist.glyphspackage sources/Geist-Italic.glyphspackage
"""

import argparse
import math
from pathlib import Path

from glyphsLib import glyphdata

import glyphs_plist

SCRIPTS = {'latin', 'cyrillic'}
EXCLUDED_SUBCATEGORIES = {'Superscript'}


def is_letter_name(name, glyph=None):
    if glyph is not None and 'category' in glyph and glyph['category'] != 'Letter':
        return False
    base = name.split('.')[0]
    for part in base.split('_'):
        data = glyphdata.get_glyph(part)
        if data.category != 'Letter' or data.subCategory in EXCLUDED_SUBCATEGORIES or data.script not in SCRIPTS:
            return False
    return True


class Font:
    def __init__(self, package):
        self.package = Path(package)
        self.fontinfo_path = self.package / 'fontinfo.plist'
        self.fontinfo = glyphs_plist.load(self.fontinfo_path)
        self.paths = {}
        self.glyphs = {}
        for path in sorted((self.package / 'glyphs').glob('*.glyph')):
            glyph = glyphs_plist.load(path)
            self.paths[glyph['glyphname']] = path
            self.glyphs[glyph['glyphname']] = glyph
        self.letters = {name for name, glyph in self.glyphs.items() if is_letter_name(name, glyph)}
        self.slants = self._master_slants()

    def _master_slants(self):
        metric_types = [metric.get('type') for metric in self.fontinfo.get('metrics', [])]
        italic_index = metric_types.index('italic angle') if 'italic angle' in metric_types else None
        slants = {}
        for master in self.fontinfo['fontMaster']:
            angle = 0
            if italic_index is not None:
                angle = master['metricValues'][italic_index].get('pos', 0)
            slants[master['id']] = math.tan(math.radians(angle))
        return slants

    def layer_master(self, layer):
        return layer.get('associatedMasterId', layer['layerId'])

    def layer(self, name, layer_id):
        for layer in self.glyphs[name]['layers']:
            if layer['layerId'] == layer_id:
                return layer
        raise KeyError(f'{name} has no layer {layer_id}')

    def save(self):
        for name, glyph in self.glyphs.items():
            glyphs_plist.save(self.paths[name], glyph)


class Widen:
    """x' = s·x − (s − 1)·tan(slant)·y: a horizontal scale measured along the slant."""

    def __init__(self, scale, slant):
        self.scale = scale
        self.shear = (scale - 1) * slant

    def vector(self, x, y):
        return self.scale * x - self.shear * y, y

    def point(self, pos):
        x, y = self.vector(*pos[:2])
        return (round(x), y) + tuple(pos[2:])


def component_matrix(component):
    if 'angle' in component and component['angle'] % 180:
        raise ValueError(f'rotation by {component["angle"]} does not commute with widening: {component}')
    if 'slant' in component:
        raise ValueError(f'slanted component is not supported: {component}')
    sx, sy = component.get('scale', (1, 1))
    if component.get('angle', 0) % 360 == 180:
        sx, sy = -sx, -sy
    return sx, sy


def attachment_anchor(font, mark, layer_id, master_id):
    try:
        layer = font.layer(mark, layer_id)
    except KeyError:
        layer = font.layer(mark, master_id)
    for anchor in layer.get('anchors', []):
        if anchor['name'].startswith('_'):
            return anchor['pos']
    return 0, 0


def widen_shapes(font, container, widen, layer_id, master_id):
    for shape in container.get('shapes', []):
        if 'nodes' in shape:
            shape['nodes'] = [widen.point(node) for node in shape['nodes']]
            continue
        x, y = shape.get('pos', (0, 0))
        if shape['ref'] in font.letters:
            component_matrix(shape)
            nx, ny = widen.vector(x, y)
        else:
            sx, sy = component_matrix(shape)
            ax, ay = attachment_anchor(font, shape['ref'], layer_id, master_id)
            mx, my = sx * ax, sy * ay
            nx, ny = widen.vector(x + mx, y + my)
            nx, ny = nx - mx, ny - my
        shape['pos'] = (round(nx), round(ny))
        if shape['pos'] == (0, 0):
            del shape['pos']
    for anchor in container.get('anchors', []):
        anchor['pos'] = widen.point(anchor.get('pos', (0, 0)))
    for item in container.get('guides', []) + container.get('annotations', []):
        if 'pos' in item:
            item['pos'] = widen.point(item['pos'])


def widen_letter(font, name, scale):
    for layer in font.glyphs[name]['layers']:
        master_id = font.layer_master(layer)
        widen = Widen(scale, font.slants[master_id])
        widen_shapes(font, layer, widen, layer['layerId'], master_id)
        if 'background' in layer:
            widen_shapes(font, layer['background'], widen, layer['layerId'], master_id)
        if 'width' in layer:
            layer['width'] = round(layer['width'] * scale)


def exact(value):
    return round(value) if abs(value - round(value)) < 1e-6 else round(value, 3)


def decompose_letter_components(font, name):
    for layer in font.glyphs[name]['layers']:
        shapes = []
        for shape in layer.get('shapes', []):
            if shape.get('ref') not in font.letters:
                shapes.append(shape)
                continue
            source = font.layer(shape['ref'], layer['layerId'])
            if any('ref' in part for part in source.get('shapes', [])):
                raise ValueError(f'{name} → {shape["ref"]}: nested components are not supported')
            sx, sy = component_matrix(shape)
            if sx * sy < 0:
                raise ValueError(f'{name} → {shape["ref"]}: mirrored decomposition is not supported')
            dx, dy = shape.get('pos', (0, 0))
            for path in source['shapes']:
                nodes = [(exact(sx * n[0] + dx), exact(sy * n[1] + dy)) + tuple(n[2:]) for n in path['nodes']]
                shapes.append({**path, 'nodes': nodes})
        layer['shapes'] = shapes


def kerning_group_members(font):
    members = {}
    for name, glyph in font.glyphs.items():
        if 'kernRight' in glyph:
            members.setdefault('@MMK_L_' + glyph['kernRight'], set()).add(name)
        if 'kernLeft' in glyph:
            members.setdefault('@MMK_R_' + glyph['kernLeft'], set()).add(name)
    return members


def widen_kerning(font, scale):
    members = kerning_group_members(font)

    def letter_side(key):
        names = members.get(key, set()) if key.startswith('@MMK_') else {key}
        return bool(names & font.letters)

    text = font.fontinfo_path.read_text()
    kerning = glyphs_plist.load_kerning(text)
    for pairs in kerning.values():
        for left, rights in pairs.items():
            if not letter_side(left):
                continue
            for right, value in rights.items():
                if letter_side(right):
                    rights[right] = round(value * scale)
    font.fontinfo_path.write_text(glyphs_plist.replace_kerning(text, kerning))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scale', type=float)
    parser.add_argument('packages', nargs='+')
    args = parser.parse_args()
    for package in args.packages:
        font = Font(package)
        symbols = sorted(
            name for name, glyph in font.glyphs.items()
            if name not in font.letters
            and any(shape.get('ref') in font.letters for layer in glyph['layers'] for shape in layer.get('shapes', []))
        )
        for name in symbols:
            decompose_letter_components(font, name)
        for name in sorted(font.letters):
            widen_letter(font, name, args.scale)
        font.save()
        widen_kerning(font, args.scale)
        print(f'{package}: widened {len(font.letters)} letters, decomposed {symbols}')


if __name__ == '__main__':
    main()

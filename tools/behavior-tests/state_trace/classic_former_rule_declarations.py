#!/usr/bin/env python3
"""Compare installed Classic and Alien Crossfire Former source declarations."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import write_json
from protocol import ProtocolError, fingerprint
from ui.former_work_sources import block_rows

CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
# The binary fingerprints are edition guards. The rule hashes identify the
# separately installed text inputs used for this declaration observation.
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
FILES = {'classic': ('terran.exe', CLASSIC, 'alpha.txt'),
         'alien-crossfire': ('terranx.exe', CROSSFIRE, 'alphax.txt')}
FIELDS = ('land_name', 'land_technology', 'sea_name', 'sea_technology', 'work_turns',
          'verb', 'rule_key', 'displayed_shortcut')
ABILITY_NAMES = ('Super Former', 'Fungicide Tanks')
UNIT_NAMES = ('Formers', 'Sea Formers')


def rows(source, block):
    lines, indexes = block_rows(source, block)
    return [[field.strip() for field in lines[index].split(';', 1)[0].strip().rstrip(',').split(',')]
            for index in indexes]


def terrain(source):
    declarations = []
    for ordinal, row in enumerate(rows(source, 'TERRAIN')):
        if len(row) < len(FIELDS) or not row[4].isdecimal():
            raise ProtocolError('Installed terrain declaration has an unexpected shape')
        declarations.append({'index': ordinal, **dict(zip(FIELDS, row[:len(FIELDS)], strict=True)),
                             'work_turns': int(row[4])})
    return declarations


def selected(source, block, names):
    result = {}
    entries = rows(source, block)
    if block == 'UNITS':
        if not (len(entries[0]) == 1 and entries[0][0].isdecimal()):
            raise ProtocolError('Installed unit declaration count is absent')
        entries = entries[1:]
    bit_field = 9 if block == 'UNITS' else 4
    for index, row in enumerate(entries):
        name = row[0].removeprefix('*')
        if name in names:
            if name in result:
                raise ProtocolError(f'Installed {block} definition for {name} is ambiguous')
            flags = row[bit_field]
            if not flags or set(flags) - {'0', '1'}:
                raise ProtocolError(f'Installed {block} bit declaration for {name} is malformed')
            result[name] = {'index': index, 'fields_sha256': fingerprint(row),
                            'other_fields_sha256': fingerprint(row[:bit_field] + row[bit_field + 1:]),
                            'flags': {'width': len(flags), 'value': int(flags, 2)}}
    if set(result) != set(names):
        raise ProtocolError(f'Installed {block} Former definitions are incomplete')
    return result


def compare_declarations(assets):
    editions = {}
    definitions = {}
    for edition, (program, expected, rules) in FILES.items():
        checksum = sha256((assets / program).read_bytes()).hexdigest()
        if checksum != expected:
            raise ProtocolError(f'Installed executable differs for {edition}')
        source = (assets / rules).read_bytes()
        table = terrain(source)
        definitions[edition] = table
        editions[edition] = {'executable_sha256': checksum, 'file': rules, 'file_sha256': sha256(source).hexdigest(),
                             'terrain_rows': len(table), 'terrain_sha256': fingerprint(table),
                             'abilities': selected(source, 'ABILITIES', ABILITY_NAMES),
                             'stock_units': selected(source, 'UNITS', UNIT_NAMES)}
    classic, expansion = (definitions[name] for name in FILES)
    changes = [{'index': index, 'classic': before, 'alien-crossfire': after}
               for index, (before, after) in enumerate(zip(classic, expansion, strict=True)) if before != after]
    return {'version': 1, 'kind': 'installed-rule-declarations', 'editions': editions,
            'terrain_changes': changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    write_json(args.output, compare_declarations(args.assets))


if __name__ == '__main__':
    main()

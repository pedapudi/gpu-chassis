"""Export SendCutSend quote files for the 5U module from a consolidated SendCutSend build.

Usage: python scripts/export_quote_files.py CONSOLIDATED OUTPUT [modular | modular-120-80 | modular-180]

Writes one STEP per distinct custom sheet part of one fan configuration
(default `modular`, 3 x 140 mm), in local part coordinates. The three
configurations differ only in the front plate. Also writes:
  quantities.csv  file, quantity per module and the recommended spares
  materials.csv   file, quantity, SCS material and gauge, finish, hardware per
                  hole diameter, expected bend count and flat size
  other-items.csv everything else to buy, make or cut for the same module
The checklist, spares and finish notes come from SENDCUTSEND.md.
"""
import collections
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad_source'))
from manufacturing_revision import load
from scs_rules import analyze
import fabricator

# Cheap parts that are easy to damage in assembly or depend on purchased parts.
SPARES = {'GPU_bracket_tapped_shelf': 1, 'Rear_MCIO_removable_folded_brush_cap': 1, 'Crossbar_side_ledge': 2, 'Tray_handhold': 1,
          'power_side_cable_restraint_angle': 1, 'signal_side_cable_restraint_angle': 1, 'Front_corner_angle_left': 1, 'Front_corner_angle_right': 1}
FINISH_LABEL = {'g90': 'G90 galvanized (no coating)', 'powder_coat': 'CRS + SCS powder coat'}


def hardware_summary(row):
    groups = collections.OrderedDict()
    for h in sorted(row['holes'], key=lambda h: h['diameter_mm']):
        if h['role'].startswith(('nut ', 'standoff ', 'tap ')):
            key = (h['diameter_mm'], h['role'])
            groups[key] = groups.get(key, 0) + 1
    return '; '.join(f'{d:g} mm: {role} x{n}' for (d, role), n in groups.items()) or 'none'


def main(source, out, variant='modular'):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.step'):
        old.unlink()
    folder = source / variant
    assert fabricator.of_package(folder) == 'sendcutsend', 'Not a SendCutSend module package'
    index = json.loads((folder / 'parts-index.json').read_text())
    parts = {p['name']: p for p in load(folder)}
    first = {r['step_part']: r for r in reversed(index)}
    rows, others = [], []
    for step_part, quantity in collections.Counter(r['step_part'] for r in index).items():
        r = first[step_part]; p = parts[r['part']]
        if p['name'].startswith('Stock_hex_') or p['group'] == 'printed_adapter':
            others.append((p['name'], quantity, 'Cut from McMaster 92725T3' if p['name'].startswith('Stock_hex_') else 'Print last, from measured parts', r['file'][3:]))
            continue
        check = analyze(p)
        assert not check['violations'], (step_part, check['violations'])
        finish = p.get('scs_finish', 'g90')
        # The shared library prefixes module parts whose names a 9U part already uses.
        base = step_part.removeprefix('modular_')
        name = base + '.step'
        shutil.copy2(source / r['file'][3:], out / name)
        rows.append(dict(file=name, quantity=quantity, spares=SPARES.get(base, 0),
                         scs_material_and_gauge=f"{'G90 galvanized steel' if finish == 'g90' else 'Mild steel, cold rolled'} {check['gauge']} ({check['thickness_mm']:g} mm)",
                         finish=FINISH_LABEL[finish], hardware_per_hole_diameter=hardware_summary(check),
                         expected_bend_count=check['bend_count'], flat_size_mm=' x '.join(f'{v:.1f}' for v in check['flat_size_mm']),
                         configuration=variant))
    assert set(SPARES) <= {r['file'][:-5] for r in rows}, 'A spare names a part that is not in the order'
    # SendCutSend installs its own nuts and standoffs, so they are not bought separately.
    others += [(h['specification'], h['quantity'], h['McMaster_item'] or 'Order by specification', '') for h in csv.DictReader((folder / 'hardware.csv').open())
               if not h['McMaster_item'].startswith('SCS ')]
    with (out / 'other-items.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['item', 'quantity', 'source', 'STEP_in_package']); w.writerows(others)
    with (out / 'quantities.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['file', 'quantity', 'recommended_spares', 'order_quantity'])
        for r in rows:
            w.writerow([r['file'], r['quantity'], r['spares'], r['quantity'] + r['spares']])
    with (out / 'materials.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['file', 'quantity', 'scs_material_and_gauge', 'finish', 'hardware_per_hole_diameter', 'expected_bend_count', 'flat_size_mm', 'configuration'])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})
    shutil.copy2(folder / 'scs-stackups.json', out / 'scs-stackups.json')
    shutil.copy2(folder / 'sendcutsend-checks.json', out / 'sendcutsend-checks.json')
    with (out / 'interface-checklist.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['item', 'dimension', 'value_or_range', 'source', 'action'])
        w.writerows(CHECKLIST)
    print(len(rows), 'quote files written to', out, flush=True)


# Every module dimension that depends on a purchased part, and what settles it. Sources are listed in ENGINEERING.md.
CHECKLIST = [
    ('RM53-502 case', 'Lid thickness', '1.0 mm; M4 rivet nuts whose grip range includes 1.0', 'SilverStone manual, page 6', 'None'),
    ('RM53-502 case', 'Clear depth under the lid at the six rivet nuts', 'At least 12 mm; 57 mm available', 'SilverStone manual, page 6', 'Remove the 5.25 inch cage and both side brackets'),
    ('RM53-502 case', 'Clear width under the two 195 x 65 cable passages', '188 and 191 mm between the shelf tabs', 'SilverStone manual, page 6', 'Fit edge trim to the shelf tabs and the passages'),
    ('RM53-502 case', 'Height behind the lid', 'Nothing above the lid; 220 mm high with the rear fan cage', 'SilverStone product sheet', 'None'),
    ('RM53-502 case', 'Rack-slot height of the module above the case', 'Gasket 1.2 to 2.2 mm thick when compressed; aim for 1.5', 'SilverStone manual, page 6', 'Buy the gasket to this thickness'),
    ('Rack', 'Clear opening between the posts', 'At least 448 mm; EIA-310 gives 450', 'EIA-310', 'Confirm that the rack is a 19 inch EIA-310 rack and that its shelf or rails leave 448 mm'),
    ('Rack', 'Hole spacing across the rack', '465.1 +/- 2.5 mm; M6 or 10-32 screws', 'EIA-310', 'None'),
    ('Rack', 'Shelf or rail load rating for the complete server', 'At least 70 kg', 'Shelf data sheet', 'Choose a shelf with this rating'),
    ('RTX PRO 6000 Max-Q', 'Length, height, thickness and cooler', '266.7 x 111.8 x 40 mm; blower', 'NVIDIA data sheet', 'None'),
    ('RTX PRO 6000 Max-Q', 'Power socket', 'Top corner of the nose, center 98.5 mm above the card edge, about +/-2', 'NVIDIA quick-start guide, page 11', 'None: about 21 mm clear below the crossbar'),
    ('RTX PRO 6000 Max-Q', 'Bracket toe, screw notch and flange height', 'Toe at most 10.35; notch at least 4.0', 'PCI Express CEM 4.0', 'None'),
    ('Miwin MG-SW510B backplane', 'Slot pitch', '20.32 mm, 406.4 mm over twelve sockets', 'PCI Express CEM 4.0; supplier photo', 'None'),
    ('Miwin MG-SW510B backplane', 'Mounting holes, board thickness and slot-floor height', 'Any; nominal 2.50 and 3.40 mm', 'Supplier publishes no drawing', 'Measure the board when it arrives, then print the adapters. No metal part changes'),
    ('Power', 'Two supplies for eight cards and the host', 'See the power section of ENGINEERING.md', 'Supply data sheets', 'Ask the backplane supplier whether two of its four CPU 8-pin inputs are enough'),
    ('Fans', 'Frame and mounting-hole pitch of the chosen option', 'Pitches on sheet 5; 25 mm thick (32 for 180 mm fans); slots allow +/-1.75 mm', 'Fan data sheet', 'Buy fans that match'),
    ('Fans', 'Fan screw length', 'Penetration 7 to 8 mm into the plastic frame', 'Fan data sheet', 'Choose the length to suit the 1.88 mm front plate'),
    ('MCIO cables', 'Plug size and bend radius', 'Plug within 35 x 14 mm; cable fits the 140 x 23 mm opening left under the fitted cap', 'Cable data sheet', 'Buy plugs without side flanges'),
    ('SendCutSend quote', 'Bend count, flat size and hardware of every file', 'Exact match with materials.csv', 'Quote page', 'Do not order a part that SCS reads differently'),
]


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:4])

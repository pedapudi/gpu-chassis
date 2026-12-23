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

# Cheap parts that are easy to damage in assembly or depend on unmeasured supplier parts.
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
    with (out / 'pre-order-measurement-checklist.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['item', 'measure', 'tool', 'acceptable_range', 'fits_that_depend_on_it', 'if_out_of_range'])
        w.writerows(CHECKLIST)
    print(len(rows), 'quote files written to', out, flush=True)


# Every module dimension that depends on a physical part not yet measured.
CHECKLIST = [
    ('RM53-502 chassis', 'Lid thickness and flatness at the six module holes', 'Caliper, straightedge', 'Within the grip range of the chosen M4 rivet nuts; flat within 1 mm over 440 x 330',
     'Module mounting (six M4 x 8 screws)', 'Choose rivet nuts for the measured thickness.'),
    ('RM53-502 chassis', 'Free height under the lid at the six rivet nuts and the two 195 x 65 cable passages', 'Depth gauge', 'At least 12 mm at the nuts; passages clear of the case frame',
     'Rivet nuts (10 mm long) and the internal cables', 'Move the holes in sendcutsend.py and the lid together before ordering the body.'),
    ('RM53-502 chassis', 'What stands above the lid behind Y485', 'Tape, square', 'Nothing above the lid plane within 21 mm behind the module floor',
     'Wall ends (Y505.5) and cable cap (Y503.4)', 'Remove or relocate the obstruction.'),
    ('Rack', 'Clear opening between the front posts', 'Tape', 'At least 448 mm', 'Side screw heads: 446.2 mm overall', 'Do not order; the side screws need countersinking.'),
    ('Rack', 'Hole spacing across the rack (EIA 465.1 mm) and hole type', 'Tape, caliper', '465.1 +/- 2.5 mm; M6 or 10-32 screws',
     'Front-plate rack slots 9.5 x 6.6', 'Widen the rack slots in sendcutsend.py.'),
    ('Rack', 'Shelf or rail load rating for the complete server', 'Data sheet', 'At least 70 kg', 'The front plate only locates the chassis', 'Use a stronger shelf.'),
    ('Miwin MG-SW510B backplane', 'Eleven mounting-hole positions and diameters', 'Caliper on the board, or supplier drawing', 'Any; the model holds photo estimates, about +/-1 mm',
     'Printed adapter bosses only', 'Enter the measured holes, then print; no sheet-metal change.'),
    ('Miwin MG-SW510B backplane', 'PCB thickness and card-edge seat height above the PCB', 'Caliper, depth gauge with a card seated', 'Any; nominal 2.50 and 3.40 mm',
     'Printed boss height', 'Set the boss height from the measured values, then print.'),
    ('Miwin MG-SW510B backplane', 'Socket pitch (40.64) and the socket positions from the mounting holes', 'Caliper',
     'Cumulative pitch error under +/-0.1 mm over 406.4 mm', 'Shelf taps, toe notches and apertures', 'An equal offset of all sockets is taken up in the print; a pitch error is not.'),
    ('GPU brackets (each model)', 'Toe tab width', 'Caliper', 'At most 10.35 mm', 'Tray notches 13.2 wide', 'Widen TOE_NOTCH in sendcutsend.py before ordering the tray.'),
    ('GPU brackets (each model)', 'Screw-notch width and I/O opening width', 'Caliper', 'Notch at least 4.0 mm; opening at most 12.5 mm',
     'Shelf taps and 15 mm rear apertures', 'Use a bracket with a wider notch.'),
    ('GPU cards', 'Card length to the bracket, thickness, cooler type and power-plug position', 'Tape', 'At most 267 mm from the bracket (nose at Y200.4 or rearward); two slots thick; blower cooler; plugs below Z303.6',
     'Crossbar clearance (34.7 mm to the noses), handholds and airflow', 'Re-check the crossbar position; open-fan cards do not suit this spacing.'),
    ('Power', 'Total of eight GPU power limits plus the host, against the power supplies and the wall circuit', 'Data sheets', 'Below the supply rating with margin',
     'The module has no power supply of its own', 'Settle the power plan before ordering.'),
    ('Fans', 'Frame size, thickness and mounting-hole pitch for the chosen fan option', 'Caliper', '140 / 120 / 80 / 180 mm frames to the pitches on sheet 5; thickness 25 (32 for 180)',
     'Front-plate fan slots and openings', 'Export the matching configuration; slots allow +/-1.75 mm.'),
    ('Fans', 'Fan screw length and thread type', 'Caliper', 'Penetration 7 to 8 mm into the plastic frame',
     'Fan screws through the 1.88 mm front plate', 'Change screw length.'),
    ('MCIO cables and plugs', 'Plug body size, cable diameter and bend radius', 'Caliper', 'Plug within 35 x 14 mm; cable bend fits the 140 x 33.9 mm entry',
     'Rear cable entry with the cap removed', 'Remove the base frame to pass larger plugs.'),
    ('SendCutSend quote', 'Bend count, flat size and hardware of every file against materials.csv', 'Quote page', 'Exact match', 'Every formed part', 'Do not order a part that SCS reads differently.'),
]


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:4])

"""Export SendCutSend quote files for the 5U module from a consolidated SendCutSend build.

Usage: python scripts/export_quote_files.py CONSOLIDATED OUTPUT

Writes one STEP per distinct custom sheet part of the `modular` (3 x 140 mm)
configuration, plus the fan carriers of the other two module
configurations, in local part coordinates. Also writes:
  quantities.csv  file, quantity per module and the recommended spares
  materials.csv   file, quantity, SCS material and gauge, finish, hardware per
                  hole diameter, expected bend count and flat size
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
SPARES = {'Upper_bank_toe_receiver_segment': 3, 'GPU_bracket_tapped_shelf': 1, 'Rear_MCIO_removable_folded_brush_cap': 1,
          'Crossbar_side_ledge': 2, 'Replacement_lid_adapter_with_undrilled_OEM_side_returns': 1, 'Tray_handhold': 1,
          'power_side_cable_restraint_angle': 1, 'signal_side_cable_restraint_angle': 1}
FINISH_LABEL = {'g90': 'G90 galvanized (no coating)', 'powder_coat': 'CRS + SCS powder coat'}


def hardware_summary(row):
    groups = collections.OrderedDict()
    for h in sorted(row['holes'], key=lambda h: h['diameter_mm']):
        if h['role'] in ('nut M3', 'nut M4', 'tap M3'):
            key = (h['diameter_mm'], h['role'])
            groups[key] = groups.get(key, 0) + 1
    return '; '.join(f'{d:g} mm: {role} x{n}' for (d, role), n in groups.items()) or 'none'


def main(source, out):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.step'):
        old.unlink()
    assert fabricator.of_package(source / 'modular') == 'sendcutsend', 'Export from a --fabricator sendcutsend build'
    rows = []
    for variant in ('modular', 'modular-120-80', 'modular-180'):
        index = json.loads((source / variant / 'parts-index.json').read_text())
        parts = {p['name']: p for p in load(source / variant)}
        counts = collections.Counter(r['step_part'] for r in index)
        for step_part, quantity in counts.items():
            r = next(r for r in index if r['step_part'] == step_part)
            p = parts[r['part']]
            if p['name'].startswith('Stock_hex_') or p['group'] == 'printed_adapter':
                continue
            if variant != 'modular' and not p['name'].startswith('Upper_module_front_carrier_'):
                continue
            check = analyze(p)
            assert not check['violations'], (step_part, check['violations'])
            finish = p.get('scs_finish', 'g90')
            # The shared library prefixes module parts whose names a 9U part already uses.
            base = step_part[len('modular_'):] if step_part.startswith('modular_') else step_part
            name = base + '.step'
            shutil.copy2(source / r['file'][3:], out / name)
            rows.append(dict(file=name, quantity=quantity, spares=SPARES.get(base, 0),
                             scs_material_and_gauge=f"{'G90 galvanized steel' if finish == 'g90' else 'Mild steel, cold rolled'} {check['gauge']} ({check['thickness_mm']:g} mm)",
                             finish=FINISH_LABEL[finish], hardware_per_hole_diameter=hardware_summary(check),
                             expected_bend_count=check['bend_count'], flat_size_mm=' x '.join(f'{v:.1f}' for v in check['flat_size_mm']),
                             configuration=variant))
    with (out / 'quantities.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['file', 'quantity', 'recommended_spares', 'order_quantity'])
        for r in rows:
            w.writerow([r['file'], r['quantity'], r['spares'], r['quantity'] + r['spares']])
    with (out / 'materials.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['file', 'quantity', 'scs_material_and_gauge', 'finish', 'hardware_per_hole_diameter', 'expected_bend_count', 'flat_size_mm', 'configuration'])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})
    shutil.copy2(source / 'modular' / 'scs-stackups.json', out / 'scs-stackups.json')
    shutil.copy2(source / 'modular' / 'sendcutsend-checks.json', out / 'sendcutsend-checks.json')
    with (out / 'pre-order-measurement-checklist.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['item', 'measure', 'tool', 'acceptable_range', 'fits_that_depend_on_it', 'if_out_of_range'])
        w.writerows(CHECKLIST)
    print(len(rows), 'quote files written to', out, flush=True)


# Every module dimension that depends on a physical part not yet measured.
CHECKLIST = [
    ('RM53-502 chassis', 'Inner wall span at the lid line, front, middle and rear', 'Inside caliper or 500 mm caliper', '435.6 to 438.5 mm',
     'Adapter returns (435 mm over the return faces)', 'Below 435.6: do not order the adapter; widen the gap in sendcutsend.py. Above: shim the returns.'),
    ('RM53-502 chassis', 'Wall thickness and wall-top height above the chassis floor', 'Caliper, height gauge', '1.0 to 2.0 mm; tops level within 0.5 mm',
     'Adapter ring seating and gasket', 'Adjust the gasket thickness.'),
    ('RM53-502 chassis', 'OEM lid screw positions on both walls (transfer from the removed lid)', 'Transfer punch, scale', 'Any, at least 6 mm below the wall top',
     'Adapter returns are blank and drilled on assembly', 'None needed; drill on assembly.'),
    ('RM53-502 chassis', 'Rear fan-cage depth and height behind the 485 mm body', 'Tape, square', 'Cage top below Z220 (module floor) in module coordinates',
     'Rear cap and lid envelope (cap reaches Y503.4)', 'Keep the cap above the cage or remove the cap during installation.'),
    ('Rack and rails', 'Rail hole spacing across the rack (EIA 465.1 mm) and hole type', 'Tape, caliper', '465.1 +/- 1.0 mm; square holes with M6 cage nuts',
     'Rack-ear slots (-0.45 / +0.7 mm) plus cage-nut float', 'Ream the ear slots outward or use floating cage nuts.'),
    ('Rack and rails', 'Rail or shelf inner-member width and the module side-wall holes at Z233.5', 'Caliper', 'Rail screw tips must stop 1.0 mm short of the bearing-frame flanges',
     'Bearing-frame flanges behind the wall rail holes at Y240 / Y380', 'Use shorter rail screws or spacers.'),
    ('Miwin MG-SW510B backplane', 'Six mounting-hole positions and diameters', 'Caliper on the board, or supplier drawing', 'Holes 3.2 to 3.5 mm',
     'Printed adapter insert pilots only', 'Reprint the adapters; no sheet-metal change.'),
    ('Miwin MG-SW510B backplane', 'Socket pitch (20.32 / 40.64) and the first-socket offset from the mounting holes', 'Pin gauge in the slots, caliper',
     'Cumulative pitch error under +/-0.1 mm over 406.4 mm; offset within +/-1.0 mm of the model', 'Shelf taps (+/-1.0 float), apertures (+/-1.5 cartridge shift), toe comb (self-aligning)',
     'If the offset exceeds 1 mm, change the printed adapter hole pattern.'),
    ('GPU brackets (each model)', 'Toe tab width, thickness and position from the screw notch', 'Caliper', 'Width 10.19 +/- 0.02; thickness 0.86 +/- 0.05; position +/- 0.1',
     'Toe comb: 0.6 lateral and 0.44 fore-aft clearance', 'Order the spare comb segments with notches opened 0.2 mm in sendcutsend.py.'),
    ('GPU brackets (each model)', 'Screw-notch width and the I/O opening width', 'Caliper', 'Notch at least 4.2 mm; I/O opening at most 12.06 mm wide',
     'Shelf tap alignment (+/-0.71 notch play) and 15 mm rear apertures', 'Use a bracket with a wider notch or shift the cartridge.'),
    ('GPU cards', 'Card length to the bracket and power-plug position', 'Tape', 'Card nose at Y200.4 or rearward; plugs below Z303.6',
     'Crossbar clearance (34.7 mm to the noses) and handholds', 'Re-check the crossbar position.'),
    ('Fans', 'Frame size, thickness and mounting-hole pitch for the chosen fan option', 'Caliper', '140 / 120 / 80 / 180 mm frames to the pitches on sheet 5; thickness 25 (32 for 180)',
     'Carrier fan holes and openings', 'Use the matching carrier; slots allow 2.5 mm.'),
    ('Fans', 'Fan screw length and thread type', 'Caliper', 'Penetration 7 to 8 mm into the plastic frame',
     'Fan screws through the 1.88 mm carrier', 'Change screw length.'),
    ('MCIO cables and plugs', 'Plug body size, cable diameter and bend radius', 'Caliper', 'Plug within 35 x 14 mm; cable bend fits the 140 x 33.9 mm entry',
     'Rear cable entry with the cap removed', 'Remove the base frame to pass larger plugs.'),
    ('SendCutSend stock', 'Actual sheet thickness of each gauge on arrival (not published)', 'Micrometer', '.048 1.17-1.27; .059 1.45-1.55; .074 1.83-1.93 mm',
     'All flange-to-wall gaps and slot fits', 'Shim per the stack report.'),
]


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))

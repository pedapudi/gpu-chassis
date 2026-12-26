"""Worst-case tolerance stacks for the critical fits of the SendCutSend module.

Usage: python scripts/validate_scs_stackups.py PACKAGE/VARIANT [...]

Writes scs-stackups.json. Nominal clearances come from the package geometry.
Each contributor is a published SendCutSend tolerance (cut, bend angle,
bend-to-edge, nut hole), a fastener clearance, the maximum powder-coat
thickness on each coated face of the parts actually ordered with powder coat,
or a supplier value that the pre-order measurement checklist must confirm.
A fit passes when its worst-case clearance stays positive, or when the
listed adjustment covers the worst-case offset.
Sources: sendcutsend.com/faq/what-is-your-cut-tolerance (cut),
sendcutsend.com/guidelines/bending (bend angle, bend-to-edge),
sendcutsend.com/guidelines/hardware (nut holes) and
sendcutsend.com/guidelines/powder-coating (coating per side).
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad_source'))
from manufacturing_revision import load
from sheetmetal import bounds
import fabricator as fab
import sendcutsend as scs

T = fab.TOLERANCES
CUT_S, CUT_L = T['cut_small_mm'], T['cut_large_mm']
BEND = T['bend_to_edge_mm']
ANGLE = math.tan(math.radians(T['bend_angle_deg']))


def angle(length):
    """Offset at `length` from a bend for the published bend-angle tolerance."""
    return round(length * ANGLE, 4)


class Stack:
    def __init__(self, parts):
        self.parts = {p['name']: p for p in parts}
        self.rows = []

    def coat(self, name):
        p = self.parts.get(name)
        return fab.DESIGN_COATING_PER_FACE_MM if p and p.get('scs_finish') == 'powder_coat' else 0.

    def b(self, name):
        return bounds(self.parts[name]['shape'])

    def fit(self, name, nominal, contributors, need=0., adjustment=None, unverified=(), note=''):
        total = round(sum(abs(v) for _, v in contributors), 4)
        worst = round(nominal - total, 4)
        adjust = adjustment['range_mm'] if adjustment else 0.
        ok = worst >= need - 1e-9 or (adjustment is not None and total <= nominal - need + adjust + 1e-9)
        row = dict(fit=name, nominal_mm=round(nominal, 4), contributors=[dict(source=s, plus_minus_mm=round(v, 4)) for s, v in contributors],
                   worst_case_sum_mm=total, worst_case_clearance_mm=worst, required_mm=need, passed=ok)
        if adjustment:
            row['adjustment'] = adjustment
        if unverified:
            row['depends_on_measurement'] = list(unverified)
        if note:
            row['note'] = note
        self.rows.append(row)
        return row


def run(folder):
    parts = load(folder)
    report = json.loads((folder / 'manufacturing-changes.json').read_text())
    assert fab.from_report(report) == 'sendcutsend', 'SendCutSend module package required'
    s = Stack(parts)
    c = s.coat
    body, tray_name, plate = 'Upper_module_U_body_with_cable_passages', 'GPU_tray_two_side_bends', next(n for n in s.parts if n.startswith('Upper_module_front_carrier_'))
    shelf, frame, cover = 'GPU_bracket_tapped_shelf', 'Fixed_rear_mesh_frame', 'Front_full_face_mesh_clamping_frame'
    returns_rear, shelf_rear, frame_tip = s.b(scs.PANEL)[4], s.b(shelf)[4], s.b(frame)[1]
    tail_front = min(s.b(n)[1] for n in s.parts if n.startswith('Rear_mesh_rivet_'))
    cap = s.parts['Rear_MCIO_removable_folded_brush_cap']['shape']
    cap_tongue = max(v.X for v in cap.Vertices() if v.Y < scs.FRAME_REAR)
    # Cartridge fore-aft position: panel clamped to the rear sill, sill riveted to the floor.
    sill_y = [('sill rivet holes (cut)', CUT_L), ('rivet 3.2 in 3.3', .05), ('sill bend to web face (bend-to-edge)', BEND)]
    frame_y = [('wall hole position (cut)', CUT_L), ('wall hole 4.5 on M3', .75)]
    face_y = frame_y + [('frame tap from the side bend (bend-to-edge)', BEND)]
    s.fit('Cartridge side returns to rear-frame flange tips (Y, vertical lift)', frame_tip - returns_rear,
          sill_y + frame_y + [('flange tip from its tapped hole (cut)', CUT_L), ('panel return length (bend-to-edge)', BEND), ('coating, frame and panel', c(frame) + c(scs.PANEL))])
    s.fit('Rear-mesh rivet tails to cartridge returns (Y, vertical lift)', tail_front - returns_rear, sill_y + face_y + [('panel return length (bend-to-edge)', BEND)])
    s.fit('Shelf rear leg to rear-frame lip (Y, vertical lift)', frame_tip - shelf_rear, sill_y + face_y + [('lip length (bend-to-edge)', BEND), ('shelf rear-leg bend (bend-to-edge)', BEND), ('coating', c(shelf) + c(frame))])
    # Card position. The print is made and positioned last, from the assembled steel and the measured board.
    s.fit('Bracket shelf height to seated cards (Z)', 0.,
          [('bracket flange height on the card (PCIe CEM)', .25), ('print height', .2), ('measurement for the print', .1),
           ('tray height: angle nuts to top face (bend-to-edge)', BEND), ('angle wall holes (cut) and 3.4 on M3', CUT_S + .2), ('sill nut height (bend-to-edge)', BEND)],
          adjustment=dict(type='panel slots', range_mm=2., detail='Panel and shelf slide together on 7 mm tray slots and 8 mm sill slots. Seat the cards, press the shelf onto the brackets, then tighten.'))
    s.fit('Shelf tap to GPU bracket screw notch (X, per bracket)', (4.42 - 3.) / 2,
          [('tap position on the shelf (cut, part > 12 in)', CUT_L), ('socket pitch on the backplane (measure)', .1), ('bracket notch on the card (measure)', .1),
           ('shelf flange and panel ear (bend-to-edge)', 2 * BEND)],
          adjustment=dict(type='print position', range_mm=.75, detail='The print moves +/-0.75 on its 4.5 mm holes before it is tightened.'), unverified=('Miwin socket positions', 'GPU bracket screw-notch position'))
    s.fit('Tray toe notch to GPU bracket toe (X, per side)', (scs.TOE_NOTCH - 10.19) / 2,
          [('notch position on the tray (cut, part > 12 in)', CUT_L), ('notch width / 2 (cut)', CUT_S / 2), ('toe position on the card (PCIe CEM)', .25), ('socket position (measure)', .1),
           ('print left off nominal to suit the shelf', .75)], unverified=('GPU bracket toe width and position',))
    s.fit('Rear apertures to GPU bracket I/O openings (X, per side)', (15. - 12.06) / 2,
          [('aperture position on the panel (cut, part > 12 in)', CUT_L), ('socket position on the backplane (measure)', .1), ('bracket on the card (measure)', .1),
           ('print left off nominal to suit the shelf', .75)], unverified=('Miwin socket and mounting-hole positions', 'GPU bracket I/O opening'))
    # Screw joints. A free-floating part removes the common offset; the pitch error remains.
    s.fit('Rear panel slot to tray tap (X)', (4. - 3.) / 2, [('tap pitch on the tray (cut, part > 12 in), after centering', CUT_L / 2), ('slot pitch on the panel, after centering', CUT_L / 2), ('coating in the slot', c(scs.PANEL))])
    s.fit('Rear panel slot to sill nut (X)', (5.5 - 4.) / 2, [('nut position on the sill (cut)', CUT_L), ('slot position on the panel (cut)', CUT_L), ('nut hole +0.08', T['hardware_hole_plus_mm']), ('coating in the slot', c(scs.PANEL))])
    s.fit('Tray hold-down slot to side-angle nut (X, per side)', (6. - 4.) / 2, [('wall position (bend-to-bend / 2)', BEND), ('angle nut from its bend (bend-to-edge)', BEND), ('tray slot pitch / 2 (cut)', CUT_L / 2)])
    s.fit('Shelf tab in the panel return slot (Z, below the tab)', .6, [('slot height against the web top (cut, part > 12 in)', CUT_L), ('coating', c(shelf) + c(scs.PANEL))])
    s.fit('Front plate slot to corner-angle tap (X)', (6.4 - 3.) / 2, [('wall position (bend-to-bend / 2)', BEND), ('wall angle at the lower screws (1 deg)', angle(15.)), ('angle tap from its bend (bend-to-edge)', BEND), ('slot pitch on the plate / 2', CUT_L / 2), ('coating', c(plate) + c(body))],
          note='Higher up, the walls flex to the plate at about 2 N/mm.')
    s.fit('Front plate slot to corner-angle tap (Z)', .2 + .2, [('tap pitch on the angle (cut)', CUT_S), ('slot pitch on the plate (cut)', CUT_L)], note='The plate floats in Z; each angle also floats 0.2 on its wall screws.')
    s.fit('Rear frame tap to wall hole (Z)', (4.5 - 3.) / 2, [('wall hole pitch (cut)', CUT_S), ('frame tap pitch (cut)', CUT_S), ('left to right wall height / 2 (bend-to-edge)', BEND)])
    s.fit('Rear frame face level with the wall ends (Y)', 0., [('wall hole to wall end (cut)', CUT_L), ('frame tap from the side bend (bend-to-edge)', BEND)],
          adjustment=dict(type='wall holes', range_mm=.75, detail='The 4.5 mm wall holes let the frame move +/-0.75. Hold a straightedge across the wall ends, bring the face up to it, then tighten.'))
    s.fit('Cable-cap flange in the entry notch (X, per side)', scs.ENTRY_X[1] - cap_tongue,
          [('notch edge on the frame (cut, part > 12 in)', CUT_L), ('cap nut position on the frame (cut)', CUT_L), ('cap hole 3.4 on M3', .2), ('flange edge from the cap hole (cut)', CUT_S),
           ('coating, frame and cap', c(frame) + c('Rear_MCIO_removable_folded_brush_cap'))])
    s.fit('Rear frame flange to wall (X, per side)', .3, [('wall position (bend-to-bend / 2)', BEND), ('frame width (bend-to-bend / 2)', BEND), ('coating', c(frame) + c(body))],
          adjustment=dict(type='wall flex', range_mm=1., detail='The walls here are 150 to 215 mm above the floor and yield about 1 mm per 2 N; the screws close or open the gap.'))
    s.fit('Lid front edge to front plate (Y)', s.b('Upper_module_lid_with_rear_tabs')[1] - s.b(plate)[4],
          [('lid length (bend-to-edge)', BEND), ('wall-end position (cut)', CUT_L), ('frame face set level with the wall ends', .25), ('corner angle on the wall (cut) and 3.4 on M3', CUT_L + .2), ('corner angle bend (bend-to-edge)', BEND), ('coating', c(plate) + c('Upper_module_lid_with_rear_tabs'))],
          note='Set the frame face level with the wall ends before tightening its screws.')
    contributors = [('U-body bend position, per side (bend-to-bend / 2)', BEND), ('wall angle at the guide screws (1 deg)', angle(10.)), ('lid bend position, per side', BEND),
                    ('lid return angle at the guide screws (1 deg)', angle(10.)), ('coating', c(body) + c('Upper_module_lid_with_rear_tabs'))]
    s.fit('Lid return to wall at the guide screws (X, per side, no interference)', scs.LID_GAP, contributors)
    # Lid height: the lid hangs on its guide screws; parts behind it must stay below its underside while it slides.
    lid_low = [('guide-screw hole Z in the wall (cut + floor bend)', CUT_L + BEND), ('L-slot Z in the lid return (cut + lid bend)', CUT_L + BEND),
               ('slot 3.4 on a 3.0 screw', .2), ('coating, lid', c('Upper_module_lid_with_rear_tabs'))]
    entry_top = max(s.b('Rear_MCIO_removable_folded_brush_cap')[5], s.b('Rear_MCIO_lower_U_frame_140x35_entry')[5])
    s.fit('Lid underside to cable-entry cap and base (Z, 10 mm slide)', scs.LID_UNDERSIDE - entry_top,
          lid_low + [('cap screw slot 3.4 on M3 and nut position', .2 + CUT_L), ('cap bend to screw hole (bend-to-edge)', BEND),
                     ('rear frame Z on its return screws', BEND + CUT_L), ('coating, cap', c('Rear_MCIO_removable_folded_brush_cap'))])
    s.fit('Lid underside to rear frame and body returns (Z)', scs.LID_UNDERSIDE - scs.FRAME_TOP,
          lid_low + [('rear frame / return top (cut + bend)', CUT_L + BEND), ('coating, frame', c('Fixed_rear_mesh_frame'))])
    s.fit('Lid rear-tab slot to retention nut (Z)', 3.3,
          [('lid Z on the guide screws', sum(v for _, v in lid_low)), ('tab slot from the tab bend (bend-to-edge)', BEND), ('retention nut Z on the frame', CUT_L + BEND + CUT_L)])
    s.fit('Lid guide-screw engagement with the lid pushed against the far wall (X)', 8. - (1.5 + 2 * scs.LID_GAP),
          [('lid width (bend-to-bend)', 2 * BEND), ('U-body wall spacing at the guide screws (bend-to-bend)', 2 * BEND), ('lid return angles at 10 mm', 2 * angle(10.))],
          note='Each M3 x 8 guide screw ends 8 mm inside the wall face, so it still crosses the return when the lid floats fully to the other side.')
    s.fit('Lid L-slot leg past the seated guide screw (Y)', 1.5,
          [('slot Y on the lid (cut, part > 12 in)', CUT_L), ('guide-screw hole Y on the wall', CUT_L), ('lid tab to frame face', BEND + c('Upper_module_lid_with_rear_tabs'))],
          note='The rear tabs always reach the frame before a guide screw reaches the slot end.')
    # Crossbar and ledges.
    s.fit('Crossbar top slot to ledge nut (X along the bar)', 2.5,
          [('bar length / slot positions (cut, part > 12 in)', CUT_L), ('ledge nut from ledge bend (bend-to-edge)', BEND),
           ('U-body wall spacing at the crossbar, held by the front plate (per side)', BEND + .25), ('ledge flange angle at the wall nuts', angle(20.))],
          note='Slots 4.5 x 9.5 give +/-2.5 along the bar; the M4 screw has 0.25 radial clearance across it. The front plate, the lid returns and the '
               'crossbar itself hold the wall tops, so the free-wall bend angle does not apply here.')
    s.fit('Ledge nut to crossbar slot (Y across the bar)', .25,
          [('ledge Y on its wall screws (slots)', 0.), ('crossbar hole Y from its leg bends', BEND)],
          adjustment=dict(type='ledge wall slots', range_mm=1.0, detail='4.5 x 6.5 horizontal wall slots let each ledge move +/-1 in Y; fit the bar, then tighten the ledges.'))
    s.fit('Crossbar legs straddling a ledge (Y, per side)', 1.8,
          [('crossbar leg bends, per side', BEND), ('leg angle at 17 mm', angle(17.)), ('ledge width (cut)', CUT_S), ('coating, bar and ledge', c('Removable_chassis_crossbar') + c('Crossbar_side_ledge_left'))],
          note='The ledge is centered between the legs when its wall screws are tightened.')
    # Rack face and front cover.
    s.fit('Rack slot to EIA rail hole (X, per side)', (9.5 - 6.) / 2, [('slot position on the plate (cut, part > 12 in)', CUT_L), ('coating in the slot', c(plate)), ('EIA rail hole spacing, per side (measure)', .8)], unverified=('rack rail hole spacing',))
    s.fit('Front-cover frame hole to standoff (radial)', (5.5 - 4.) / 2,
          [('frame hole position (cut, part > 12 in)', CUT_L), ('standoff position (cut, part > 12 in)', CUT_L), ('standoff hole +0.08', T['hardware_hole_plus_mm']), ('coating in the frame hole', c(cover))])
    passed = all(r['passed'] for r in s.rows)
    result = dict(configuration=folder.name, finish=report['fabricator']['finish'],
                  tolerances=dict(cut_parts_under_12in_mm=CUT_S, cut_parts_over_12in_mm=CUT_L, bend_angle_deg=T['bend_angle_deg'],
                                  bend_to_edge_mm=BEND, hardware_hole_plus_mm=T['hardware_hole_plus_mm'],
                                  powder_coat_per_face_mm=list(fab.POWDER_COAT['per_side_mm']),
                                  sources=['https://sendcutsend.com/faq/what-is-your-cut-tolerance/', 'https://sendcutsend.com/guidelines/bending/',
                                           'https://sendcutsend.com/guidelines/hardware/', 'https://sendcutsend.com/guidelines/powder-coating/'],
                                  not_published='SCS does not publish nut-position or tapped-hole position tolerances; holes use the cut tolerance.'),
                  fits=s.rows, passed=passed,
                  method='Linear worst-case sum of absolute contributions. A fit passes with a positive worst-case clearance, or when its adjustment range covers the shortfall.')
    (folder / 'scs-stackups.json').write_text(json.dumps(result, indent=2))
    for r in s.rows:
        print('ok  ' if r['passed'] else 'FAIL', r['fit'], 'nominal', r['nominal_mm'], 'worst', r['worst_case_clearance_mm'], flush=True)
    print(folder.name, 'tolerance stacks', 'passed' if passed else 'FAILED', flush=True)
    return result


if __name__ == '__main__':
    rows = [run(Path(a)) for a in sys.argv[1:]]
    if not all(r['passed'] for r in rows):
        raise SystemExit(1)

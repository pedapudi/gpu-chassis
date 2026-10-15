"""Worst-case tolerance stacks for the critical fits of the SendCutSend module.

Usage: python scripts/validate_scs_stackups.py PACKAGE/VARIANT [...]

Writes scs-stackups.json. Nominal clearances come from the package geometry.
Each contributor is a published SendCutSend tolerance (cut, bend angle,
bend-to-edge, nut hole), a fastener clearance, the maximum powder-coat
thickness on each coated face of the parts actually ordered with powder coat,
or a supplier value that the pre-order measurement checklist must confirm.
A fit passes when its worst-case clearance stays positive, or when the
listed adjustment (slot, float or shim range) covers the worst-case offset.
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
    cart = [p for p in parts if p['moving'] and p['role'] != 'clearance' and p['group'] not in ('fasteners', 'board_alternatives')]
    returns_rear = s.b(scs.PANEL)[4]
    shelf_rear = s.b('GPU_bracket_tapped_shelf')[4]
    frame_front = s.b('Fixed_rear_mesh_frame')[1]
    nut_front = min(s.b(n)[1] for n in s.parts if n.startswith('Rear_frame_SCS_nut_M3_'))
    tip_front = min(s.b(n)[1] for n in s.parts if n.startswith('Rear_frame_M3x6_'))
    # Cartridge Y location: hold-downs in slotted tray holes on bearing-frame nuts; the panel on its side screws.
    y_chain = [('U-body wall hole positions (cut, part > 12 in)', CUT_L), ('wall-hole clearance, M3 in 3.4', .2),
               ('panel return nut hole to return end (cut)', CUT_S)]
    frame_chain = [('U-body return bend to frame face (bend-to-edge)', BEND), ('U-body return length (cut)', CUT_L)]
    s.fit('Cartridge side returns to rear frame (Y, vertical lift)', frame_front - returns_rear,
          y_chain + frame_chain + [('panel return flange length (bend-to-edge)', BEND), ('coating, frame front face', c('Fixed_rear_mesh_frame')),
                                   ('coating, panel return end', c(scs.PANEL))])
    s.fit('Tapped shelf rear leg to rear frame (Y)', frame_front - shelf_rear,
          y_chain + frame_chain + [('shelf notch to panel tab (cut)', CUT_S), ('shelf rear-leg bend (bend-to-edge)', BEND),
                                   ('coating, shelf', c('GPU_bracket_tapped_shelf')), ('coating, frame', c('Fixed_rear_mesh_frame'))])
    s.fit('Rear-frame nut bodies to cartridge (Y)', nut_front - returns_rear,
          y_chain + frame_chain + [('panel return flange length (bend-to-edge)', BEND), ('nut seating, hole +0.08', fab.TOLERANCES['hardware_hole_plus_mm'])],
          note='The four screws replace the original blind rivets, whose 4.6 mm tails left 0.4 mm at worst.')
    s.fit('Rear-frame screw tips to shelf plate (Y, where X overlaps)', tip_front - shelf_rear,
          y_chain + frame_chain + [('shelf position', CUT_S + BEND)])
    # Toe comb: segments float in X; the stack is the residual on one notch after self-centering.
    comb = 'Upper_bank_toe_receiver_1'
    allowance = report['fabricator'].get('design_coating_allowance_mm', {})
    lateral = (10.79 + 2 * allowance.get(comb, 0.) - 2 * c(comb) - 10.19) / 2
    s.fit('Toe comb lateral clearance per side (0.6 total nominal)', lateral,
          [('notch position on a segment under 12 in (cut)', CUT_S), ('notch width / 2 (cut)', CUT_S / 2),
           ('bracket toe position on the card (PCIe CEM; measure)', .1)],
          adjustment=dict(type='self-aligning segment', range_mm=1.0, detail='Each 141 mm segment slides +/-1 in its 7 mm panel slots and 12 mm tray slots, so the segment offset is removed.'),
          need=0., unverified=('GPU bracket toe width and position',))
    fore_aft = 1.3 + 2 * allowance.get(comb, 0.) - c(comb) - c(scs.PANEL) - .86
    s.fit('Toe comb fore-aft clearance (0.44 nominal)', fore_aft,
          [('notch depth (cut)', CUT_S), ('bracket toe thickness (measure)', .05)], unverified=('GPU bracket toe thickness',),
          note='Segment teeth bear on the panel face; the tray slots are 0.5 oversize in Y so they do not set the comb position.')
    # GPU bracket screws: shelf floats +/-1.5 in X on the panel tabs; bracket screw notch 4.42 on an M3 screw.
    s.fit('Shelf tap to GPU bracket screw notch (X, per bracket)', (4.42 - 3.) / 2,
          [('tap position on the shelf (cut, part > 12 in)', CUT_L), ('socket pitch on the backplane (measure)', .1), ('bracket notch on the card (measure)', .1)],
          adjustment=dict(type='shelf float', range_mm=1.0, detail='Shelf notches 8.2 wide on 6 mm panel tabs: slide the shelf to the bracket pattern, then fit the screws.'),
          unverified=('Miwin socket positions', 'GPU bracket screw-notch position'))
    s.fit('Rear apertures to GPU bracket I/O openings (X, per side)', (15. - 12.06) / 2,
          [('aperture position on the panel (cut, part > 12 in)', CUT_L), ('panel position on its side screws', .2 + CUT_L), ('socket position on the backplane (measure)', .1),
           ('backplane on adapter spacers, M3 in 3.2', .1), ('printed adapter on tray, M3 in 3.4', .2), ('bracket on the card (measure)', .1)],
          adjustment=dict(type='cartridge X shift', range_mm=1.5, detail='Slotted tray hold-down holes let the cartridge move +/-1.5 to center the brackets before tightening.'),
          unverified=('Miwin socket and mounting-hole positions', 'GPU bracket I/O opening'))
    # Inserts between the walls: worst case must not interfere; the remaining gap is shimmed.
    wall_bend = 2 * BEND / 2   # each wall's floor bend relative to the other, per side
    for name, part, gap, h, d, shims in (
            ('Bearing frame side flange to wall', 'Cartridge_bearing_frame', scs.INSERT_GAP, 10.2, 10., True),
            ('Fan carrier return to wall', next(n for n in s.parts if n.startswith('Upper_module_front_carrier_')), scs.INSERT_GAP, 3.5, 20., True),
            ('Lid return to wall at the guide screws', 'Upper_module_lid_with_rear_tabs', scs.LID_GAP, 10., 10., False),
            ('Cartridge rear-panel return to wall', scs.PANEL, scs.CARTRIDGE_RETURN_GAP, 30., 16., False)):
        contributors = [('U-body bend position, per side (bend-to-bend / 2)', wall_bend), ('wall angle at the joint height (1 deg)', angle(h)),
                        ('part bend position, per side (bend-to-bend / 2)', BEND), ('flange angle at the joint (1 deg)', angle(d)),
                        ('coating, wall', c('Upper_module_U_body_with_cable_passages')), ('coating, part', c(part))]
        row = s.fit(name + ' (X, per side, no interference)', gap, contributors)
        if shims:
            row['adjustment'] = dict(type='shim washers', range_mm=round(gap + row['worst_case_sum_mm'], 3),
                                     detail='Fit 0.5 mm M3 washers (90965A130) between wall and flange where the measured gap exceeds 0.5 mm.')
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
           ('U-body wall spacing at the crossbar, held by the shimmed fan carrier (per side)', BEND + .25), ('ledge flange angle at the wall nuts', angle(20.))],
          note='Slots 4.5 x 9.5 give +/-2.5 along the bar; the M4 screw has 0.25 radial clearance across it. The fan carrier, the lid returns and the '
               'crossbar itself hold the wall tops, so the free-wall bend angle does not apply here.')
    s.fit('Ledge nut to crossbar slot (Y across the bar)', .25,
          [('ledge Y on its wall screws (slots)', 0.), ('crossbar hole Y from its leg bends', BEND)],
          adjustment=dict(type='ledge wall slots', range_mm=1.0, detail='4.5 x 6.5 horizontal wall slots let each ledge move +/-1 in Y; fit the bar, then tighten the ledges.'))
    s.fit('Crossbar legs straddling a ledge (Y, per side)', 1.8,
          [('crossbar leg bends, per side', BEND), ('leg angle at 17 mm', angle(17.)), ('ledge width (cut)', CUT_S), ('coating, bar and ledge', c('Removable_chassis_crossbar') + c('Crossbar_side_ledge_left'))],
          note='The ledge is centered between the legs when its wall screws are tightened.')
    # Rack ears and the front cover.
    s.fit('Rack-ear slot to EIA rail hole (X, per ear)', .45,
          [('U-body outer width at the ears, per side', BEND), ('ear bend to slot (bend-to-edge)', BEND), ('coating, ear and wall', c('Screw_mounted_rack_ear_left') + c('Upper_module_U_body_with_cable_passages'))],
          adjustment=dict(type='ear slot and cage-nut float', range_mm=round(.45 + 1.0, 3), detail='Slots give -0.45 / +0.7; M6 cage nuts float about +/-1 in 9.5 mm square holes (verify on the rack).'),
          unverified=('rack rail hole spacing and cage-nut float',))
    s.fit('Front-cover frame hole to carrier nut (radial)', (4.5 - 3.) / 2,
          [('frame hole position (cut, part > 12 in)', CUT_L), ('carrier nut position (cut, part > 12 in)', CUT_L), ('nut hole +0.08', T['hardware_hole_plus_mm']),
           ('coating in the frame hole', c('Front_full_face_mesh_clamping_frame'))])
    # OEM adapter.
    s.fit('Adapter return to OEM wall (X, per side)', 1.,
          [('adapter bend position, per side', BEND), ('return angle at 16 mm', angle(16.)), ('coating, adapter', c('Replacement_lid_adapter_with_undrilled_OEM_side_returns'))],
          adjustment=dict(type='drill on assembly', range_mm=0., detail='Measure the RM53-502 inner wall span before ordering; the returns are transfer-drilled on assembly.'),
          unverified=('RM53-502 inner wall span (needs at least 435.6 mm)',))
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

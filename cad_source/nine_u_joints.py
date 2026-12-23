"""Joints of the one-piece 9U chassis, applied after the shared manufacturing passes.

Three rules set every joint:
- A part between the walls is one folded sheet, `GAP` clear of each wall. Its lowest wall screw is high enough for
  the 1.5 mm wall to close the gap; nothing is pulled in near the floor bend, where the wall is stiff.
- The cartridge rests on two angles, each fixed to its own wall, so the wall spacing does not matter there.
- The tray, not a separate comb or stiffener, carries the bracket-toe notches and the panel screws.
The tray, side angles and cover joint match the 5U module (sendcutsend.py). Exported assembly coordinates, millimeters.
"""
import cadquery as cq

from manufacturing_revision import add, clinch_shape, ADAPTER_FIXING_Y, PEM
from mounting_hardware import cyl, screw
from rear_closure import lid_slots
from sendcutsend import (ANGLE_WALL_Y, ANGLE_Y, HOLD_DOWN_X, HOLD_DOWN_Y, LARGE_FLANGE_RIVET, LARGE_FLANGE_TEXT, TOE_NOTCH, TRAY_SCREW_TEETH,
                         bx, cut_all, form, hx, obround, rivet_shape, screw_axes_x, standoff_shape, through_x)
from sheetmetal import bounds, fold

W, H = 440., 399.25
T = 1.5
GAP = .8
IN = T + GAP                    # outer face of every part that fits between the walls
DECK = 170.                     # tray underside and top of the side angles
CARRIER, LOWER = 'Front_fan_carrier_with_side_returns', 'Lower_rear_1p2mm_IO_eight_slots_exhaust_side_returns'
PANEL, TRAY = 'Full_width_twenty_one_slot_rear_with_side_returns', 'GPU_tray_two_side_bends'
BODY = 'U_shaped_body_1p5mm_two_longitudinal_bends'
CARRIER_T = 2.
CARRIER_SCREW_Z = (60., 148., 205., 290., 381.45)
CARRIER_SCREW_Y = 12.
REAR_SCREW_Y = 477.2
LOWER_SCREW_Z = 148.
PANEL_SCREW_Z = (205., 290.)
SLOT_HEAD_Z = (125.83, 140.01)  # bracket-head opening of the lower rear panel
ANGLE_WALL_Z = 158.
TRAY_SCREW_Z = 178.85
NOTCH_BOTTOM, FLANGE_TOP = 179.75, 185.55
LID_PINS = ((118.2, H - 10), (170., H - 10))
STANDOFF_TEXT = 'M4 x 6 self-clinching standoff (PEM SO-M4-6)'
SHELL_NOTE = f'Outer faces {GAP} inside each wall. '


class Chassis:
    def __init__(self, parts):
        self.parts = parts

    def get(self, name):
        return next(p for p in self.parts if p['name'] == name)

    def drop(self, *prefixes, host=None):
        self.parts[:] = [p for p in self.parts if not ((prefixes and p['name'].startswith(prefixes)) or (host and p.get('thread_host') == host and p['name'].startswith('PEM_')))]

    def nut(self, name, point, axis, thread, host, group='hardware', moving=False):
        """Self-clinching nut: `point` is the sheet face on the nut side, `axis` points into the sheet."""
        add(self.parts, name, clinch_shape(point, axis, thread), group, moving=moving, color='#b39451', catalog=PEM[thread]['stock'], thread_host=host)
        return name

    def screw(self, name, point, axis, thread, length, host, group='fasteners', moving=False):
        add(self.parts, name, screw(point, axis, thread, length), group, moving=moving, color='#304553', thread_host=host)

    def rivet(self, name, head, axis, grip, group):
        assert 1.6 <= grip <= 3.2, (name, grip)
        add(self.parts, name, rivet_shape(head, axis, grip, LARGE_FLANGE_RIVET), group, specification=LARGE_FLANGE_TEXT, catalog='')

    def wall_joint(self, label, y, z, inner, host, length, group='fasteners', moving=False, nut_group='hardware'):
        """One screw per wall into a self-clinching nut on the inner face of a return at X = `inner`."""
        for side, xw, xn, ax in (('left', 0., inner, 1), ('right', W, W - inner, -1)):
            nut = self.nut(f'PEM_M3_{label}_{side}_{y:g}_{z:g}', (xn, y, z), (-ax, 0, 0), 'M3', host if isinstance(host, str) else host[side], nut_group, moving)
            self.screw(f'{label}_M3x{length}_{side}_{y:g}_{z:g}', (xw, y, z), (ax, 0, 0), 'M3', length, nut, group, moving)


def body(c):
    """Move the wall holes to the new joints. The rear panel's holes become slots, so its shelf can follow the seated cards."""
    p = c.get(BODY); shape = p['shape']
    old = [(CARRIER_SCREW_Y, 22., 1.7), (REAR_SCREW_Y, 22., 1.7), (128.2, H - 10, 1.25), (455., H - 10, 1.25)]
    old += [(y, 158., 1.7) for y in (233.2, 343.2, 443.2)] + [(REAR_SCREW_Y, z, 1.7) for z in PANEL_SCREW_Z]
    for y, z, r in old:
        for x in (0., W - T):
            shape = shape.fuse(cyl(x, y, z, r + .01, T, (1, 0, 0)))
    tools = [through_x(CARRIER_SCREW_Y, CARRIER_SCREW_Z[0], 3.4)] + [through_x(y, ANGLE_WALL_Z, 3.4) for y in ANGLE_WALL_Y]
    tools += [through_x(y, z, 2.5) for y, z in LID_PINS]
    tools += [obround('x', (x, REAR_SCREW_Y, z), 7.4, 3.4, 'z') for z in PANEL_SCREW_Z for x in (0., W)]
    p['shape'] = cut_all(shape, tools)
    p['notes'] = p.get('notes', '').replace('Four diameter 3.4 rivet', 'Four slots 3.4 x 7.4 per chassis set the GPU rear panel height, +/-2. Four diameter 3.4 rivet')
    # The rack ears carry a 6.6 mm relief over each carrier screw head.
    for q in c.parts:
        if q['group'] == 'rack_ears':
            x = -3. if bounds(q['shape'])[0] < 0 else W
            q['shape'] = q['shape'].fuse(cyl(x, CARRIER_SCREW_Y, 22., 3.31, 3., (1, 0, 0))).cut(cyl(x - 1, CARRIER_SCREW_Y, CARRIER_SCREW_Z[0], 3.3, 5., (1, 0, 0))).clean()


def fan_carrier(c):
    """One 2 mm sheet: the fan plate and both side returns. The fan and radiator cuts are unchanged."""
    p = c.get(CARRIER); t = r = CARRIER_T
    centre = p['shape'].intersect(bx(22, -1, -1, W - 22, t, H + 1))
    ends = [bx(a, 0, 0, b, t, H) for a, b in ((IN, 22.01), (W - 22.01, W - IN))]
    returns = [bx(a, 0, 0, a + t, 20, H) for a in (IN, W - IN - t)]
    shape = form([centre] + ends + returns, [('z', (IN, 0), (1, 1)), ('z', (W - IN, 0), (-1, 1))], t, r)
    fixes = c.get('Stock_hex_perforated_mesh_cut_to_size')['mounting_holes_xz']
    fill = [cyl(x, 0, z, 2.2, t, (0, 1, 0)) for x, z in fixes]
    # Corner notches clear the body's floor bend and the lid.
    tools = [bx(a, -1, z0, b, 21, z1) for a, b in ((IN - 1, IN + 2 * t + .5), (W - IN - 2 * t - .5, W - IN + 1)) for z0, z1 in ((-1, 3), (H - 3, H + 1))]
    tools += [hx(x, 0, z, 7.14, 'y') for x, z in fixes] + [through_x(CARRIER_SCREW_Y, z, PEM['M3']['hole']) for z in CARRIER_SCREW_Z]
    p['shape'] = cut_all(shape.fuse(*fill), tools)
    for key in ('pieces', 'tapped', 'press_fit_holes', 'side_mounting_joints'):
        p.pop(key, None)
    p.update(thickness_mm=t, notes='One 2 mm steel sheet, R2 bends. ' + SHELL_NOTE + 'Ten M3 nuts in the returns take the wall screws; eight M4 x 6 standoffs, flanges on the fan side, '
             'carry the cover. Side and cover joints are common to all 9U fan plates.')
    c.drop('PEM_M3_' + CARRIER, 'Front_carrier_side_PEM_M3_', 'left_panel_M3x8_', 'right_panel_M3x8_')
    for z in CARRIER_SCREW_Z:
        c.wall_joint('Front_carrier', CARRIER_SCREW_Y, z, IN + t, CARRIER, 8)


def recut_mesh(mesh, points, radius):
    """Extrude the sheet again with larger holes at `points`, which all sit in its solid border; far faster than cutting it."""
    b = bounds(mesh); face = min((f for f in mesh.Faces() if f.geomType() == 'PLANE' and abs(f.normalAt().y) > .999), key=lambda f: f.Center().y)
    centre = lambda w: ((bounds(w)[0] + bounds(w)[3]) / 2, (bounds(w)[2] + bounds(w)[5]) / 2)
    keep = [w for w in face.innerWires() if not any(abs(centre(w)[0] - x) < .01 and abs(centre(w)[1] - z) < .01 for x, z in points)]
    assert len(keep) == len(face.innerWires()) - len(points)
    circles = [cq.Wire.makeCircle(radius, cq.Vector(x, b[1], z), cq.Vector(0, 1, 0)) for x, z in points]
    return cq.Solid.extrudeLinear(face.outerWire(), keep + circles, cq.Vector(0, b[4] - b[1], 0))


def front_cover(c, report):
    """The frame bears on eight standoffs; the mesh is cut back around them and riveted with large-flange rivets."""
    frame, mesh = c.get('Front_full_face_mesh_clamping_frame'), c.get('Stock_hex_perforated_mesh_cut_to_size')
    seat = CARRIER_T - 6.; shift = seat - bounds(frame['shape'])[4]
    fixes, rivets = mesh['mounting_holes_xz'], frame['rivet_holes_xz']
    frame['shape'] = cut_all(frame['shape'].translate((0, shift, 0)), [hx(x, 0, z, 5.5, 'y') for x, z in fixes])
    mesh['shape'] = recut_mesh(mesh['shape'].translate((0, shift, 0)), fixes, 4.5)
    mesh['mounting_hole_diameter_mm'] = 9.
    front, back = bounds(frame['shape'])[1], bounds(mesh['shape'])[4]
    frame['notes'] = ('1.5 mm steel, flat; outer corners R12, opening corners R8. Twelve large-flange blind rivets hold the stock mesh with no washers. '
                      'Eight diameter 5.5 holes seat on the M4 standoffs; eight M4 x 6 screws remove the finished cover.')
    c.drop('Front_cover_metric_', 'Front_cover_M3_large_washer_', 'Front_cover_rivet_', 'Front_frame_M3x12_')
    for i, (x, z) in enumerate(rivets, 1):
        c.rivet(f'Front_cover_rivet_{i}', (x, back, z), (0, -1, 0), back - front, 'intake_grilles')
    for x, z in fixes:
        name = f'Front_cover_standoff_M4_{x:g}_{z:g}'
        add(c.parts, name, standoff_shape((x, CARRIER_T, z), (0, -1, 0)), 'intake_fasteners', color='#b39451', specification=STANDOFF_TEXT, catalog='', thread_host=CARRIER)
        c.screw(f'Front_frame_M4x6_{x:g}_{z:g}', (x, front, z), (0, 1, 0), 'M4', 6, name, 'intake_fasteners')
    report['front'].update(mesh_gap_mm=round(-back, 4), spacer_length_mm=None, spacer_catalog=None, cover_screw='M4 x 6', carrier_thickness_mm=CARRIER_T,
                           mesh_back_to_carrier_mm=round(-back, 4), front_projection_mm=round(-front, 4))
    report['riveted_front_cover'].update(rivet=LARGE_FLANGE_TEXT, washer=None, grip_stack_mm=round(back - front, 4), allowed_grip_mm=[1.6, 3.2],
        inward_projection_from_mesh_mm=1.1, rivet_head_to_carrier_mm=round(-back - 1.1, 4),
        installation='Set each rivet from the mesh side through mesh and frame, with the cover off the chassis. The formed tail faces outside.',
        qualification='Check the grip and the formed tail on a coupon before riveting the cover.')


def lower_rear(c):
    """One 1.2 mm sheet: I/O web, two side returns and a foot spot welded to the floor. Only the high side screws remain."""
    p = c.get(LOWER); t = r = 1.2; y0, y1, top = 469., 485., 168.5
    flat = IN + t + r + .05     # just inside the bend tangent; every slot opening beyond it is kept as drawn
    centre = p['shape'].intersect(bx(flat, y0 - 2, 6, W - flat, y0 + t, top + 1))
    web = [bx(IN, y0, T, flat + .01, y0 + t, top), bx(W - flat - .01, y0, T, W - IN, y0 + t, top), bx(flat, y0, T, W - flat, y0 + t, 6.01)]
    returns = [bx(a, y0, 6, a + t, y1, top) for a in (IN, W - IN - t)]
    foot = bx(8, y0, T, W - 8, y0 + 14, T + t)
    shape = form([centre, foot] + web + returns, [('z', (IN, y0), (1, 1), dict(span=(6, top))), ('z', (W - IN, y0), (-1, 1), dict(span=(6, top))),
                                                  ('x', (y0, T), (1, 1), dict(span=(8, W - 8)))], t, r)
    # Notches separate the foot from the returns and clear the body's floor bend.
    tools = [bx(a, y0 - 1, T - 1, b, y1 + 1, 6) for a, b in ((0, 8), (W - 8, W))]
    # The bracket-head opening reaches the bend, so it runs out through the bend as a relief; the return stays whole behind it.
    tools += [bx(0, y0 - 1, SLOT_HEAD_Z[0], flat + .01, y0 + t + r + .1, SLOT_HEAD_Z[1])]
    tools += [through_x(REAR_SCREW_Y, LOWER_SCREW_Z, PEM['M3']['hole'])]
    p['shape'] = cut_all(shape, tools)
    p.pop('pieces', None)
    p.update(thickness_mm=t, notes='One 1.2 mm steel sheet, R1.2 bends. ' + SHELL_NOTE + 'Spot weld the foot to the body floor at X30, 125, 220, 315 and 410, Y477, before finishing. '
             'Four diameter 3.9 PSU holes take the PSU-supplied #6-32 screws; sheet 3 gives their axes.')
    c.drop(*(f'PEM_M3_{LOWER}',))
    c.wall_joint('Lower_rear', REAR_SCREW_Y, LOWER_SCREW_Z, IN + t, LOWER, 8)
    for name in ('Lower_bank_retention_flange', 'Lower_bank_toe_receiver'):
        q = c.get(name); q['shape'] = q['shape'].cut(bx(0, 400, 0, 5, 500, H)).clean()


def lid(c):
    """The two return strips move clear of the walls; the guide screws move ahead of the cartridge, as on the module."""
    p = c.get(next(q['name'] for q in c.parts if q['group'] == 'lid'))
    shape = p['shape'].cut(bx(0, 20, H - 20, 5, 470, H - T)).cut(bx(W - 5, 20, H - 20, W, 470, H - T))
    strips = [bx(a, 22, H - 18, a + T, 459.2, H - T) for a in (IN, W - IN - T)]
    p['shape'] = shape.fuse(*[cut_all(s, lid_slots(W, H, LID_PINS)) for s in strips]).clean()
    p.pop('pieces', None)
    p.update(thickness_mm=T, notes='1.5 mm steel. ' + SHELL_NOTE + 'Weld each return strip to the top with 6 mm stitches every 60 mm, inside face. Rear tab outer face Y495. '
             'L-slots take four M3 x 5 guide screws at Y118.2 and Y170. Two M3 x 3 rear retention screws. Slide rearward 10 mm, then lift.')
    c.drop('Lid_pin_')
    for y, z in LID_PINS:
        for side, x, ax in (('left', 0., 1), ('right', W, -1)):
            c.screw(f'Lid_pin_{side}_M3x5_{y:g}', (x, y, z), (ax, 0, 0), 'M3', 5, BODY, 'lid_guides')


def side_angles(c):
    """Two identical angles, one turned end for end. They replace the welded three-piece bearing frame."""
    y0, y1 = ANGLE_Y; mid = (y0 + y1) / 2; hole = PEM['M3']['hole']
    shape = form([bx(T, y0, DECK - T, 20, y1, DECK), bx(T, y0, 150, 2 * T, y1, DECK)], [('y', (T, DECK), (1, -1))], T, T)
    holds = (HOLD_DOWN_Y, 2 * mid - HOLD_DOWN_Y)
    shape = cut_all(shape, [hx(0, y, ANGLE_WALL_Z, hole, 'x') for y in ANGLE_WALL_Y] + [hx(HOLD_DOWN_X[0], y, DECK, PEM['M4']['hole'], 'z') for y in holds])
    centre = cq.Vector(W / 2, mid, 0); names = {s: 'Cartridge_side_angle_' + s for s in ('left', 'right')}
    c.drop('Bolted_folded_side_bearing', 'Front_bearing_angle_spot_welded', 'Side_ledge_M3', 'PEM_M3_Bolted_folded_side_bearing', 'PEM_M4_Front_bearing_angle', 'Tray_M4x8_hold_down_')
    for side, name in names.items():
        left = side == 'left'
        add(c.parts, name, shape if left else shape.rotate(centre, centre + cq.Vector(0, 0, 1), 180), 'guides', 'fabricated', color='#aebbc6', thickness_mm=T,
            drawing_family='Cartridge_side_angle_left', notes='1.5 mm steel angle, R1.5 bend; two identical parts, one turned end for end. Four M3 nuts take the wall screws; an M4 nut '
            'at either end takes the tray hold-down. Fixed to its own wall, so it needs no weld, washer or shim.')
        x = HOLD_DOWN_X[0 if left else 1]
        for y in holds:
            c.nut(f'PEM_M4_side_angle_{side}_{y:g}', (x, y, DECK - T), (0, 0, 1), 'M4', name, 'guides')
        c.screw(f'Tray_M4x8_hold_down_{x:g}', (x, HOLD_DOWN_Y, DECK + T), (0, 0, -1), 'M4', 8, f'PEM_M4_side_angle_{side}_{HOLD_DOWN_Y:g}', 'hold_downs')
    for y in ANGLE_WALL_Y:
        c.wall_joint('Side_angle', y, ANGLE_WALL_Z, 2 * T, names, 5)


def tray_and_panel(c):
    """The tray's rear flange takes the bracket toes and the panel screws; its front lip replaces the welded channels."""
    y0, y1, z = ANGLE_Y[0], 469., DECK; axes = screw_axes_x(c.parts); centres = [x - 9.21 for x in axes]
    screw_x = [centres[i] + 10.16 for i in TRAY_SCREW_TEETH]
    plate = bx(4.5, y0, z, 435.5, y1, z + T); rear = bx(4.5, y1 - T, z, 435.5, y1, FLANGE_TOP); lip = bx(22, y0, z - 14, 418, y0 + T, z)
    sides = [bx(a, 198.2, z, a + T, 458.2, 182) for a in (4.5, 435.5 - T)]
    shape = form([plate, rear, lip] + sides, [('x', (y1, z), (-1, 1), dict(span=(4.5, 435.5))), ('x', (y0, z + T), (1, -1), dict(span=(22, 418), relief=True)),
                                              ('y', (4.5, z), (1, 1), dict(span=(198.2, 458.2), relief=True)), ('y', (435.5, z), (-1, 1), dict(span=(198.2, 458.2), relief=True))], T, T)
    handhold = [bounds(p['shape']) for p in c.parts if p['name'].startswith('Handhold_tray_PEM_M3_')]
    nuts = [(x, y) for x in (25., 209.5, 230.5, 415.) for y in ADAPTER_FIXING_Y] + [((b[0] + b[3]) / 2, (b[1] + b[4]) / 2) for b in handhold]
    tools = [hx(x, y, z, PEM['M3']['hole'], 'z') for x, y in nuts] + [obround('z', (x, HOLD_DOWN_Y, z), 8., 6., 'y') for x in HOLD_DOWN_X]
    tools += [bx(q - TOE_NOTCH / 2, 460, NOTCH_BOTTOM, q + TOE_NOTCH / 2, 470, 190) for q in centres] + [bx(0, 460, NOTCH_BOTTOM, centres[0], 470, 190)]
    tools += [hx(x, 460, TRAY_SCREW_Z, 2.5, 'y') for x in screw_x]
    p = c.get(TRAY); p['shape'] = cut_all(shape, tools); p.pop('pieces', None)
    p.update(thickness_mm=T, notes='1.5 mm steel, R1.5 bends. The rear flange has 21 toe notches 13.2 wide and five holes tapped M3 for the rear panel; the front lip stiffens the tray. '
             'Twelve M3 nuts: eight adapter and four handhold. Two 6 x 8 hold-down slots. No comb, channel or weld.')
    c.drop('GPU_tray_spot_welded_channel_', 'Upper_bank_toe_receiver')
    panel = c.get(PANEL)
    panel['shape'] = cut_all(panel['shape'], [obround('y', (x, 470, TRAY_SCREW_Z), 7, 4., 'z') for x in screw_x])
    panel.pop('pieces', None)
    panel.update(thickness_mm=1.2, notes='1.2 mm steel, R1.2 bends; 0.8 and 0.5 clear of the walls. Five 4 x 7 slots join it to the tray flange and slots in the walls take its side screws, '
                 'so the bracket shelf follows the seated cards by +/-2.')
    for x in screw_x:
        c.screw(f'Rear_panel_to_tray_M3x6_{x:g}', (x, y1 + 1.2, TRAY_SCREW_Z), (0, -1, 0), 'M3', 6, TRAY, 'hardware', True)


def rear_mesh(c):
    """Large-flange rivets replace the screws and washers of the fixed rear mesh."""
    frame, mesh = c.get('Fixed_rear_mesh_frame'), c.get('Stock_hex_rear_mesh_1')
    fixes = mesh['mounting_holes_xz']; back = bounds(mesh['shape'])[4]; front = bounds(frame['shape'])[1]
    frame['shape'] = cut_all(frame['shape'], [hx(x, front, z, 3.3, 'y') for x, z in fixes])
    mesh['rivet_holes_xz'], mesh['mounting_holes_xz'] = fixes, []
    mesh['notes'] = 'Cut stock 92725T3 with R3 corners; deburr. Perforation phase is illustrative. Six large-flange rivets hold it to the frame; it carries no structural load.'
    frame['notes'] = ('Flat 2 mm steel frame, front face Y491.5. Four diameter 3.4 holes join the integral body returns with 3.2 mm blind rivets; six diameter 3.3 holes take the '
                      'mesh rivets. Two holes tapped M3 take the lid retention screws. The frame stays installed during cartridge removal.')
    c.drop('Rear_mesh_M3x3_', 'Rear_mesh_M3_large_washer_')
    for x, z in fixes:
        c.rivet(f'Rear_mesh_rivet_{x:g}_{z:g}', (x, back, z), (0, -1, 0), back - front, 'rear_frame_mounts')


def apply(parts, report):
    c = Chassis(parts)
    body(c); fan_carrier(c); front_cover(c, report); lower_rear(c); lid(c); side_angles(c); tray_and_panel(c); rear_mesh(c)
    loose = [p['name'] for p in parts if p['role'] in ('fabricated', 'purchased') and any(w in p['name'].lower() for w in ('washer', 'spacer'))]
    assert not loose, loose
    rebuilt = {CARRIER, LOWER, TRAY, 'Front_bearing_angle_spot_welded_to_side_angles', 'Bolted_folded_side_bearing_1.5', 'Bolted_folded_side_bearing_420'}
    report['panel_threads'] = [r for r in report['panel_threads'] if r['host'] not in rebuilt]
    report['front_carrier_side_joints'] = dict(wall_screws_yz_mm=[[CARRIER_SCREW_Y, z] for z in CARRIER_SCREW_Z], nut=PEM['M3']['stock'])
    if report.get('complete_front_plate'):
        report['complete_front_plate']['side_mount_centres_yz_mm'] = [[CARRIER_SCREW_Y, z] for z in CARRIER_SCREW_Z]
    report['wall_gap_mm'] = GAP
    report['service_crossbar']['removal'] = ('Remove lid, four crossbar top screws and crossbar; disconnect all cartridge harnesses; release two front M4 hold-downs and four '
                                             'rear-side M3 screws; lift vertically. The rear closure stays installed.')

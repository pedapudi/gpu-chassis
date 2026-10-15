"""SendCutSend (SCS) revision of the 5U upper module.

`apply` runs after the original manufacturing revision, only for the
`sendcutsend` fabricator profile and only for the modular variants. It
rebuilds every custom module sheet part as one continuous formed sheet of an
SCS gauge at the SCS inside bend radius, replaces every weld, formed thread
and embossed feature with rivets, screws, SCS-installed nuts, SCS-tapped
holes or tab-and-slot joints, and moves features out of the bend
distortion zones. The original design is untouched; the default profile
never imports this module.

Assembly coordinates are millimeters, as in the rest of the package: X across
the body from the left in the front view, Y rearward from the fan-carrier
front face, Z up. Gauges, radii, K-factors and limits come from
`fabricator.py`; clearances include the maximum SCS powder-coat thickness on
both faces of every coated joint.
"""
import math

import cadquery as cq

import fabricator as fab
from mounting_hardware import box, cyl, union, screw, orient
from sheetmetal import fold, bounds

W, H = 440., 444.
BOTTOM = 222.25
# Ordered SCS thicknesses and inside radii.
T048, R048 = fab.SCS_GAUGES[1.2]['thickness'], fab.SCS_GAUGES[1.2]['radius']
T059, R059 = fab.SCS_GAUGES[1.5]['thickness'], fab.SCS_GAUGES[1.5]['radius']
T074, R074 = fab.SCS_GAUGES[2.0]['thickness'], fab.SCS_GAUGES[2.0]['radius']
WALL_TOP = 442.0          # U-channel base 440 >= 2 x 219.75 flange (SCS channel rule)
LID_UNDERSIDE = H - T059
# Flange-to-wall gaps close the worst-case stacks in scs-stackups.json without interference; screwed
# joints take 0.5 mm shim washers where the measured gap exceeds 0.5 mm.
INSERT_GAP = 1.45
LID_GAP = 1.45
CARTRIDGE_RETURN_GAP = 1.9
CARTRIDGE_REAR = 485.0    # rear limit of the cartridge side returns and shelf end flanges
SHELF_REAR = 483.5        # shelf plate and rear leg, clear of the rear rivet tails
FRAME_FRONT = 491.5
FRAME_REAR = FRAME_FRONT + T074
FRAME_BOTTOM, FRAME_TOP = 375.32, 440.   # 2.5 below the lid underside for the lid-height stack
SIDE_JOINT_Z = (242., 296., 350., 404.)
CARRIER_RETURN_TOP = 411.
BEARING_SCREW_Z = 232.45
BEARING_SCREW_Y = (195., 233.2, 343.2, 443.2)
RESTRAINT_NUT_Z = (253.5, 272.25)
CROSSBAR_Y = (130.7, 165.7)
CROSSBAR_TOP = 417.75
CROSSBAR_LEG = 17.
LEDGE_WALL_Z = (388., 400.)
LEDGE_TOP_X = (12., 24.)
CASSETTE_SCREW_Y = (478.4, 476.95)   # lower (panel return) and upper (shelf end flange)
CASSETTE_SCREW_Z = (253., 362.25)
LID_PIN_Y = (118.2, 170.)
LID_PIN_Z = 434.
LID_RETENTION_Z = 431.5
REAR_RIVET_X = 10.0
RETURN_WIDTH = 16.5
REAR_RIVET_Z = (FRAME_BOTTOM + 12, FRAME_TOP - 12)
MCIO_CAP_SCREW_Z = 429.5
ENTRY_TOP = 439.
LID_TABS = ((15., 35.), (W - 35., W - 15.))
MCIO_NOTCH = 407.5
SILL_RIVET_Y = 460.5
SILL_RIVET_X = (40., 130., 220., 310., 400.)
STIFFENER_RIVET_X = (40., 130., 220., 310., 400.)
HANDHOLD_SCREW_Y = 191.5
HOLD_DOWN_Y = 189.5
HOLD_DOWN_X = (1.5 + INSERT_GAP + 10.2, 90., 350., W - 1.5 - INSERT_GAP - 10.2)
TOE_COMB_Y = 458.5
SHELF_TOP = 374.46
SHELF_SCREW_Y = 474.08
ALUMINUM_RIVET = '97447A801'


def bx(x0, y0, z0, x1, y1, z1):
    """Box from two opposite corners."""
    return box(min(x0, x1), min(y0, y1), min(z0, z1), abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def hx(x, y, z, d, axis):
    """Through-hole cutter of diameter `d` along one axis, centered on the point."""
    v = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]
    p = [x, y, z]; i = 'xyz'.index(axis); p[i] -= 30
    return cyl(*p, d / 2, 60, v)


def through_x(y, z, d):
    """Hole of diameter `d` through both side walls (or both returns) at (Y, Z)."""
    return cyl(-5, y, z, d / 2, W + 10, (1, 0, 0))


def obround(axis, centre, length, width, slide):
    """Slot cutter: `slide` is the in-plane axis of the slot length."""
    x, y, z = centre
    a = [x, y, z]; b = [x, y, z]; i = 'xyz'.index(slide)
    a[i] -= (length - width) / 2; b[i] += (length - width) / 2
    v = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]
    j = 'xyz'.index(axis)
    lo = [min(a[k], b[k]) for k in range(3)]; hi = [max(a[k], b[k]) for k in range(3)]
    for k in range(3):
        if k == j: lo[k] -= 30; hi[k] += 30
        elif k != i: lo[k] -= width / 2; hi[k] += width / 2
    core = bx(*lo, *hi)
    ends = []
    for q in (a, b):
        p = list(q); p[j] -= 30; ends.append(cyl(*p, width / 2, 60, v))
    return union([core] + ends)


def cut_all(shape, tools):
    for t in tools:
        shape = shape.cut(t)
    return shape.clean()


def form(plates, folds, t, r):
    shape = union(plates)
    for f in folds:
        shape = fold(shape, [], *f[:3], t, r, **(f[3] if len(f) > 3 else {}))
    return shape


def nut_shape(point, axis, thread):
    """SCS-installed self-clinching nut; `point` is the sheet face on the nut side, `axis` points into the sheet."""
    s = fab.SCS_NUTS[thread]
    body = union([cyl(0, 0, -s['height'], s['od'] / 2, s['height']), cyl(0, 0, 0, (s['hole'] - .03) / 2, s['shank'])])
    return orient(body.cut(cyl(0, 0, -s['height'] - 1, s['diameter'] / 2, s['height'] + s['shank'] + 2)), point, axis)


def rivet_shape(head_point, axis, grip, catalog):
    """Blind rivet: factory head on `head_point`, shank along `axis` through the grip, formed-tail envelope beyond."""
    tail = 3.  # formed-tail clearance envelope of the 97447A801 aluminum rivet
    body = union([cyl(0, 0, -.8, 3.25, .8), cyl(0, 0, 0, 1.6, grip), cyl(0, 0, grip, 3.25, tail)])
    return orient(body, head_point, axis)


class Module:
    """Part list editor for one module variant."""

    def __init__(self, parts, report):
        self.parts = parts; self.report = report; self.changed = []

    def get(self, name):
        return next(p for p in self.parts if p['name'] == name)

    def find(self, prefix):
        return [p for p in self.parts if p['name'].startswith(prefix)]

    def drop(self, test):
        self.parts[:] = [p for p in self.parts if not test(p)]

    def sheet(self, name, shape, group, gauge, notes, old=None, color='#aebbc6', moving=False, **data):
        assert shape.isValid() and len(shape.Solids()) == 1, name
        if old:
            p = self.get(old); keep = {k: p[k] for k in ('color', 'visible')}
            self.parts.remove(p)
        else:
            keep = dict(color=color, visible=True)
        p = dict(name=name, shape=shape, group=group, role='fabricated', moving=moving, thickness_mm=fab.gauge(gauge)['thickness'],
                 scs_gauge=fab.gauge(gauge)['gauge'], notes=notes, **keep, **data)
        self.parts.append(p); self.changed.append(name)
        return p

    def hardware(self, name, shape, group='hardware', moving=False, color='#71808b', **data):
        assert shape.isValid() and shape.Volume() > 0, name
        self.drop(lambda p: p['name'] == name)
        p = dict(name=name, shape=shape, group=group, role='purchased', moving=moving, visible=True, color=color, **data)
        self.parts.append(p)
        return p

    def nut(self, name, point, axis, thread, host, group='hardware', moving=False):
        spec = fab.SCS_NUTS[thread]
        return self.hardware(name, nut_shape(point, axis, thread), group, moving, '#b39451', catalog=spec['catalog'],
                             specification=spec['description'], thread_host=host, scs_installed=True)

    def screw(self, name, point, axis, thread, length, host, group='hardware', moving=False):
        return self.hardware(name, screw(point, axis, thread, length), group, moving, '#304553', thread_host=host)

    def rivet(self, name, head, axis, grip, catalog, group='hardware', moving=False):
        lo, hi = {ALUMINUM_RIVET: (1.5, 3.5)}[catalog]
        assert lo - 1e-6 <= grip <= hi + 1e-6, (name, grip)
        spec = {ALUMINUM_RIVET: '3.2 mm aluminum blind rivet, 1.5-3.5 mm grip'}[catalog]
        return self.hardware(name, rivet_shape(head, axis, grip, catalog), group, moving, catalog=catalog, specification=spec, grip_mm=round(grip, 3))


# ---------------------------------------------------------------- shell parts

def u_body(m):
    """Floor, walls and integral rear returns; all features rebuilt at SCS positions."""
    t, r = T059, R059
    floor = bx(0, 2, BOTTOM, W, 485, BOTTOM + t)
    walls = [bx(0, 2, BOTTOM + t, t, 485, WALL_TOP), bx(W - t, 2, BOTTOM + t, W, 485, WALL_TOP)]
    ext = [bx(0, 485, FRAME_BOTTOM, t, FRAME_FRONT, FRAME_TOP), bx(W - t, 485, FRAME_BOTTOM, W, FRAME_FRONT, FRAME_TOP)]
    returns = [bx(0, FRAME_FRONT - t, FRAME_BOTTOM, RETURN_WIDTH, FRAME_FRONT, FRAME_TOP), bx(W - RETURN_WIDTH, FRAME_FRONT - t, FRAME_BOTTOM, W, FRAME_FRONT, FRAME_TOP)]
    shape = form([floor] + walls + ext + returns,
                 [('y', (0, BOTTOM), (1, 1), dict(span=(2, 485))), ('y', (W, BOTTOM), (-1, 1), dict(span=(2, 485))),
                  ('z', (0, FRAME_FRONT), (1, -1), dict(span=(FRAME_BOTTOM, FRAME_TOP))),
                  ('z', (W, FRAME_FRONT), (-1, -1), dict(span=(FRAME_BOTTOM, FRAME_TOP)))], t, r)
    tools = []
    passage = [cq.Workplane().add(box(x, 108.2, BOTTOM - 1, 195, 65, 5)).edges('|Z').fillet(6).val() for x in (15, 230)]
    tools += passage
    tools += [hx(x, y, BOTTOM, 3.4, 'z') for x in (12, 428) for y in (80, 242.5, 410)]
    tools += [hx(x, SILL_RIVET_Y, BOTTOM, 3.3, 'z') for x in SILL_RIVET_X]
    side = []
    side += [(y, LID_PIN_Z, fab.SCS_TAP['hole']) for y in LID_PIN_Y]
    side += [(12, z, 3.4) for z in SIDE_JOINT_Z]
    side += [(143.2, z, 3.4) for z in RESTRAINT_NUT_Z]
    side += [(y, BEARING_SCREW_Z, 3.4) for y in BEARING_SCREW_Y]
    side += [(CASSETTE_SCREW_Y[0], CASSETTE_SCREW_Z[0], 3.4)]
    side += [(y, 233.5, 4.5) for y in (100, 240, 380)]
    side += [(y, z, fab.SCS_NUTS['M4']['hole']) for y in (32, 55) for z in (252, 354)]
    tools += [through_x(y, z, d) for y, z, d in side]
    tools += [hx(0, CASSETTE_SCREW_Y[1], CASSETTE_SCREW_Z[1], 3.4, 'x'), hx(W, CASSETTE_SCREW_Y[0], CASSETTE_SCREW_Z[1], 3.4, 'x')]
    # Horizontal slots let each ledge slide +/-1 mm to meet the crossbar before its wall screws are tightened.
    tools += [obround('x', (0, 148.2, z), 6.5, 4.5, 'y') for z in LEDGE_WALL_Z]
    tools += [obround('x', (W, 148.2, z), 6.5, 4.5, 'y') for z in LEDGE_WALL_Z]
    tools += [hx(x, FRAME_FRONT, z, fab.SCS_NUTS['M3']['hole'], 'y') for x in (REAR_RIVET_X, W - REAR_RIVET_X) for z in REAR_RIVET_Z]
    shape = cut_all(shape, tools)
    notes = ('SCS .059 in CRS U-body; R1.6 inside bends. Walls 219.75 high to meet the SCS channel rule. Integral rear returns 16.5 wide '
             'with SCS M3 nuts at X10 / X430 for the rear-frame screws. Lid guide holes are SCS-tapped M3 (draw 2.6). Eight M4 rack-ear nuts are '
             'SCS-installed. Five diameter 3.3 floor holes take the rear-sill rivets.')
    p = m.sheet('Upper_module_U_body_with_cable_passages', shape, 'shell', 1.5, notes, old='Upper_module_U_body_with_cable_passages')
    p['rear_return_points_xz'] = [(x, z) for x in (REAR_RIVET_X, W - REAR_RIVET_X) for z in REAR_RIVET_Z]
    p['scs_taps'] = [[x, y, LID_PIN_Z] for y in LID_PIN_Y for x in (0., W)]
    m.drop(lambda q: q['name'].startswith('PEM_M4_Upper_module_U_body'))
    for i, (x, z) in enumerate(p['rear_return_points_xz'], 1):
        m.nut(f'Rear_frame_SCS_nut_M3_{i}', (x, FRAME_FRONT - t, z), (0, 1, 0), 'M3', p['name'], 'rear_frame_mounts')
    for side_name, ax in (('left', (1, 0, 0)), ('right', (-1, 0, 0))):
        nx = t if side_name == 'left' else W - t
        for y in (32, 55):
            for z in (252, 354):
                m.nut(f'SCS_M4_nut_U_body_rack_ear_{side_name}_{y}_{z}', (nx, y, z), tuple(-a for a in ax), 'M4', p['name'])
    return p


def lid(m):
    """Lid with integral side returns inside the walls, two rear tabs and L-slots for the guide screws."""
    t, r = T059, R059
    x0, x1 = 1.5 + LID_GAP, W - 1.5 - LID_GAP
    rear = FRAME_REAR + T059  # rear-tab outer face; the tab's inner face bears on the frame
    top = bx(x0, 2, H - t, x1, rear, H)
    tabs = [bx(a, rear - t, H - 21, b, rear, H - t) for a, b in LID_TABS]
    sides = [bx(x0, 22, H - 18, x0 + t, 460, H - t), bx(x1 - t, 22, H - 18, x1, 460, H - t)]
    folds = [('x', (rear, H), (-1, -1), dict(span=s, relief=True)) for s in LID_TABS]
    folds += [('y', (x0, H), (1, -1), dict(span=(22, 460), relief=True)), ('y', (x1, H), (-1, -1), dict(span=(22, 460), relief=True))]
    shape = form([top] + tabs + sides, folds, t, r)
    tools = []
    for y in LID_PIN_Y:
        # L-slot: vertical entry from the lower edge, a 10 mm leg to the seated position and 1.5 mm beyond it,
        # so the rear tabs always reach the frame before a guide screw reaches the slot end.
        entry, end = y - 10, y + 1.5
        tools += [cyl(-1, yc, LID_PIN_Z, 1.7, W + 2, (1, 0, 0)) for yc in (entry, end)]
        tools.append(box(-1, entry, LID_PIN_Z - 1.7, W + 2, end - entry, 3.4))
        tools.append(box(-1, entry - 1.7, H - 20, W + 2, 3.4, LID_PIN_Z - (H - 20)))
    # Vertical slots in the tabs absorb the lid-height stack at the retention screws.
    # Tab slots: the screw can sit 3.3 above or 4 below the nut axis; the top end stays 6 mm outside the tab bend.
    tools += [obround('y', (x, rear, 431.15), 10.7, 3.4, 'z') for x in (25, W - 25)]
    shape = cut_all(shape, tools)
    notes = ('SCS .059 in CRS lid; R1.6 bends. Integral side returns hang 1.45 inside the walls; L-slots take M3 x 8 guide screws at Y118.2 '
             'and Y170. Slide rearward 10 mm, then lift. Rear tab slots 3.4 x 10.7 vertical (+3.3 / -4) take two M3 x 5 screws into SCS nuts on the rear frame.')
    m.sheet('Upper_module_lid_with_rear_tabs', shape, 'lid', 1.5, notes, old='Upper_module_lid_with_rear_tabs')
    m.drop(lambda q: q['name'].startswith(('Lid_pin_', 'Lid_rear_retention_')))
    for y in LID_PIN_Y:
        for side, x, ax in (('left', 0., (1, 0, 0)), ('right', W, (-1, 0, 0))):
            m.screw(f'Lid_pin_{side}_M3x8_{y:g}', (x, y, LID_PIN_Z), ax, 'M3', 8, 'Upper_module_U_body_with_cable_passages', 'lid_guides')
    for x in (25, W - 25):
        m.nut(f'SCS_M3_nut_rear_frame_lid_retention_{x:g}', (x, FRAME_FRONT, LID_RETENTION_Z), (0, 1, 0), 'M3', 'Fixed_rear_mesh_frame')
        m.screw(f'Lid_rear_retention_M3x5_{x:g}', (x, rear, LID_RETENTION_Z), (0, -1, 0), 'M3', 5, f'SCS_M3_nut_rear_frame_lid_retention_{x:g}', 'lid_screws')
    return rear


def front_carrier(m, intake):
    """Fan carrier: one formed sheet with integral side returns; the top corners stay full width for the cover nuts."""
    from build_modular import INTAKES, GRILLE_FIX, fan_axes
    t, r = T074, R074
    old = 'Upper_module_front_carrier_' + intake
    x0, x1 = 1.5 + INSERT_GAP, W - 1.5 - INSERT_GAP
    zb, zr = BOTTOM + 3.5, CARRIER_RETURN_TOP
    face = bx(x0, 0, BOTTOM, x1, t, H)
    ears = [bx(0, 0, zr + t, x0, t, H), bx(x1, 0, zr + t, W, t, H)]
    returns = [bx(x0, 0, zb, x0 + t, 20, zr), bx(x1 - t, 0, zb, x1, 20, zr)]
    zone = r + t
    shape = union([face] + ears + returns)
    # The lower corners are notched to the bend zone; slots above the returns relieve the bends.
    shape = cut_all(shape, [bx(x0 - .01, -1, BOTTOM - 1, x0 + zone + .5, t + 1, zb), bx(x1 - zone - .5, -1, BOTTOM - 1, x1 + .01, t + 1, zb),
                            bx(x0 - .01, -1, zr, x0 + zone + .5, t + 1, zr + t), bx(x1 - zone - .5, -1, zr, x1 + .01, t + 1, zr + t)])
    shape = fold(shape, [], 'z', (x0, 0), (1, 1), t, r, span=(zb, zr))
    shape = fold(shape, [], 'z', (x1, 0), (-1, 1), t, r, span=(zb, zr))
    tools = []
    rows = INTAKES[intake]

    def obround_y(x, z, length):
        return obround('y', (x, 0, z), length, 5.5, 'x')
    # Fan openings stop 6 mm outside the bend centerline; only the outer 140 mm openings lose a 0.6 mm sliver.
    lim = x0 + zone - math.pi / 2 * (r + fab.SCS_GAUGES[2.0]['k'] * t) / 2 + 6.05
    keep = bx(lim, -2, BOTTOM - 1, W - lim, 5, H + 1)
    for row in rows:
        tools += [cyl(x, -1, row['z'], row['opening'] / 2, 5, (0, 1, 0)).intersect(keep) for x in row['xs']]
        for z in sorted({z for _, z in fan_axes(row)}):
            xs = sorted(x for x, zz in fan_axes(row) if zz == z); i = 0
            while i < len(xs):
                if i + 1 < len(xs) and xs[i + 1] - xs[i] < 25:
                    tools.append(obround_y((xs[i] + xs[i + 1]) / 2, z, xs[i + 1] - xs[i] + 9)); i += 2
                else:
                    tools.append(obround_y(xs[i], z, 9)); i += 1
    tools += [hx(x, 0, z, fab.SCS_NUTS['M3']['hole'], 'y') for x, z in GRILLE_FIX]
    tools += [through_x(12, z, fab.SCS_NUTS['M3']['hole']) for z in SIDE_JOINT_Z]
    shape = cut_all(shape, tools)
    notes = ('SCS .074 in CRS fan plate; integral side returns, R1.6. Returns sit 1.45 inside the walls; shim per the stack report. '
             'Eight SCS M3 nuts on the returns at Y12, Z242 / 296 / 350 / 404; five SCS M3 cover nuts on the face. '
             'Full-width top corners keep the X7.5 / X432.5 cover nuts clear of the bends.')
    p = m.sheet(old, shape, 'shell', 2.0, notes, old=old)
    p['side_joint_z_mm'] = list(SIDE_JOINT_Z)
    m.drop(lambda q: q['name'].startswith(('PEM_M3_Upper_module_front_carrier_', 'Front_side_M3x8_', 'Front_side_nut_')))
    for side, xw, xn, ax in (('left', 0., x0 + t, (1, 0, 0)), ('right', W, x1 - t, (-1, 0, 0))):
        for z in SIDE_JOINT_Z:
            nut = f'SCS_M3_nut_front_carrier_{side}_{z:g}'
            m.nut(nut, (xn, 12, z), tuple(-a for a in ax), 'M3', old, 'fasteners')
            m.screw(f'Front_side_M3x8_{int(xw)}_{z:g}', (xw, 12, z), ax, 'M3', 8, nut, 'fasteners')
    for x, z in GRILLE_FIX:
        nut = f'SCS_M3_nut_front_carrier_cover_{x:g}_{z:g}'
        m.nut(nut, (x, t, z), (0, -1, 0), 'M3', old, 'intake_fasteners')
        for q in m.parts:
            if q['name'].startswith('Front_frame_M3x12_'):
                b = bounds(q['shape'])
                if abs((b[0] + b[3]) / 2 - x) < .01 and abs((b[2] + b[5]) / 2 - z) < .01:
                    q['thread_host'] = nut
    return p


def rack_ears(m):
    """.074 in rack ears: the EIA holes become horizontal slots outside the bend distortion zone."""
    t, r = T074, R074
    zlevels = (252, 354)
    for side in ('left', 'right'):
        face = bx(-21.3, -t, BOTTOM, 0, 0, H); flange = bx(-t, 0, BOTTOM, 0, 64, H)
        ear = fold(union([face, flange]), [], 'z', (0, -t), (-1, 1), t, r)
        tools = [hx(0, y, z, 4.5, 'x') for y in (32, 55) for z in zlevels]
        tools += [hx(0, 12, z, 6.6, 'x') for z in SIDE_JOINT_Z]
        # Slots 6.6 wide allow -0.45 / +0.7 mm about the EIA axis X-12.55 for an M6 or 10-32 rack screw: the outer end keeps 5 mm
        # to the rounded free edge and the inner end stays 6 mm outside the bend centerline.
        tools += [obround('y', (-12.425, 0, BOTTOM + 21.825 + 44.45 * i), 7.75, 6.6, 'x') for i in range(5)]
        ear = cut_all(ear, tools)
        # Round the free corners: R5 on the rack face, R3 on the rear of the flange.
        b = bounds(ear)
        front = [e for e in ear.Edges() if e.geomType() == 'LINE' and abs(e.Length() - t) < 1e-5 and abs(e.Center().x + 21.3) < 1e-5
                 and min(abs(e.Center().z - b[2]), abs(e.Center().z - b[5])) < 1e-5]
        assert len(front) == 2
        ear = ear.fillet(5, front)
        rear_edges = [e for e in ear.Edges() if e.geomType() == 'LINE' and abs(e.Length() - t) < 1e-5 and abs(e.Center().y - 64) < 1e-5
                      and min(abs(e.Center().z - b[2]), abs(e.Center().z - b[5])) < 1e-5]
        assert len(rear_edges) == 2
        ear = ear.fillet(3, rear_edges)
        if side == 'right':
            ear = ear.mirror('YZ', (W / 2, 0, 0))
        name = 'Screw_mounted_rack_ear_' + side
        notes = ('SCS .074 in CRS rack ear, R1.6 bend. Rack holes are 6.6 x 7.75 horizontal slots on the EIA axis, '
                 '-0.45 / +0.7 mm adjustment; edges stay 6 mm outside the bend centerline and 5 mm inside the rounded free edge. Front free corners R5; flange rear corners R3.')
        m.sheet(name, ear, 'rack_ears', 2.0, notes, old='Screw_mounted_3mm_rack_ear_' + side, color='#526776', corner_radii_mm=dict(front_free_corners=5, rear_flange_free_corners=3))
        ax = (1, 0, 0) if side == 'left' else (-1, 0, 0)
        for y in (32, 55):
            for z in zlevels:
                old = f'Rack_ear_{side}_M4x10_side_screw_{y}_{z}'
                host = next(q['name'] for q in m.parts if q['name'] == f'SCS_M4_nut_U_body_rack_ear_{side}_{y}_{z}')
                m.drop(lambda q: q['name'] == old)
                m.screw(old, (-t if side == 'left' else W + t, y, z), ax, 'M4', 10, host, 'fasteners')


def rear_sill(m):
    """.048 in angle riveted to the floor; replaces the welded-return sill."""
    t, r = T048, R048
    top = 242.25
    web = bx(4., 469, BOTTOM + T059, W - 4., 469 + t, top)
    foot = bx(4., 455, BOTTOM + T059, W - 4., 469 + t, BOTTOM + T059 + t)
    shape = form([web, foot], [('x', (469 + t, BOTTOM + T059), (-1, 1))], t, r)
    shape = cut_all(shape, [hx(x, SILL_RIVET_Y, BOTTOM, 3.3, 'z') for x in SILL_RIVET_X])
    notes = ('SCS .048 in CRS angle, R1.14 bend. Five 97447A801 rivets join the foot to the floor; heads up, tails below the floor inside '
             'the adapter opening. Web top level with the tray underside, 1.5 below the cartridge rear panel.')
    m.sheet('Upper_module_rear_sill_angle', shape, 'shell', 1.2, notes, old='Upper_module_rear_sill_with_side_returns')
    m.drop(lambda q: q['name'].startswith(('Rear_sill_', 'PEM_M3_Upper_module_rear_sill')))
    for i, x in enumerate(SILL_RIVET_X, 1):
        m.rivet(f'Rear_sill_rivet_{i}', (x, SILL_RIVET_Y, BOTTOM + T059 + t), (0, 0, -1), t + T059, ALUMINUM_RIVET, 'fasteners')


def adapter(m):
    """OEM lid adapter: ring between the OEM walls with integral, undrilled side returns."""
    t, r = T059, R059
    x0, x1 = 2.5, W - 2.5
    ring = bx(x0, 0, 220, x1, 485, 220 + t)
    returns = [bx(x0, 20, 205, x0 + t, 465, 220), bx(x1 - t, 20, 205, x1, 465, 220)]
    shape = form([ring] + returns, [('y', (x0, 220 + t), (1, -1), dict(span=(20, 465), relief=True)),
                                    ('y', (x1, 220 + t), (-1, -1), dict(span=(20, 465), relief=True))], t, r)
    outline = [(19, 15), (421, 15), (421, 100), (425, 100), (425, 181), (421, 181), (421, 470), (19, 470), (19, 181), (15, 181), (15, 100), (19, 100)]
    opening = cq.Workplane('XY').polyline(outline).close().extrude(4).edges('|Z').fillet(1.5).val().translate((0, 0, 219))
    shape = cut_all(shape, [opening] + [hx(x, y, 220, fab.SCS_NUTS['M3']['hole'], 'z') for x in (12, 428) for y in (80, 242.5, 410)])
    notes = ('SCS .059 in CRS ring 435 wide between the OEM walls, R1.6 returns 1.0 inside them. Returns are blank: transfer-drill the OEM '
             'screw holes on assembly. Six SCS M3 nuts locate the module at X12 / X428.')
    m.sheet('Replacement_lid_adapter_with_undrilled_OEM_side_returns', shape, 'adapter', 1.5, notes,
            old='Replacement_lid_adapter_with_undrilled_OEM_side_returns', drill_on_assembly='OEM side-return screw holes')
    gasket = m.get('Adapter_perimeter_gasket_0p75_nominal')
    gasket['shape'] = cut_all(bx(x0, 0, 220 + t, x1, 485, BOTTOM), [opening.translate((0, 0, 2))] + [hx(x, y, 221, 3.4, 'z') for x in (12, 428) for y in (80, 242.5, 410)])
    m.drop(lambda q: q['name'].startswith(('PEM_M3_Replacement_lid_adapter', 'Module_to_adapter_', 'Adapter_captive_nut_')))
    for x in (12, 428):
        for y in (80, 242.5, 410):
            nut = f'SCS_M3_nut_adapter_{x}_{y:g}'
            m.nut(nut, (x, y, 220), (0, 0, 1), 'M3', 'Replacement_lid_adapter_with_undrilled_OEM_side_returns', 'adapter_fasteners')
            m.screw(f'Module_to_adapter_M3x8_{x}_{y:g}', (x, y, BOTTOM + T059), (0, 0, -1), 'M3', 8, nut, 'adapter_fasteners')


# ------------------------------------------------------------- fixed interior

def bearing_frame(m, handhold_x):
    """One formed frame replaces the bolted side angles and the spot-welded front angle."""
    t, r = T059, R059
    x0, x1 = 1.5 + INSERT_GAP, W - 1.5 - INSERT_GAP
    y0, ye, zt = 179.2, 468.2, 242.25
    zb = BOTTOM + 3.5
    plate = bx(x0, y0, zt - t, x1, ye, zt).cut(bx(20, 198.2, zt - 2, 420, ye + 1, zt + 1))
    zone = r + t
    fa, fb = x0 + zone + 2, x1 - zone - 2
    ys = y0 + zone + 2
    front = bx(fa, y0, zb, fb, y0 + t, zt - t)
    sides = [bx(x0, ys, zb, x0 + t, ye, zt - t), bx(x1 - t, ys, zb, x1, ye, zt - t)]
    # Square corner notches relieve all three bends; the flanges end at the notch edges.
    plate = cut_all(plate, [bx(x0 - 1, y0 - 1, zt - 2, fa, ys, zt + 1), bx(fb, y0 - 1, zt - 2, x1 + 1, ys, zt + 1)])
    shape = form([plate, front] + sides, [('x', (y0, zt), (1, -1), dict(span=(fa, fb))),
                                          ('y', (x0, zt), (1, -1), dict(span=(ys, ye))),
                                          ('y', (x1, zt), (-1, -1), dict(span=(ys, ye)))], t, r)
    tools = [hx(x, HOLD_DOWN_Y, zt, fab.SCS_NUTS['M4']['hole'], 'z') for x in HOLD_DOWN_X]
    tools += [hx(x, HANDHOLD_SCREW_Y, zt, 8., 'z') for x in handhold_x]
    tools += [through_x(y, BEARING_SCREW_Z, fab.SCS_NUTS['M3']['hole']) for y in BEARING_SCREW_Y]
    shape = cut_all(shape, tools)
    notes = ('SCS .059 in CRS bearing frame, R1.6 bends: front flange and two side flanges, one part. Four SCS M4 nuts take the tray '
             'hold-downs; eight SCS M3 nuts take the wall screws. Flanges sit 1.45 inside the walls; fit shim washers per the stack report. '
             'Diameter 8 holes clear the handhold nuts.')
    for old in ('Bolted_folded_side_bearing_1.5', 'Bolted_folded_side_bearing_420'):
        m.drop(lambda q, o=old: q['name'] == o)
    m.sheet('Cartridge_bearing_frame', shape, 'guides', 1.5, notes, old='Front_bearing_angle_spot_welded_to_side_angles')
    m.drop(lambda q: q['name'].startswith(('Side_ledge_M3', 'PEM_M3_Bolted_folded_side_bearing', 'PEM_M4_Front_bearing_angle', 'Tray_M4x8_hold_down_')))
    for side, xw, xn, ax in (('left', 0., x0 + t, (1, 0, 0)), ('right', W, x1 - t, (-1, 0, 0))):
        for y in BEARING_SCREW_Y:
            nut = f'SCS_M3_nut_bearing_frame_{side}_{y:g}'
            m.nut(nut, (xn, y, BEARING_SCREW_Z), tuple(-a for a in ax), 'M3', 'Cartridge_bearing_frame', 'fasteners')
            head = xw - .5 if side == 'left' else xw + .5
            m.screw(f'Side_ledge_M3x8_{side}_{y:g}', (head, y, BEARING_SCREW_Z), ax, 'M3', 8, nut, 'fasteners')
            m.hardware(f'Side_ledge_M3_washer_{side}_{y:g}', cyl(head, y, BEARING_SCREW_Z, 3.5, .5, ax).cut(cyl(head, y, BEARING_SCREW_Z, 1.6, .5, ax)), 'fasteners',
                       catalog='90965A130', specification='M3 washer, 7 OD x 0.5 nominal')
    for x in HOLD_DOWN_X:
        nut = f'SCS_M4_nut_bearing_frame_hold_down_{x:g}'
        m.nut(nut, (x, HOLD_DOWN_Y, zt - t), (0, 0, 1), 'M4', 'Cartridge_bearing_frame', 'guides')
        m.screw(f'Tray_M4x8_hold_down_{x:g}', (x, HOLD_DOWN_Y, zt + T059), (0, 0, -1), 'M4', 8, nut, 'hold_downs')


def restraint_angles(m):
    t, r = T059, R059
    for side in ('signal', 'power'):
        left = side == 'signal'
        x0 = 1.5
        vert = bx(x0, 123.2, 243.75, x0 + t, 173.2, 307.75)
        horiz = bx(x0, 123.2, 243.75, x0 + 15, 173.2, 243.75 + t)
        shape = fold(union([vert, horiz]), [], 'y', (x0, 243.75), (1, 1), t, r)
        tools = [bx(x0 + 7.7, y, 240, x0 + 10.7, y + 9, 250) for y in (130.2, 149.2)]
        tools += [hx(0, 143.2, z, fab.SCS_NUTS['M3']['hole'], 'x') for z in RESTRAINT_NUT_Z]
        shape = cut_all(shape, tools)
        if not left:
            shape = shape.mirror('YZ', (W / 2, 0, 0))
        name = f'{side}_side_cable_restraint_angle'
        notes = 'SCS .059 in CRS angle, R1.6 bend. Tie slots 3 x 9 sit 6 mm outside the bend. Two SCS M3 nuts at Z253.5 / 272.25.'
        m.sheet(name, shape, 'strain_relief', 1.5, notes, old=name)
        m.drop(lambda q: q['name'].startswith((f'PEM_M3_{name}', f'{side}_restraint_')))
        ax = (1, 0, 0) if left else (-1, 0, 0)
        xw = 0. if left else W; xn = x0 + t if left else W - x0 - t
        for z in RESTRAINT_NUT_Z:
            nut = f'SCS_M3_nut_{side}_restraint_{z:g}'
            m.nut(nut, (xn, 143.2, z), tuple(-a for a in ax), 'M3', name, 'fasteners')
            m.screw(f'{side}_restraint_M3x8_{z:g}', (xw, 143.2, z), ax, 'M3', 8, nut, 'fasteners')


def crossbar(m):
    """Crossbar channel 35 wide with 17 legs (SCS channel rule) on two ledges, each at least 5 in long flat."""
    t, r = T059, R059
    ya, yb = CROSSBAR_Y; top = CROSSBAR_TOP; legz = top - CROSSBAR_LEG
    bar = form([bx(4.5, ya, top - t, 435.5, yb, top), bx(4.5, ya, legz, 435.5, ya + t, top), bx(4.5, yb - t, legz, 435.5, yb, top)],
               [('x', (ya, top), (1, -1)), ('x', (yb, top), (-1, -1))], t, r)
    nut_z = (legz + top - r - t) / 2
    old = [q for q in m.parts if q['name'].startswith('Custom_support_PEM_M3_')]
    xs = sorted({round((bounds(q['shape'])[0] + bounds(q['shape'])[3]) / 2, 4) for q in old})
    tools = [obround('z', (x, 148.2, top), 9.5, 4.5, 'x') for x in LEDGE_TOP_X + tuple(W - v for v in LEDGE_TOP_X)]
    tools += [hx(x, yb, nut_z, fab.SCS_NUTS['M3']['hole'], 'y') for x in xs]
    bar = cut_all(bar, tools)
    p = m.get('Removable_chassis_crossbar')
    data = {k: v for k, v in p.items() if k not in ('shape', 'name', 'group', 'role', 'moving', 'visible', 'color', 'notes', 'thickness_mm')}
    notes = ('SCS .059 in CRS channel 431 x 35 x 17, two R1.6 bends. Four 4.5 x 9.5 top slots, X12 / 24 / 416 / 428, take M4 x 8 release '
             'screws with +/-2.5 mm length adjustment. Twenty SCS M3 nuts in ten pairs on the rear leg for custom supports.')
    m.sheet('Removable_chassis_crossbar', bar, 'crossbar', 1.5, notes, old='Removable_chassis_crossbar', **data)
    names = {q['name']: q for q in old}
    for q in old:
        b = bounds(q['shape']); x = (b[0] + b[3]) / 2
        m.nut(q['name'], (x, yb - t, nut_z), (0, 1, 0), 'M3', 'Removable_chassis_crossbar', 'crossbar')
        m.get(q['name'])['optional'] = q.get('optional', False)
    m.drop(lambda q: q['name'].startswith(('Crossbar_ledge_PEM_M4_', 'Crossbar_release_M4x8_', 'Crossbar_wall_PEM_M4_', 'Crossbar_wall_M4x8_')))
    for side in ('left', 'right'):
        left = side == 'left'
        x0 = 1.5
        lya, lyb = ya + t + 1.8, yb - t - 1.8
        vert = bx(x0, lya, 310, x0 + t, lyb, top - t)
        horiz = bx(x0, lya, top - 2 * t, 32, lyb, top - t)
        shape = fold(union([vert, horiz]), [], 'y', (x0, top - t), (1, -1), t, r)
        tools = [hx(x, 148.2, top, fab.SCS_NUTS['M4']['hole'], 'z') for x in LEDGE_TOP_X]
        tools += [hx(0, 148.2, z, fab.SCS_NUTS['M4']['hole'], 'x') for z in LEDGE_WALL_Z]
        shape = cut_all(shape, tools)
        if not left:
            shape = shape.mirror('YZ', (W / 2, 0, 0))
        name = 'Crossbar_side_ledge_' + side
        notes = ('Two identical SCS .059 in CRS ledges, R1.6 bend; rotate 180 degrees for the right wall. Flat 28.4 x 135, long enough for '
                 'powder coat or G90 hardware. Four SCS M4 nuts: two top at X12 / X24 for the crossbar, two wall at Z388 / Z400.')
        m.sheet(name, shape, 'crossbar_mounts', 1.5, notes, old=name, drawing_family='Crossbar_side_ledge_left')
        ax = (1, 0, 0) if left else (-1, 0, 0)
        xw = 0. if left else W; xn = x0 + t if left else W - x0 - t
        for i, xt in enumerate(LEDGE_TOP_X):
            x = xt if left else W - xt
            nut = f'Crossbar_ledge_SCS_nut_M4_{side}_{"inner" if i else "outer"}'
            m.nut(nut, (x, 148.2, top - 2 * t), (0, 0, 1), 'M4', name, 'crossbar_mounts')
            m.screw(f'Crossbar_release_M4x8_{side}_{"inner" if i else "outer"}', (x, 148.2, top), (0, 0, -1), 'M4', 8, nut, 'crossbar')
        for z in LEDGE_WALL_Z:
            nut = f'Crossbar_wall_SCS_nut_M4_{side}_{z:.2f}'
            m.nut(nut, (xn, 148.2, z), tuple(-a for a in ax), 'M4', name, 'crossbar_mounts')
            m.screw(f'Crossbar_wall_M4x8_{side}_{z:.2f}', (xw, 148.2, z), ax, 'M4', 8, nut, 'crossbar_mounts')
    from crossbar_interface import describe
    service = m.report['service_crossbar']
    service['custom_support_interface'] = describe(m.parts)
    service.update(top_z_mm=top, channel_mm=[431, yb - ya, CROSSBAR_LEG, t], span_y_mm=[ya, yb],
                   top_fixing_points=[[x, 148.2, top] for x in LEDGE_TOP_X + tuple(W - v for v in LEDGE_TOP_X)],
                   fixed_bracket_y_mm=[ya + t + 1.8, yb - t - 1.8], crossbar_to_GPU_nose_y_clearance_mm=service['gpu_nose_y_mm'] - yb)


# ------------------------------------------------------------------- cartridge

def tray(m, handhold_x):
    t, r = T059, R059
    y0, y1, z = 179.2, 469., 242.25
    plate = bx(4.5, y0, z, 435.5, y1, z + t)
    flanges = [bx(4.5, 198.2, z + t, 4.5 + t, 458.2, 254.25), bx(435.5 - t, 198.2, z + t, 435.5, 458.2, 254.25)]
    shape = form([plate] + flanges, [('y', (4.5, z), (1, 1), dict(span=(198.2, 458.2), relief=True)),
                                     ('y', (435.5, z), (-1, 1), dict(span=(198.2, 458.2), relief=True))], t, r)
    fixing = [(x, y) for x in (25., 209.5, 230.5, 415.) for y in (220., 439.)]
    tools = [hx(x, y, z, fab.SCS_NUTS['M3']['hole'], 'z') for x, y in fixing]
    tools += [hx(x, HANDHOLD_SCREW_Y, z, fab.SCS_NUTS['M3']['hole'], 'z') for x in handhold_x]
    # Slotted hold-down holes let the cartridge shift +/-1.5 in X to center the brackets in the rear apertures.
    tools += [obround('z', (x, HOLD_DOWN_Y, z), 7.5, 4.5, 'x') for x in HOLD_DOWN_X]
    tools += [hx(x, y, z, 3.3, 'z') for x in STIFFENER_RIVET_X for y in (203.5, 453.5)]
    tools += [bx(x - 6, TOE_COMB_Y - .5, z - 1, x + 6, TOE_COMB_Y + t + .5, z + 3) for x in comb_tab_x()]
    shape = cut_all(shape, tools)
    notes = ('SCS .059 in CRS tray, R1.6 partial side bends with reliefs. Twelve SCS M3 nuts: eight adapter and four handhold. Hold-down slots 4.5 x 7.5 allow +/-1.5 mm in X. Ten '
             'diameter 3.3 holes rivet the two stiffener angles. Four 12 x 2.5 slots take the toe-comb tabs.')
    p = m.sheet('GPU_tray_two_side_bends', shape, 'cassette', 1.5, notes, old='GPU_tray_two_side_bends', moving=True)
    m.drop(lambda q: q['name'].startswith(('Adapter_tray_PEM_M3_',)))
    for i, (x, y) in enumerate(fixing, 1):
        nut = f'Adapter_tray_SCS_nut_M3_{i}'
        m.nut(nut, (x, y, z), (0, 0, 1), 'M3', p['name'], moving=True)
        m.get(f'Adapter_M3x12_screw_{i}')['thread_host'] = nut
    return p


def stiffeners(m):
    """Two identical .059 in angles riveted under the tray; they replace the spot-welded hat channels."""
    t, r = T059, R059
    z = 242.25
    for name, y0, y1, corner, into in (('front', 199.2, 214.0, 214.0, -1), ('rear', 443.0, 457.8, 443.0, 1)):
        flat = bx(22, y0, z - t, 418, y1, z)
        leg_y = (y1 - t, y1) if into < 0 else (y0, y0 + t)
        leg = bx(22, leg_y[0], 228.25, 418, leg_y[1], z)
        shape = fold(union([flat, leg]), [], 'x', (corner, z), (into, -1), t, r)
        ry = 203.5 if name == 'front' else 453.5
        shape = cut_all(shape, [hx(x, ry, z, 3.3, 'z') for x in STIFFENER_RIVET_X])
        part = f'GPU_tray_riveted_stiffener_{name}'
        notes = 'SCS .059 in CRS angle 396 long, R1.6 bend. Five 97447A801 rivets join it to the tray; heads on the tray top, set from above.'
        m.sheet(part, shape, 'cassette', 1.5, notes, old=f'GPU_tray_spot_welded_channel_{146 if name == "front" else 399}', moving=True)
        for i, x in enumerate(STIFFENER_RIVET_X, 1):
            m.rivet(f'Tray_stiffener_{name}_rivet_{i}', (x, ry, z + T059), (0, 0, -1), 2 * t, ALUMINUM_RIVET, 'fasteners', moving=True)


def bracket_screws(parts):
    return sorted((p for p in parts if p['name'].startswith(('GPU_', 'Auxiliary_')) and p['name'].endswith('_M3x5_screw')),
                  key=lambda p: bounds(p['shape'])[0])


def screw_axes_x(parts):
    return [round((bounds(p['shape'])[0] + bounds(p['shape'])[3]) / 2, 4) for p in bracket_screws(parts)]


_AXES = []


COMB_SEGMENTS = 3          # seven notches each; every segment is under 12 in for the tighter SCS cut tolerance


def comb_segments():
    """Notch centers of each toe-comb segment."""
    centres = [x - 9.21 for x in _AXES]
    n = len(centres) // COMB_SEGMENTS
    return [centres[k * n:(k + 1) * n] for k in range(COMB_SEGMENTS)]


def comb_tab_x():
    """Front-tab centers: two per segment, on the second and fifth teeth."""
    return [c[i] + 10.16 for c in comb_segments() for i in (1, 4)]


def toe_comb(m):
    """Three identical self-aligning comb segments keep the 0.6 lateral and 0.44 fore-aft toe clearances without a weld."""
    t, r = T059, R059
    z0, z1 = 256.3, 256.3 + t
    coat = 2 * COAT.get('Upper_bank_toe_receiver_1', 0.)
    teeth_all = []
    m.drop(lambda q: q['name'] == 'Upper_bank_toe_receiver')
    for k, centres in enumerate(comb_segments(), 1):
        xa, xb = centres[0] - 10.16 + .5, centres[-1] + 10.16 - .5
        plate = bx(xa, TOE_COMB_Y, z0, xb, 469, z1)
        web = bx(xa, TOE_COMB_Y, 243.75, xb, TOE_COMB_Y + t, z1)
        shape = fold(union([plate, web]), [], 'x', (TOE_COMB_Y, z1), (1, -1), t, r)
        shape = cut_all(shape, [bx(c - 5.395 - coat / 2, 469 - 1.3 - coat, z0 - 1, c + 5.395 + coat / 2, 470, z1 + 1) for c in centres])
        # Rear tabs between the notches pass through panel slots; two front tabs drop into tray slots.
        teeth = [c + 10.16 for c in centres[:-1]]
        rear_tabs = [bx(x - 2.5, 469 - .01, z0, x + 2.5, 469 + T048 + 1.5, z1) for x in teeth]
        front_tabs = [bx(x - 4, TOE_COMB_Y, 243.75 - T059 + .25, x + 4, TOE_COMB_Y + t, 243.75 + .01) for x in (centres[1] + 10.16, centres[4] + 10.16)]
        shape = union([shape] + rear_tabs + front_tabs).clean()
        # A diameter 2 hole in the web hangs the segment for coating.
        shape = cut_all(shape, [hx(centres[2] + 10.16, TOE_COMB_Y, 246., 2.0, 'y')])
        notes = ('SCS .059 in CRS toe-comb segment, one of three, R1.6 bend. Seven notches 10.79 x 1.3 on 20.32 pitch keep 0.6 lateral and '
                 '0.44 fore-aft toe clearance. Six 5 mm rear tabs ride in 7 mm panel slots so the segment centers itself on the bracket toes; '
                 'two 8 mm front tabs drop into tray slots. No weld or fastener.')
        m.sheet(f'Upper_bank_toe_receiver_{k}', shape, 'cassette', 1.5, notes, moving=True, drawing_family='Upper_bank_toe_receiver_1',
                rear_tab_x_mm=teeth, color='#aebbc6')
        teeth_all += teeth
    return teeth_all


def handholds(m):
    t, r = T059, R059
    xs = []
    for p in sorted(m.find('Tray_handhold_'), key=lambda q: bounds(q['shape'])[0]):
        x0 = bounds(p['shape'])[0]
        grip = bx(x0, 182.2, 243.75, x0 + 28, 182.2 + t, 277.25)
        foot = bx(x0, 182.2, 243.75, x0 + 28, 199., 243.75 + t)
        shape = fold(union([grip, foot]), [], 'x', (182.2, 243.75), (1, 1), t, r)
        opening = cq.Workplane(obj=bx(x0 + 5, 180, 253.25, x0 + 23, 186, 271.25)).edges('|Y').fillet(3).val()
        shape = cut_all(shape, [opening] + [hx(x0 + dx, HANDHOLD_SCREW_Y, 243.75, 3.4, 'z') for dx in (7, 21)])
        b = bounds(shape)
        corners = [e for e in shape.Edges() if e.geomType() == 'LINE' and abs(e.Length() - t) < 1e-5 and abs(e.Center().z - b[5]) < 1e-5
                   and min(abs(e.Center().x - b[0]), abs(e.Center().x - b[3])) < 1e-5]
        assert len(corners) == 2
        shape = shape.fillet(3, corners)
        notes = ('SCS .059 in CRS handhold, R1.6 bend; grip plate at the front, foot behind it. Opening 18 x 18, R3; top corners R3. '
                 'Two M3 x 6 screws into SCS tray nuts at Y191.5. Not load-qualified. Ships G90 under either finish (too small for powder coat).')
        m.sheet(p['name'], shape, 'cassette', 1.5, notes, old=p['name'], moving=True, drawing_family='Tray_handhold_45', bolted_handhold=True)
        for dx in (7, 21):
            x = x0 + dx; xs.append(x)
            m.drop(lambda q, x=x: q['name'] in (f'Handhold_tray_PEM_M3_{x:g}', f'Handhold_M3x6_{x:g}'))
    m.drop(lambda q: q['name'].startswith(('Handhold_tray_PEM_M3_', 'Handhold_M3x6_')))
    return xs


def handhold_hardware(m, xs):
    for x in xs:
        nut = f'Handhold_tray_SCS_nut_M3_{x:g}'
        m.nut(nut, (x, HANDHOLD_SCREW_Y, 242.25), (0, 0, 1), 'M3', 'GPU_tray_two_side_bends', moving=True)
        m.screw(f'Handhold_M3x6_{x:g}', (x, HANDHOLD_SCREW_Y, 243.75 + T059), (0, 0, -1), 'M3', 6, nut, moving=True)


def rear_panel(m, teeth):
    """Twenty-one-slot rear panel (.048 in) and a separate tapped .074 in shelf for the GPU bracket screws."""
    t, r = T048, R048
    xs = _AXES; centres = [x - 9.21 for x in xs]
    xl, xr = 1.5 + CARTRIDGE_RETURN_GAP, W - 1.5 - CARTRIDGE_RETURN_GAP
    st = T074; web_top = SHELF_TOP - st
    zb, rtop = 243.75, 262.
    web = bx(xl, 469, zb, xr, 469 + t, web_top)
    # The first aperture sits too close to a full-height left bend, so the left return stops below the apertures.
    returns = [bx(xl, 469, zb, xl + t, CARTRIDGE_REAR, rtop), bx(xr - t, 469, zb, xr, CARTRIDGE_REAR, web_top)]
    shelf_tab_x = [xs[i] + 10.16 for i in (0, 6, 13, 19)]
    tabs = [bx(x - 3, 469, web_top - .01, x + 3, 469 + t, SHELF_TOP - .2) for x in shelf_tab_x]
    shape = union([web] + returns + tabs)
    shape = cut_all(shape, [bx(xl - .01, 469 - 1, rtop, xl + r + t + .5, 469 + t + .01, rtop + t)])
    shape = fold(shape, [], 'z', (xl, 469), (1, 1), t, r, span=(zb, rtop))
    shape = fold(shape, [], 'z', (xr, 469), (-1, 1), t, r, span=(zb, web_top))
    gw = 197.35 + 72.25
    tools = [bx(c - 7.5, 468, gw - .67, c + 7.5, 471, gw - .67 + 100.5) for c in centres]
    tools += [bx(x - 3.5, 468, 256.3 - .1, x + 3.5, 471, 256.3 + T059 + .1 + 2 * COAT.get(PANEL, 0.)) for x in teeth]
    tools += [through_x(CASSETTE_SCREW_Y[0], CASSETTE_SCREW_Z[0], fab.SCS_NUTS['M3']['hole'])]
    tools += [hx(W, CASSETTE_SCREW_Y[0], CASSETTE_SCREW_Z[1], fab.SCS_NUTS['M3']['hole'], 'x')]
    shape = cut_all(shape, tools)
    notes = ('SCS .048 in CRS panel, R1.14 side bends; 21 apertures 15 x 100.5 on 20.32 pitch. The left return stops below the apertures '
             'so the first aperture stays 6 mm outside the bend zone; the right return is full height. Twenty 7 x 1.7 slots carry the '
             'self-aligning toe comb. Three SCS M3 nuts for the cartridge side screws; flush tabs on the top edge locate the tapped shelf.')
    p = m.sheet(PANEL, shape, 'cassette', 1.2, notes, old=PANEL, moving=True)
    p.pop('tapped', None)
    # Separate tapped shelf: plate on the web top edge, a rear leg and one left end flange.
    s, sr = T074, R074
    zone = sr + s
    ef_y0 = 469 + t + .3
    x_end = xr - t - 1.5
    plate = bx(xl, 469, web_top, x_end, SHELF_REAR, SHELF_TOP)
    # The leg ends leave a full minimum flange beside the end-flange bend.
    leg_x = (xl + zone + 6.75, x_end - 3.)
    leg = bx(leg_x[0], SHELF_REAR - s, 356., leg_x[1], SHELF_REAR, web_top)
    end = bx(xl, ef_y0, 354., xl + s, SHELF_REAR, web_top)
    shelf = form([plate, leg, end], [('x', (SHELF_REAR, SHELF_TOP), (-1, -1), dict(span=leg_x, relief=True)),
                                     ('y', (xl, SHELF_TOP), (1, -1), dict(span=(ef_y0, SHELF_REAR), relief=True))], s, sr)
    stools = [hx(x, SHELF_SCREW_Y, SHELF_TOP, fab.SCS_TAP['hole'], 'z') for x in xs]
    stools += [bx(x - 4.1, 468, web_top - 1, x + 4.1, 469 + t + .1 + 2 * COAT.get('GPU_bracket_tapped_shelf', 0.), SHELF_TOP + 1) for x in shelf_tab_x]
    stools += [hx(0, CASSETTE_SCREW_Y[1], CASSETTE_SCREW_Z[1], fab.SCS_NUTS['M3']['hole'], 'x')]
    shelf = cut_all(shelf, stools)
    notes = ('SCS .074 in CRS GPU bracket shelf, R1.6 bends: rear leg and left end flange. Twenty-one SCS-tapped M3 holes (draw 2.6) on '
             '20.32 pitch, 5.08 behind the panel face, take the M3 x 5 bracket screws; 1.88 mm thread length. Notches 8.2 wide fit the '
             '6 mm panel tabs and let the shelf shift +/-1 mm to align with the brackets. One SCS M3 nut on the end flange.')
    m.sheet('GPU_bracket_tapped_shelf', shelf, 'cassette', 2.0, notes, moving=True, scs_taps=[[x, SHELF_SCREW_Y, SHELF_TOP] for x in xs])
    for q in bracket_screws(m.parts):
        q['thread_host'] = 'GPU_bracket_tapped_shelf'
    m.drop(lambda q: q['name'].startswith(('PEM_M3_Full_width_twenty_one_slot', 'left_cassette_rear_', 'right_cassette_rear_')))
    joints = [('left', CASSETTE_SCREW_Y[0], CASSETTE_SCREW_Z[0], xl + t, p['name']), ('left', CASSETTE_SCREW_Y[1], CASSETTE_SCREW_Z[1], xl + s, 'GPU_bracket_tapped_shelf'),
              ('right', CASSETTE_SCREW_Y[0], CASSETTE_SCREW_Z[0], xr - t, p['name']), ('right', CASSETTE_SCREW_Y[0], CASSETTE_SCREW_Z[1], xr - t, p['name'])]
    for side, y, z, xn, host in joints:
        xw, ax = (0., (1, 0, 0)) if side == 'left' else (W, (-1, 0, 0))
        nut = f'Cartridge_rear_SCS_nut_M3_{side}_{z:g}'
        m.nut(nut, (xn, y, z), tuple(-a for a in ax), 'M3', host, moving=True)
        m.screw(f'{side}_cassette_rear_M3x8_{z:g}', (xw, y, z), ax, 'M3', 8, nut, 'rear_release')
    return shelf_tab_x


# ------------------------------------------------------------------ rear closure

def rear_closure(m):
    """.074 in flat frame screwed to the body returns, the cable-entry base and the lengthened cap.

    The frame is 0.12 thinner than before, so the mesh, washers and entry parts behind it move 0.12 forward.
    """
    s = T074
    shift = FRAME_REAR - 493.5
    old = m.get('Fixed_rear_mesh_frame')
    frame = cq.Workplane(obj=bx(1.5, FRAME_FRONT, FRAME_BOTTOM, W - 1.5, FRAME_REAR, FRAME_TOP)).edges('|Y').fillet(3).val()
    for xa, xb in ((22, 120), (320, 418)):
        frame = frame.cut(cq.Workplane(obj=bx(xa, FRAME_FRONT - 1, FRAME_BOTTOM + 12, xb, FRAME_REAR + 1, FRAME_TOP - 13)).edges('|Y').fillet(3).val())
    for a, b in ((12, 37), (403, 428)):
        frame = frame.fuse(bx(a, FRAME_FRONT, FRAME_TOP - 19, b, FRAME_REAR, FRAME_TOP)).clean()
    frame = frame.cut(bx(150, FRAME_FRONT - 1, MCIO_NOTCH, 290, FRAME_REAR + 1, FRAME_TOP + 5))
    mesh_fix = {i: [tuple(v) for v in m.get(f'Stock_hex_rear_mesh_{i}')['mounting_holes_xz']] for i in (1, 2)}
    taps = [p for v in mesh_fix.values() for p in v] + [(x, MCIO_NOTCH - 6) for x in (143, 297)]
    nuts = [(25, LID_RETENTION_Z), (W - 25, LID_RETENTION_Z)] + [(x, MCIO_CAP_SCREW_Z) for x in (143, 297)]
    tools = [hx(x, FRAME_FRONT, z, fab.SCS_TAP['hole'], 'y') for x, z in taps]
    tools += [hx(x, FRAME_FRONT, z, fab.SCS_NUTS['M3']['hole'], 'y') for x, z in nuts]
    tools += [hx(x, FRAME_FRONT, z, 3.4, 'y') for x in (REAR_RIVET_X, W - REAR_RIVET_X) for z in REAR_RIVET_Z]
    frame = cut_all(frame, tools)
    notes = ('Flat SCS .074 in CRS frame, front face Y491.5. Four diameter 3.4 holes at X10 / X430 take M3 x 6 screws into SCS nuts on the body returns. Ten SCS-tapped M3 holes '
             '(draw 2.6) for mesh clamps and the cable-entry base; four SCS M3 nuts on the front face for the lid retention and cap screws. '
             'The frame stays installed during cartridge removal.')
    data = {k: v for k, v in old.items() if k in ('fixed_mesh_frame', 'integral_rivet_mount')}
    p = m.sheet('Fixed_rear_mesh_frame', frame, 'rear_vent', 2.0, notes, old='Fixed_rear_mesh_frame', **data)
    p['rivet_holes_xz'] = [(x, z) for x in (REAR_RIVET_X, W - REAR_RIVET_X) for z in REAR_RIVET_Z]
    p['scs_taps'] = [[x, FRAME_FRONT, z] for x, z in taps]
    # Screws into SCS nuts on the body returns replace the blind rivets: the nuts project 1.5 inside instead of a 4.6 rivet tail.
    m.drop(lambda q: q['name'].startswith('Rear_frame_rivet_'))
    for i, (x, z) in enumerate(p['rivet_holes_xz'], 1):
        q = m.screw(f'Rear_frame_M3x6_{i}', (x, FRAME_REAR, z), (0, -1, 0), 'M3', 6, f'Rear_frame_SCS_nut_M3_{i}', 'rear_frame_mounts')
        q['notes'] = 'Head outside the frame; SCS nut on the body return inside. Fit before the cartridge, mesh, lid or cable entry.'
    # Mesh blanks, washers and screws sit on the thinner frame.
    m.drop(lambda q: q['name'].startswith(('Rear_mesh_M3x3_', 'Rear_mesh_M3_large_washer_')))
    for i, fixes in mesh_fix.items():
        mesh = m.get(f'Stock_hex_rear_mesh_{i}')
        # The upper outer notches deepen 2 mm to clear the longer lid tabs.
        mesh['shape'] = mesh['shape'].translate((0, shift, 0)).cut(union([bx(a, FRAME_REAR - 1, FRAME_TOP - 19, b, FRAME_REAR + 2, FRAME_TOP + 2) for a, b in ((12, 37), (403, 428))])).clean()
        mesh['blank_notches_xz'] = [[12. if n[0] < 220 else 403., FRAME_TOP - 19, 25., 24] for n in mesh['blank_notches_xz']]
        for x, z in fixes:
            yw = FRAME_REAR + .9144
            m.hardware(f'Rear_mesh_M3_large_washer_{x:g}_{z:g}', cyl(x, yw, z, 4.5, .8, (0, 1, 0)).cut(cyl(x, yw - 1, z, 1.6, 3, (0, 1, 0))),
                       catalog='91116A120', specification='M3 large washer, 9 OD x 0.8 nominal')
            m.screw(f'Rear_mesh_M3x3_{x:g}_{z:g}', (x, yw + .8, z), (0, -1, 0), 'M3', 3, 'Fixed_rear_mesh_frame')
    # Cable entry: base on the frame, cap web on the base, 8.5 mm cap flange.
    base_y = FRAME_REAR
    top = ENTRY_TOP
    base = bx(138, base_y, FRAME_BOTTOM, 302, base_y + T059, top).cut(bx(150, base_y - 1, MCIO_NOTCH, 290, base_y + 3, top + 1))
    base = cut_all(base, [hx(x, base_y, z, 3.4, 'y') for x in (143, 297) for z in (MCIO_NOTCH - 6, MCIO_CAP_SCREW_Z)])
    m.sheet('Rear_MCIO_lower_U_frame_140x35_entry', base, 'external_entry', 1.5,
            'SCS .059 in CRS flat frame. 140 wide x 33.9 high opening below the cap. Two M3 x 5 base screws into SCS taps; two cap screw clearance holes.',
            old='Rear_MCIO_lower_U_frame_140x35_entry', color='#304553')
    t, r = T059, R059
    cy = base_y + T059
    strip = bx(138, cy, top - 8.5, 302, cy + t, top)
    legs = [bx(a, cy, top - 22, a + 10, cy + t, top) for a in (138, 292)]
    flange = bx(138, cy, top - t, 302, cy + 8.5, top)
    cap = form([strip, flange] + legs, [('x', (cy, top), (1, -1))], t, r)
    cap = cut_all(cap, [hx(x, cy, MCIO_CAP_SCREW_Z, 3.4, 'y') for x in (143, 297)])
    m.sheet('Rear_MCIO_removable_folded_brush_cap', cap, 'external_entry', 1.5,
            'SCS .059 in CRS cap, R1.6 bend, 8.5 mm flange with a full-width 8.5 mm web for flange contact. Remove two M3 x 8 screws for connector passage.',
            old='Rear_MCIO_removable_folded_brush_cap', color='#304553')
    m.drop(lambda q: q['name'].startswith(('Rear_MCIO_cap_M3x', 'Rear_MCIO_base_M3x', 'Rear_MCIO_lower_brush', 'Rear_MCIO_upper_brush')))
    for x in (143, 297):
        nut = f'SCS_M3_nut_rear_frame_cap_{x}'
        m.nut(nut, (x, FRAME_FRONT, MCIO_CAP_SCREW_Z), (0, 1, 0), 'M3', 'Fixed_rear_mesh_frame', 'entry_fasteners')
        m.screw(f'Rear_MCIO_cap_M3x8_{x}', (x, cy + t, MCIO_CAP_SCREW_Z), (0, -1, 0), 'M3', 8, nut, 'entry_fasteners')
        m.screw(f'Rear_MCIO_base_M3x5_{x}', (x, base_y + T059, MCIO_NOTCH - 6), (0, -1, 0), 'M3', 5, 'Fixed_rear_mesh_frame', 'entry_fasteners')
    brush = dict(role='reference', group='brush', color='#303a41', visible=True, moving=False)
    m.parts.append(dict(name='Rear_MCIO_lower_brush_strip', shape=bx(150, base_y + .2, MCIO_NOTCH, 290, base_y + 1.2, 425), **brush))
    m.parts.append(dict(name='Rear_MCIO_upper_brush_strip', shape=bx(150, base_y + .2, 425, 290, base_y + 1.2, top - 8.5 - .5), **brush))


PANEL = 'Full_width_twenty_one_slot_rear_with_side_returns'
# Per-part finish: G90 where SCS allows it, powder coat where G90 cannot carry the part's hardware, and G90 where a
# part is too small to powder coat. `powder_coat` and `g90` force one finish where SCS allows it.
G90_ONLY = ('Tray_handhold_',)
POWDER_ONLY = ('signal_side_cable_restraint_angle', 'power_side_cable_restraint_angle')
COAT = {}


def finish_for(name, finish):
    if name.startswith(G90_ONLY):
        return 'g90'
    if name.startswith(POWDER_ONLY):
        return 'powder_coat'
    return 'powder_coat' if finish == 'powder_coat' else 'g90'


def cover_frame(m):
    """Front-cover frame: diameter 4.5 mounting holes absorb the cover-to-carrier position stack."""
    p = m.get('Front_full_face_mesh_clamping_frame')
    mesh = m.get('Stock_hex_perforated_mesh_cut_to_size')
    b = bounds(p['shape'])
    shape = cut_all(p['shape'], [cyl(x, b[1] - 1, z, 2.25, 4, (0, 1, 0)) for x, z in mesh['mounting_holes_xz']])
    notes = p['notes'] + ' SendCutSend build: five mounting holes diameter 4.5 for the cover position stack and coating; large washers bridge them.'
    m.sheet(p['name'], shape, p['group'], 1.5, notes, old=p['name'], rivet_holes_xz=p['rivet_holes_xz'])


def apply(parts, report, finish='recommended'):
    """Rebuild the module for SendCutSend; returns the report section."""
    m = Module(parts, report)
    COAT.clear()
    for name in ('Upper_bank_toe_receiver_1', PANEL, 'GPU_bracket_tapped_shelf'):
        COAT[name] = fab.DESIGN_COATING_PER_FACE_MM if finish_for(name, finish) == 'powder_coat' else 0.
    _AXES[:] = screw_axes_x(parts)
    assert len(_AXES) == 21
    handhold_x = handholds(m)
    u_body(m)
    lid(m)
    intake = next(p['name'] for p in parts if p['name'].startswith('Upper_module_front_carrier_'))[len('Upper_module_front_carrier_'):]
    front_carrier(m, intake)
    rack_ears(m)
    rear_sill(m)
    adapter(m)
    bearing_frame(m, handhold_x)
    restraint_angles(m)
    crossbar(m)
    tray(m, handhold_x)
    handhold_hardware(m, handhold_x)
    stiffeners(m)
    teeth = toe_comb(m)
    rear_panel(m, teeth)
    rear_closure(m)
    cover_frame(m)
    for p in parts:
        assert p.get('catalog') not in ('95185A530', '95185A590'), ('Unconverted catalog press nut', p['name'])
    threads = []
    for p in parts:
        if p.get('scs_installed'):
            b = bounds(p['shape'])
            threads.append(dict(host=p['thread_host'], centre=[round((b[k] + b[k + 3]) / 2, 3) for k in range(3)], thread=p['specification'][:2],
                                status='SCS-installed self-clinching nut', catalog=p['catalog']))
        for c in p.get('scs_taps', []):
            threads.append(dict(host=p['name'], centre=c, thread='M3', status='SCS-tapped hole, drawn 2.6', catalog=''))
    report['panel_threads'] = threads
    report['fixed_rear_closure'].update(
        rear_frame_inner_y_mm=FRAME_FRONT, frame_thickness_mm=T074, rivet_holes_xz_mm=None, rivet_catalog=None, grip_stack_mm=None,
        attachment='Four M3 x 6 screws through the frame into SCS nuts on integral body returns',
        screw_holes_xz_mm=m.get('Fixed_rear_mesh_frame')['rivet_holes_xz'], hole_diameter_mm=3.4,
        return_inside_radius_mm=R059, return_width_mm=RETURN_WIDTH, rear_return_tangent_y_mm=round(FRAME_FRONT - R059 - T059, 3),
        rivet_tail_front_y_mm=None, inside_nut_front_y_mm=round(FRAME_FRONT - T059 - fab.SCS_NUTS['M3']['height'], 3),
        screw_tip_front_y_mm=round(FRAME_REAR - 6, 3),
        cartridge_rear_y_mm=dict(side_returns=CARTRIDGE_REAR, shelf=SHELF_REAR, middle=483.0), lid_rear_y_mm=round(FRAME_REAR + T059, 3),
        lid_retention='Two M3 x 5 screws through 3.4 x 8.4 tab slots into SCS nuts on the frame front face',
        installation='Screw the frame to the body-return nuts before installing the cartridge, mesh, lid or cable entry.')
    finishes = {}
    for name in m.changed:
        q = next((q for q in parts if q['name'] == name), None)
        if q is not None and q['role'] == 'fabricated':
            q['scs_finish'] = finishes[name] = finish_for(name, finish)
    report['front'].update(carrier_thickness_mm=T074, cover_nuts='SCS M3 nuts on the carrier rear face')
    return dict(profile='sendcutsend', finish=finish, rebuilt_parts=sorted(set(m.changed)), part_finishes=finishes,
                design_coating_allowance_mm={k: v for k, v in COAT.items()},
                gauges={k: v['gauge'] for k, v in fab.SCS_GAUGES.items()}, design_coating_per_face_mm=fab.DESIGN_COATING_PER_FACE_MM,
                gaps_mm=dict(insert_to_wall=INSERT_GAP, lid_return_to_wall=LID_GAP, cartridge_return_to_wall=CARTRIDGE_RETURN_GAP),
                side_joint_z_mm=list(SIDE_JOINT_Z), lid_guide_y_mm=list(LID_PIN_Y), crossbar_y_mm=list(CROSSBAR_Y))

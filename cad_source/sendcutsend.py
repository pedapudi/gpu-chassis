"""SendCutSend (SCS) revision of the 5U upper module.

`apply` runs after the original manufacturing revision, only for the
`sendcutsend` fabricator profile and only for the modular variants. It
rebuilds every custom module sheet part as one continuous formed sheet of an
SCS gauge at the SCS inside bend radius, replaces every weld, formed thread
and embossed feature with rivets, screws, SCS-installed hardware or SCS-tapped
holes, and moves features out of the bend distortion zones. Parts that
used to span between the two walls are now either flat or fixed to one wall,
so bend tolerances never have to be taken up with shims. The original design is untouched; the default profile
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
# The lid hangs between the walls with a gap that covers the worst-case stack in scs-stackups.json.
LID_GAP = 1.45
CARTRIDGE_REAR = 485.0    # rear limit of the cartridge side returns and shelf end flanges
SHELF_REAR = 483.5        # shelf plate and rear leg, clear of the rear frame's lip
# The rear frame is a tray: its face is level with the wall ends, and its flanges and lip point forward.
# They stop at FRAME_TIP, 6.5 behind the cartridge, so the cartridge lifts straight out.
FRAME_REAR = 505.5
FRAME_FRONT = FRAME_REAR - T074
FRAME_RETURN = 14.
FRAME_TIP = FRAME_REAR - FRAME_RETURN
FRAME_BOTTOM, FRAME_TOP = 375.32, 440.   # 2.5 below the lid underside for the lid-height stack
# Front plate: flat, 482.6 wide, so it is also the rack face. Two corner angles tie it to the walls.
CORNER_SCREW_X = 10.3
CORNER_SCREW_Z = (237., 250., 409.5)
CORNER_WALL_Y = 13.5
CORNER_WALL_Z = (242.5, 296.4, 350.1, 404.)
BODY_FRONT = 3.0
LID_FRONT = 4.0
# Two identical side angles carry the cartridge; each is fixed to its own wall.
ANGLE_Y = (179.2, 466.)
ANGLE_WALL_Y = (195., 280.07, 365.13, 450.2)
ANGLE_WALL_Z = 232.45
RESTRAINT_NUT_Z = (253.5, 272.25)
CROSSBAR_Y = (130.7, 165.7)
CROSSBAR_TOP = 417.75
CROSSBAR_LEG = 17.
LEDGE_WALL_Z = (388., 400.)
LEDGE_TOP_X = (12., 24.)
LID_PIN_Y = (118.2, 170.)
LID_PIN_Z = 434.
LID_RETENTION_Z = 431.5
# Screws pass through the walls into threads in the frame's side flanges, 9.2 from the face so each hole clears the bend.
FRAME_TAP_Y = FRAME_REAR - 9.2
# The lip closes the gap between the frame and the bracket shelf. It stops short of the side bends, which leaves both bends clear.
FRAME_LIP_X = (12., W - 12.)
# Lower mesh rivets: the hole edge stays 6 from the lip's bend centerline.
MESH_RIVET_LOW = FRAME_BOTTOM + 9.5
REAR_JOINT_Z = (387.5, 428.)
MCIO_CAP_SCREW_Z = 429.5
ENTRY_TOP = 439.
ENTRY_X = (150., 290.)
CAP_WEB = 8.5
LID_TABS = ((15., 35.), (W - 35., W - 15.))
MCIO_NOTCH = 407.5
SILL_RIVET_Y = 459.25
SILL_RIVET_X = (40., 130., 220., 310., 400.)
# Panel-to-sill screws: the outer pair sits beside the panel returns, where the panel is stiffest.
SILL_SCREW_X = (22., 153., 287., 418.)
SILL_SCREW_Z = 234.
# Panel-to-tray screws sit on the teeth between bracket notches; indices count teeth from the left.
TRAY_SCREW_TEETH = (0, 5, 10, 15, 19)
TRAY_SCREW_Z = 251.1
TOE_NOTCH = 13.2
HANDHOLD_SCREW_Y = 191.5
HOLD_DOWN_Y = 189.5
HOLD_DOWN_X = (12.3, W - 12.3)
SHELF_TOP = 374.46
SHELF_SCREW_Y = 474.08
SHELF_SCREW = (476.95, 362.25)     # Y, Z of the one shelf-to-panel screw
ALUMINUM_RIVET = '97447A801'
# The 9.5 mm head bridges the mesh openings, so mesh joints need no backing washer. Order by specification.
LARGE_FLANGE_RIVET = 'LF-3.2'
LARGE_FLANGE_TEXT = '3.2 mm (1/8 in) blind rivet, 9.5 mm large-flange head, 1.6-3.2 mm grip'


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
    head_r, head_h = (4.75, 1.1) if catalog == LARGE_FLANGE_RIVET else (3.25, .8)
    body = union([cyl(0, 0, -head_h, head_r, head_h), cyl(0, 0, 0, 1.6, grip), cyl(0, 0, grip, 3.25, 3.)])
    return orient(body, head_point, axis)


def standoff_shape(point, axis):
    """SCS-installed M4 self-clinching standoff; `point` is the sheet face on the flange side, `axis` points into the sheet."""
    s = fab.SCS_STANDOFF
    body = union([cyl(0, 0, 0, s['od'] / 2, s['length']), cyl(0, 0, -s['flange'], s['flange_od'] / 2, s['flange'])])
    return orient(body.cut(cyl(0, 0, -1, s['diameter'] / 2, s['length'] + 2)), point, axis)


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
        lo, hi, spec = {ALUMINUM_RIVET: (1.5, 3.5, '3.2 mm aluminum blind rivet, 1.5-3.5 mm grip'), LARGE_FLANGE_RIVET: (1.6, 3.2, LARGE_FLANGE_TEXT)}[catalog]
        assert lo - 1e-6 <= grip <= hi + 1e-6, (name, grip)
        return self.hardware(name, rivet_shape(head, axis, grip, catalog), group, moving, catalog='' if catalog == LARGE_FLANGE_RIVET else catalog, specification=spec, grip_mm=round(grip, 3))


# ---------------------------------------------------------------- shell parts

def u_body(m):
    """Floor and two walls: one channel with two bends. The rear returns belong to the rear frame."""
    t, r = T059, R059
    floor = bx(0, BODY_FRONT, BOTTOM, W, 485, BOTTOM + t)
    walls = [bx(x, BODY_FRONT, BOTTOM + t, x + t, 485, WALL_TOP) for x in (0, W - t)]
    ext = [bx(x, 484.99, FRAME_BOTTOM, x + t, FRAME_REAR, FRAME_TOP) for x in (0, W - t)]
    shape = form([floor] + walls + ext, [('y', (0, BOTTOM), (1, 1), dict(span=(BODY_FRONT, 485))), ('y', (W, BOTTOM), (-1, 1), dict(span=(BODY_FRONT, 485)))], t, r)
    tools = [cq.Workplane().add(box(x, 108.2, BOTTOM - 1, 195, 65, 5)).edges('|Z').fillet(6).val() for x in (15, 230)]
    tools += [hx(x, y, BOTTOM, 4.5, 'z') for x in (40, 400) for y in (80, 242.5, 410)]
    tools += [hx(x, SILL_RIVET_Y, BOTTOM, 3.3, 'z') for x in SILL_RIVET_X]
    side = [(y, LID_PIN_Z, fab.SCS_TAP['hole']) for y in LID_PIN_Y]
    side += [(CORNER_WALL_Y, z, 3.4) for z in CORNER_WALL_Z]
    side += [(143.2, z, 3.4) for z in RESTRAINT_NUT_Z]
    side += [(y, ANGLE_WALL_Z, 3.4) for y in ANGLE_WALL_Y]
    # Diameter 4.5 absorbs the worst-case position error between the frame taps and the wall.
    side += [(FRAME_TAP_Y, z, 4.5) for z in REAR_JOINT_Z]
    tools += [through_x(y, z, d) for y, z, d in side]
    # Horizontal slots let each ledge slide +/-1 mm to meet the crossbar before its wall screws are tightened.
    tools += [obround('x', (x, 148.2, z), 6.5, 4.5, 'y') for z in LEDGE_WALL_Z for x in (0, W)]
    shape = cut_all(shape, tools)
    notes = ('SCS .059 in CRS channel with two R1.6 bends. Walls 219.75 high to meet the SCS channel rule. Lid guide holes are SCS-tapped M3 '
             '(draw 2.6). Six diameter 4.5 floor holes mount the module to the RM53-502 lid; use the floor as the drilling template. '
             'Five diameter 3.3 floor holes take the rear-sill rivets. No nuts are installed in this part.')
    p = m.sheet('Upper_module_U_body_with_cable_passages', shape, 'shell', 1.5, notes, old='Upper_module_U_body_with_cable_passages')
    p['scs_taps'] = [[x, y, LID_PIN_Z] for y in LID_PIN_Y for x in (0., W)]
    m.drop(lambda q: q['name'].startswith('PEM_M4_Upper_module_U_body'))
    return p


def lid(m):
    """Lid with integral side returns inside the walls, two rear tabs and L-slots for the guide screws."""
    t, r = T059, R059
    x0, x1 = 1.5 + LID_GAP, W - 1.5 - LID_GAP
    rear = FRAME_REAR + T059  # rear-tab outer face; the tab's inner face bears on the frame
    top = bx(x0, LID_FRONT, H - t, x1, rear, H)  # front edge clears the front plate even when the tabs seat first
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
             'and Y170. Slide rearward 10 mm, then lift. Rear tab slots 3.4 x 10.7 vertical (+3.3 / -4) take two M3 x 6 screws into SCS nuts on the rear frame.')
    m.sheet('Upper_module_lid_with_rear_tabs', shape, 'lid', 1.5, notes, old='Upper_module_lid_with_rear_tabs')
    m.drop(lambda q: q['name'].startswith(('Lid_pin_', 'Lid_rear_retention_')))
    for y in LID_PIN_Y:
        for side, x, ax in (('left', 0., (1, 0, 0)), ('right', W, (-1, 0, 0))):
            m.screw(f'Lid_pin_{side}_M3x8_{y:g}', (x, y, LID_PIN_Z), ax, 'M3', 8, 'Upper_module_U_body_with_cable_passages', 'lid_guides')
    for x in (25, W - 25):
        m.nut(f'SCS_M3_nut_rear_frame_lid_retention_{x:g}', (x, FRAME_FRONT, LID_RETENTION_Z), (0, 1, 0), 'M3', 'Fixed_rear_mesh_frame')
        m.screw(f'Lid_rear_retention_M3x6_{x:g}', (x, rear, LID_RETENTION_Z), (0, -1, 0), 'M3', 6, f'SCS_M3_nut_rear_frame_lid_retention_{x:g}', 'lid_screws')
    return rear


def fan_rows(m, intake):
    """Fan layout; the five 80 mm fans move from 84 to 83 mm pitch so the outer ones clear the corner-angle tabs."""
    from build_modular import INTAKES
    rows = []
    for row in INTAKES[intake]:
        row = dict(row)
        if row['size'] == 80:
            old = row['xs']; row['xs'] = tuple(W / 2 + 83. * (i - 2) for i in range(5))
            for p in m.parts:
                b = bounds(p['shape']); x, z = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
                if (p['group'] == 'fans' or 'self_tapping' in p['name']) and abs(z - row['z']) < 41:
                    i = min(range(5), key=lambda k: abs(old[k] - x))
                    p['shape'] = p['shape'].translate((row['xs'][i] - old[i], 0, 0))
        rows.append(row)
    return rows


def front_plate(m, intake):
    """Flat fan plate, 482.6 wide: it replaces the formed carrier and both rack ears."""
    from build_modular import GRILLE_FIX, fan_axes
    t = T074; name = 'Upper_module_front_carrier_' + intake
    rows = fan_rows(m, intake)
    plate = cq.Workplane(obj=bx(-21.3, 0, BOTTOM, W + 21.3, t, H)).edges('|Y').fillet(5).val()
    # Openings stop at X11, outside the corner-angle joint; only the outer 140 mm openings lose a 1 mm sliver.
    keep = bx(11, -2, BOTTOM - 1, W - 11, 5, H + 1); tools = []
    for row in rows:
        tools += [cyl(x, -1, row['z'], row['opening'] / 2, 5, (0, 1, 0)).intersect(keep) for x in row['xs']]
        for z in sorted({z for _, z in fan_axes(row)}):
            xs = sorted(x for x, zz in fan_axes(row) if zz == z); i = 0
            while i < len(xs):
                pair = i + 1 < len(xs) and xs[i + 1] - xs[i] < 25
                x = (xs[i] + xs[i + 1]) / 2 if pair else xs[i]
                tools.append(obround('y', (x, 0, z), xs[i + 1] - xs[i] + 9 if pair else 9, 5.5, 'x')); i += 2 if pair else 1
    tools += [hx(x, 0, z, fab.SCS_STANDOFF['hole'], 'y') for x, z in GRILLE_FIX]
    # Horizontal slots take up the wall-spacing and bend tolerance of the corner angles.
    tools += [obround('y', (x, 0, z), 6.4, 3.4, 'x') for x in (CORNER_SCREW_X, W - CORNER_SCREW_X) for z in CORNER_SCREW_Z]
    tools += [obround('y', (x, 0, BOTTOM + 21.825 + 44.45 * i), 9.5, 6.6, 'x') for x in (-12.55, W + 12.55) for i in range(5)]
    shape = cut_all(plate, tools)
    notes = ('Flat SCS .074 in CRS plate, 482.6 wide; it is both the fan plate and the rack face. EIA slots 9.5 x 6.6. Five SCS M4 x 6 standoffs, '
             'flanges on the fan side, carry the front cover. Six slotted holes take the corner-angle screws.')
    m.sheet(name, shape, 'shell', 2.0, notes, old=name)
    m.drop(lambda q: q['name'].startswith(('PEM_M3_Upper_module_front_carrier_', 'Front_side_M3x', 'Front_side_nut_', 'Screw_mounted_3mm_rack_ear_', 'Rack_ear_')))
    return name, rows


def corner_angles(m, plate):
    """Two mirror-image angles, each fixed to one wall, with tapped tabs behind the front plate."""
    t, r = T059, R059; y = T074; end = y + r + t
    rows = ((225.5, 257.), (403., 421.))
    shape = union([bx(t, end - .01, 225.5, 2 * t, 20.5, 421.)] + [q for a, b in rows for q in (bx(t, y, a, 2 * t, end, b), bx(t, y, a, 13.7, y + t, b))])
    for a, b in rows:
        shape = fold(shape, [], 'z', (t, y), (1, 1), t, r, span=(a, b))
    tools = [bx(1, 0, rows[0][1], 4, y + 5.03, rows[1][0])]   # relief between the two tabs
    tools += [hx(0, CORNER_WALL_Y, z, fab.SCS_NUTS['M3']['hole'], 'x') for z in CORNER_WALL_Z]
    tools += [hx(CORNER_SCREW_X, y, z, fab.SCS_TAP['hole'], 'y') for z in CORNER_SCREW_Z]
    shape = cut_all(shape, tools)
    for side, xw, ax in (('left', 0., (1, 0, 0)), ('right', W, (-1, 0, 0))):
        left = side == 'left'; name = 'Front_corner_angle_' + side
        notes = ('SCS .059 in CRS angle, R1.6 bend; left and right are mirror images. Four SCS M3 nuts take screws through the wall; three SCS-tapped '
                 'M3 holes in the tabs take screws through the front plate. Each angle screws to one wall.')
        x = CORNER_SCREW_X if left else W - CORNER_SCREW_X
        m.sheet(name, shape if left else shape.mirror('YZ', (W / 2, 0, 0)), 'shell', 1.5, notes, scs_taps=[[x, y, z] for z in CORNER_SCREW_Z])
        xn = 2 * t if left else W - 2 * t
        for z in CORNER_WALL_Z:
            nut = f'SCS_M3_nut_corner_angle_{side}_{z:g}'
            m.nut(nut, (xn, CORNER_WALL_Y, z), tuple(-a for a in ax), 'M3', name, 'fasteners')
            m.screw(f'Corner_angle_wall_M3x6_{side}_{z:g}', (xw, CORNER_WALL_Y, z), ax, 'M3', 6, nut, 'fasteners')
        for z in CORNER_SCREW_Z:
            m.screw(f'Front_plate_M3x6_{side}_{z:g}', (x, 0, z), (0, 1, 0), 'M3', 6, name, 'fasteners')


def front_cover(m, plate):
    """The cover frame bears on five standoffs in the front plate; the mesh is cut back around them."""
    s = fab.SCS_STANDOFF
    frame, mesh = m.get('Front_full_face_mesh_clamping_frame'), m.get('Stock_hex_perforated_mesh_cut_to_size')
    seat = T074 - s['length']                      # front end of the standoffs
    shift = seat - (bounds(frame['shape'])[1] + T059)
    fixing, rivets = mesh['mounting_holes_xz'], frame['rivet_holes_xz']
    b = [v + (shift if k in (1, 4) else 0) for k, v in enumerate(bounds(frame['shape']))]
    shape = cut_all(frame['shape'].translate((0, shift, 0)), [hx(x, 0, z, 5.5, 'y') for x, z in fixing])
    notes = ('SCS .059 in CRS cover frame, flat. Twelve large-flange blind rivets hold the stock mesh. Five diameter 5.5 holes seat '
             'on the M4 standoffs in the front plate; five M4 x 6 screws remove the finished cover.')
    m.sheet(frame['name'], shape, frame['group'], 1.5, notes, old=frame['name'], rivet_holes_xz=rivets)
    mesh['shape'] = cut_all(mesh['shape'].translate((0, shift, 0)), [hx(x, 0, z, 9., 'y') for x, z in fixing])
    mesh['mounting_hole_diameter_mm'] = 9.
    back = bounds(mesh['shape'])[4]; grip = back - b[1]
    m.drop(lambda q: q['name'].startswith(('Front_cover_metric_', 'Front_cover_M3_large_washer_', 'Front_cover_rivet_', 'Front_frame_M3x12_')))
    for i, (x, z) in enumerate(rivets, 1):
        q = m.rivet(f'Front_cover_rivet_{i}', (x, back, z), (0, -1, 0), grip, LARGE_FLANGE_RIVET, 'intake_grilles')
        q['notes'] = 'Set from the mesh side with the cover off the chassis. The formed tail faces outside.'
    for x, z in fixing:
        name = f'Front_cover_SCS_standoff_M4_{x:g}_{z:g}'
        m.hardware(name, standoff_shape((x, T074, z), (0, -1, 0)), 'intake_fasteners', False, '#b39451', catalog=s['catalog'],
                   specification=s['description'], thread_host=plate, scs_installed=True)
        m.screw(f'Front_frame_M4x6_{x:g}_{z:g}', (x, b[1], z), (0, 1, 0), 'M4', 6, name, 'intake_fasteners')
    m.report['front'].update(mesh_gap_mm=round(-back, 4), spacer_length_mm=None, spacer_catalog=None, carrier_thickness_mm=T074, cover_nuts='SCS M4 x 6 standoffs in the front plate')
    m.report['riveted_front_cover'].update(rivet=LARGE_FLANGE_TEXT, washer=None, grip_stack_mm=round(grip, 4), allowed_grip_mm=[1.6, 3.2],
        inward_projection_from_mesh_mm=1.1, rivet_head_to_carrier_mm=round(-back - 1.1, 4),
        installation='Set each rivet from the mesh side through mesh and frame, with the cover off the chassis. The formed tail faces outside.',
        qualification='Check the grip and the formed tail on a coupon before riveting the cover.')


def rear_sill(m):
    """.048 in angle riveted to the floor; the lapped rear panel screws to its nuts from the rear."""
    t, r = T048, R048
    face = 469 - .03; top = 241.25; z0 = BOTTOM + T059; name = 'Upper_module_rear_sill_angle'
    web = bx(4., face - t, z0, W - 4., face, top)
    foot = bx(4., face - 14., z0, W - 4., face, z0 + t)
    shape = form([web, foot], [('x', (face, z0), (-1, 1))], t, r)
    shape = cut_all(shape, [hx(x, SILL_RIVET_Y, BOTTOM, 3.3, 'z') for x in SILL_RIVET_X] + [hx(x, face, SILL_SCREW_Z, fab.SCS_NUTS['M4']['hole'], 'y') for x in SILL_SCREW_X])
    notes = ('SCS .048 in CRS angle, R1.14 bend. Five 97447A801 rivets join the foot to the floor, set from below: the 0.8 mm heads fit in the gasket gap above the RM53-502 lid; the 3 mm tails would not. Four SCS M4 nuts on the front face take '
             'the rear-panel screws. Fit this part before the side angles. Web top 1.0 below the tray.')
    m.sheet(name, shape, 'shell', 1.2, notes, old='Upper_module_rear_sill_with_side_returns')
    m.drop(lambda q: q['name'].startswith(('Rear_sill_', 'PEM_M3_Upper_module_rear_sill')))
    for i, x in enumerate(SILL_RIVET_X, 1):
        m.rivet(f'Rear_sill_rivet_{i}', (x, SILL_RIVET_Y, BOTTOM), (0, 0, 1), t + T059, ALUMINUM_RIVET, 'fasteners')
    for x in SILL_SCREW_X:
        nut = f'SCS_M4_nut_rear_sill_{x:g}'
        m.nut(nut, (x, face - t, SILL_SCREW_Z), (0, 1, 0), 'M4', name, 'fasteners')
        m.screw(f'Rear_panel_to_sill_M4x8_{x:g}', (x, 469 + T048, SILL_SCREW_Z), (0, -1, 0), 'M4', 8, nut, 'rear_release')


# ------------------------------------------------------------- fixed interior

def side_angles(m):
    """Two identical angles carry the cartridge. Each hangs on one wall, so the wall spacing does not matter."""
    t, r = T059, R059; y0, y1 = ANGLE_Y; zt = 242.25; mid = (y0 + y1) / 2
    shape = form([bx(t, y0, zt - t, 20, y1, zt), bx(t, y0, 225.75, 2 * t, y1, zt)], [('y', (t, zt), (1, -1))], t, r)
    holds = (HOLD_DOWN_Y, 2 * mid - HOLD_DOWN_Y)       # symmetric about mid length, so one part fits both walls
    shape = cut_all(shape, [hx(0, y, ANGLE_WALL_Z, fab.SCS_NUTS['M3']['hole'], 'x') for y in ANGLE_WALL_Y]
                    + [hx(HOLD_DOWN_X[0], y, zt, fab.SCS_NUTS['M4']['hole'], 'z') for y in holds])
    notes = ('SCS .059 in CRS angle, R1.6 bend; two identical parts, one turned end for end. Four SCS M3 nuts take the wall screws; two SCS M4 nuts '
             'take the tray hold-down at either end. Each angle screws to one wall. Fit after the rear sill.')
    m.drop(lambda q: q['name'].startswith(('Bolted_folded_side_bearing', 'Front_bearing_angle_spot_welded', 'Side_ledge_M3', 'PEM_M3_Bolted_folded_side_bearing', 'PEM_M4_Front_bearing_angle', 'Tray_M4x8_hold_down_')))
    centre = cq.Vector(W / 2, mid, 0)
    for side, xw, xn, ax in (('left', 0., 2 * t, (1, 0, 0)), ('right', W, W - 2 * t, (-1, 0, 0))):
        left = side == 'left'; name = 'Cartridge_side_angle_' + side
        m.sheet(name, shape if left else shape.rotate(centre, centre + cq.Vector(0, 0, 1), 180), 'guides', 1.5, notes, drawing_family='Cartridge_side_angle_left')
        for y in ANGLE_WALL_Y:
            nut = f'SCS_M3_nut_side_angle_{side}_{y:g}'
            m.nut(nut, (xn, y, ANGLE_WALL_Z), tuple(-a for a in ax), 'M3', name, 'fasteners')
            m.screw(f'Side_angle_M3x6_{side}_{y:g}', (xw, y, ANGLE_WALL_Z), ax, 'M3', 6, nut, 'fasteners')
        x = HOLD_DOWN_X[0 if left else 1]
        for y in holds:
            m.nut(f'SCS_M4_nut_side_angle_{side}_{y:g}', (x, y, zt - t), (0, 0, 1), 'M4', name, 'guides')
        m.screw(f'Tray_M4x8_hold_down_{x:g}', (x, HOLD_DOWN_Y, zt + T059), (0, 0, -1), 'M4', 8, f'SCS_M4_nut_side_angle_{side}_{HOLD_DOWN_Y:g}', 'hold_downs')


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
             'screws with +/-2.5 mm length adjustment. Sixteen SCS M3 nuts in eight pairs on the rear leg for custom supports.')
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

def slot_centres():
    return [x - 9.21 for x in _AXES]


def tray_screw_x():
    return [slot_centres()[i] + 10.16 for i in TRAY_SCREW_TEETH]


def tray(m, handhold_x):
    """One formed sheet: side flanges, a front stiffening lip and a rear flange with the bracket-toe notches."""
    from manufacturing_revision import ADAPTER_FIXING_Y
    t, r = T059, R059
    y0, y1, z = ANGLE_Y[0], 469., 242.25
    plate = bx(4.5, y0, z, 435.5, y1, z + t)
    flanges = [bx(4.5, 198.2, z + t, 4.5 + t, 458.2, 254.25), bx(435.5 - t, 198.2, z + t, 435.5, 458.2, 254.25)]
    rear = bx(4.5, y1 - t, z + t, 435.5, y1, 257.8)
    lip = bx(22, y0, 228.25, 418, y0 + t, z)
    shape = form([plate, rear, lip] + flanges, [('x', (y1, z), (-1, 1), dict(span=(4.5, 435.5))), ('x', (y0, z + t), (1, -1), dict(span=(22, 418), relief=True)),
                                                ('y', (4.5, z), (1, 1), dict(span=(198.2, 458.2), relief=True)),
                                                ('y', (435.5, z), (-1, 1), dict(span=(198.2, 458.2), relief=True))], t, r)
    fixing = [(x, y) for x in (25., 209.5, 230.5, 415.) for y in ADAPTER_FIXING_Y]
    tools = [hx(x, y, z, fab.SCS_NUTS['M3']['hole'], 'z') for x, y in fixing]
    tools += [hx(x, HANDHOLD_SCREW_Y, z, fab.SCS_NUTS['M3']['hole'], 'z') for x in handhold_x]
    # Hold-down slots, 6 in X by 8 in Y: the panel screws set the fore-aft position, not these.
    tools += [obround('z', (x, HOLD_DOWN_Y, z), 8., 6., 'y') for x in HOLD_DOWN_X]
    # Bracket toes drop into 13.2 mm notches: the 10.19 toe plus the worst-case position error on each side (scs-stackups.json).
    # The socket and shelf screw locate each card; the notch only guides the toe.
    centres = slot_centres()
    tools += [bx(c - TOE_NOTCH / 2, 460, 252., c + TOE_NOTCH / 2, 470, 260) for c in centres] + [bx(0, 460, 252., centres[0], 470, 260)]
    tools += [hx(x, 460, TRAY_SCREW_Z, fab.SCS_TAP['hole'], 'y') for x in tray_screw_x()]
    shape = cut_all(shape, tools)
    notes = ('SCS .059 in CRS tray, R1.6 bends. The rear flange has 21 toe notches 13.2 wide and five SCS-tapped M3 holes for the rear panel; the front '
             'lip stiffens the tray. Twelve SCS M3 nuts: eight adapter and four handhold. Two 6 x 8 hold-down slots.')
    p = m.sheet('GPU_tray_two_side_bends', shape, 'cassette', 1.5, notes, old='GPU_tray_two_side_bends', moving=True)
    p['scs_taps'] = [[x, y1, TRAY_SCREW_Z] for x in tray_screw_x()]
    m.drop(lambda q: q['name'].startswith(('Adapter_tray_PEM_M3_', 'GPU_tray_spot_welded_channel_', 'Upper_bank_toe_receiver')))
    for i, (x, y) in enumerate(fixing, 1):
        nut = f'Adapter_tray_SCS_nut_M3_{i}'
        m.nut(nut, (x, y, z), (0, 0, 1), 'M3', p['name'], moving=True)
        m.get(f'Adapter_M3x12_screw_{i}')['thread_host'] = nut
    for x in tray_screw_x():
        m.screw(f'Rear_panel_to_tray_M3x6_{x:g}', (x, 469 + T048, TRAY_SCREW_Z), (0, -1, 0), 'M3', 6, p['name'], moving=True)
    return p


def bracket_screws(parts):
    return sorted((p for p in parts if p['name'].startswith(('GPU_', 'Auxiliary_')) and p['name'].endswith('_M3x5_screw')),
                  key=lambda p: bounds(p['shape'])[0])


def screw_axes_x(parts):
    return [round((bounds(p['shape'])[0] + bounds(p['shape'])[3]) / 2, 4) for p in bracket_screws(parts)]


_AXES = []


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


def rear_panel(m):
    """Twenty-one-slot panel lapped over the tray flange and the sill, and the tapped shelf it carries.

    Panel and shelf move together on vertical slots, +/-2 mm, so the bracket shelf is set to the seated cards
    before the screws are tightened.
    """
    t, r = T048, R048
    centres = slot_centres()
    xl, xr = 4.9, 436.6; zb, zs = 226., 262.
    web_top = SHELF_TOP - T074
    web = [bx(3.4, 469, zs, xr, 469 + t, web_top), bx(xl, 469, zb, xr, 469 + t, zs)]
    # The first aperture sits too close to a full-height left bend: the ear bends only below it.
    ear = [bx(xl, 469, zb, xl + t, 485, zs), bx(xl, 474, zs, xl + t, 485, 372)]
    ret = [bx(xr - t, 469, zb, xr, 485, web_top), bx(xr - t, 474, web_top, xr, 485, 380)]
    shelf_tab_x = [centres[i] + 9.21 + 10.16 for i in (0, 6, 13, 19)]
    tabs = [bx(x - 3, 469, web_top - .01, x + 3, 469 + t, SHELF_TOP - .2) for x in shelf_tab_x]
    shape = cut_all(union(web + ear + ret + tabs), [bx(3, 468, zs, xl + r + t + .5, 469 + t + .01, zs + 1.5), bx(xl - .01, 469 + t, zs, xl + t + .01, 474, zs + 1.5)])
    shape = fold(shape, [], 'z', (xl, 469), (1, 1), t, r, span=(zb, zs))
    shape = fold(shape, [], 'z', (xr, 469), (-1, 1), t, r, span=(zb, web_top))
    gw = 197.35 + 72.25; y, z = SHELF_SCREW; near = bx(-9, 400, 300, 20, 500, 400)
    tools = [bx(c - 7.5, 468, gw - .67, c + 7.5, 471, gw - .67 + 100.5) for c in centres]
    tools += [obround('y', (x, 470, TRAY_SCREW_Z), 7, 4., 'z') for x in tray_screw_x()]
    tools += [obround('y', (x, 470, SILL_SCREW_Z), 8, 5.5, 'z') for x in SILL_SCREW_X]
    tools += [hx(0, y, z, 3.4, 'x').intersect(near), bx(430, 476.6, web_top - .6, 440, 482.6, SHELF_TOP + .6)]
    notes = ('SCS .048 in CRS panel, R1.14 side bends; 21 apertures 15 x 100.5 on 20.32 pitch. Five 4 x 7 slots join it to the tray flange and four '
             '5.5 x 8 slots to the rear sill, all from the rear. The slots give +/-2 mm of height adjustment for the bracket shelf.')
    p = m.sheet(PANEL, cut_all(shape, tools), 'cassette', 1.2, notes, old=PANEL, moving=True)
    p.pop('tapped', None)
    # Shelf: the left flange screws to the panel ear and a right tab sits in the panel return.
    s, sr = T074, R074
    a, xe, zone = 6.2, 433.88, sr + s
    plate = union([bx(a, 469, web_top, xe, SHELF_REAR, SHELF_TOP), bx(xe - .01, 477.1, web_top, 436.9, 482.1, SHELF_TOP)])
    leg_x = (a + zone + 6.75, xe - 3)
    leg = bx(leg_x[0], SHELF_REAR - s, 356., leg_x[1], SHELF_REAR, web_top)
    end = bx(a, 470.52, 354., a + s, SHELF_REAR, web_top)
    shelf = form([plate, leg, end], [('x', (SHELF_REAR, SHELF_TOP), (-1, -1), dict(span=leg_x, relief=True)),
                                     ('y', (a, SHELF_TOP), (1, -1), dict(span=(470.52, SHELF_REAR), relief=True))], s, sr)
    coat = 2 * COAT.get('GPU_bracket_tapped_shelf', 0.)
    stools = [hx(x, SHELF_SCREW_Y, SHELF_TOP, fab.SCS_TAP['hole'], 'z') for x in _AXES]
    stools += [bx(x - 4.1, 468, web_top - 1, x + 4.1, 469 + t + .1 + coat, SHELF_TOP + 1) for x in shelf_tab_x]
    stools += [hx(0, y, z, fab.SCS_NUTS['M3']['hole'], 'x').intersect(near)]
    notes = ('SCS .074 in CRS GPU bracket shelf, R1.6 bends: rear leg and left end flange. Twenty-one SCS-tapped M3 holes (draw 2.6) on 20.32 pitch, '
             '5.08 behind the panel face, take the M3 x 5 bracket screws. One M3 screw joins its left flange to the panel ear; its right tab sits in the panel return.')
    name = 'GPU_bracket_tapped_shelf'
    m.sheet(name, cut_all(shelf, stools), 'cassette', 2.0, notes, moving=True, scs_taps=[[x, SHELF_SCREW_Y, SHELF_TOP] for x in _AXES])
    for q in bracket_screws(m.parts):
        q['thread_host'] = name
    m.drop(lambda q: q['name'].startswith(('PEM_M3_Full_width_twenty_one_slot', 'left_cassette_rear_', 'right_cassette_rear_')))
    m.nut('SCS_M3_nut_bracket_shelf', (a + s, y, z), (-1, 0, 0), 'M3', name, moving=True)
    m.screw('Bracket_shelf_M3x6', (xl, y, z), (1, 0, 0), 'M3', 6, 'SCS_M3_nut_bracket_shelf', moving=True)


# ------------------------------------------------------------------ rear closure

def rear_closure(m):
    """.074 in frame level with the wall ends, its two mesh blanks, and the cable-entry base and cap."""
    s = T074
    shift = FRAME_REAR - 493.5  # the baseline mesh sits on a face at Y493.5
    old = m.get('Fixed_rear_mesh_frame')
    xl, xr = 1.8, W - 1.8
    face = bx(xl, FRAME_FRONT, FRAME_BOTTOM, xr, FRAME_REAR, FRAME_TOP)
    flanges = [bx(x, FRAME_TIP, FRAME_BOTTOM, x + s, FRAME_REAR, FRAME_TOP) for x in (xl, xr - s)]
    lip = bx(FRAME_LIP_X[0], FRAME_TIP, FRAME_BOTTOM, FRAME_LIP_X[1], FRAME_REAR, FRAME_BOTTOM + s)
    frame = form([face, lip] + flanges, [('z', (xl, FRAME_REAR), (1, -1)), ('z', (xr, FRAME_REAR), (-1, -1)),
                                         ('x', (FRAME_REAR, FRAME_BOTTOM), (-1, 1), dict(span=FRAME_LIP_X, relief=True))], s, R074)
    for xa, xb in ((22, 120), (320, 418)):
        frame = frame.cut(cq.Workplane(obj=bx(xa, FRAME_FRONT - 1, FRAME_BOTTOM + 12, xb, FRAME_REAR + 1, FRAME_TOP - 13)).edges('|Y').fillet(3).val())
    for a, b in ((12, 37), (403, 428)):
        frame = frame.fuse(bx(a, FRAME_FRONT, FRAME_TOP - 19, b, FRAME_REAR, FRAME_TOP)).clean()
    frame = frame.cut(bx(ENTRY_X[0], FRAME_FRONT - 1, MCIO_NOTCH, ENTRY_X[1], FRAME_REAR + 1, FRAME_TOP + 5))
    stock_fix = {i: m.get(f'Stock_hex_rear_mesh_{i}')['mounting_holes_xz'] for i in (1, 2)}
    mesh_fix = {i: [(x, z if z > MCIO_NOTCH else MESH_RIVET_LOW) for x, z in v] for i, v in stock_fix.items()}
    taps = [(x, MCIO_NOTCH - 6) for x in (143, 297)]
    nuts = [(25, LID_RETENTION_Z), (W - 25, LID_RETENTION_Z)] + [(x, MCIO_CAP_SCREW_Z) for x in (143, 297)]
    tools = [hx(x, FRAME_FRONT, z, fab.SCS_TAP['hole'], 'y') for x, z in taps]
    tools += [hx(x, FRAME_FRONT, z, fab.SCS_NUTS['M3']['hole'], 'y') for x, z in nuts]
    tools += [hx(x, FRAME_FRONT, z, 3.3, 'y') for v in mesh_fix.values() for x, z in v]
    tools += [through_x(FRAME_TAP_Y, z, fab.SCS_TAP['hole']) for z in REAR_JOINT_Z]
    frame = cut_all(frame, tools)
    notes = ('SCS .074 in CRS frame, level with the wall ends. Three R1.6 bends: 14 mm forward flanges at the sides and a 14 mm lip along the bottom. '
             'SCS-tapped M3 holes take the wall screws and the cable-entry base; four SCS M3 nuts on the inner face take the lid and cap screws.')
    m.sheet('Fixed_rear_mesh_frame', frame, 'rear_vent', 2.0, notes, old='Fixed_rear_mesh_frame', fixed_mesh_frame=old.get('fixed_mesh_frame'),
            scs_taps=[[x, FRAME_FRONT, z] for x, z in taps] + [[x, FRAME_TAP_Y, z] for x in (xl, xr) for z in REAR_JOINT_Z])
    m.drop(lambda q: q['name'].startswith('Rear_frame_rivet_'))
    for side, x, ax in (('left', 0., (1, 0, 0)), ('right', W, (-1, 0, 0))):
        for z in REAR_JOINT_Z:
            m.screw(f'Rear_frame_M3x6_{side}_{z:g}', (x, FRAME_TAP_Y, z), ax, 'M3', 6, 'Fixed_rear_mesh_frame', 'rear_frame_mounts')
    # Large-flange rivets hold each mesh blank; set them on the bench before the frame goes on.
    m.drop(lambda q: q['name'].startswith(('Rear_mesh_M3x3_', 'Rear_mesh_M3_large_washer_')))
    for i, fixes in mesh_fix.items():
        mesh = m.get(f'Stock_hex_rear_mesh_{i}')
        # The upper outer notches deepen 2 mm to clear the longer lid tabs.
        blank = mesh['shape'].translate((0, shift, 0)).fuse(union([cyl(x, FRAME_REAR, z, 1.7, .9144, (0, 1, 0)) for x, z in stock_fix[i]]))
        blank = blank.cut(union([bx(a, FRAME_REAR - 1, FRAME_TOP - 19, b, FRAME_REAR + 2, FRAME_TOP + 2) for a, b in ((12, 37), (403, 428))]))
        mesh['shape'] = cut_all(blank, [hx(x, FRAME_REAR, z, 3.3, 'y') for x, z in fixes])
        mesh['blank_notches_xz'] = [[12. if n[0] < 220 else 403., FRAME_TOP - 19, 25., 24] for n in mesh['blank_notches_xz']]
        mesh['rivet_holes_xz'], mesh['mounting_holes_xz'] = fixes, []
        mesh['notes'] = 'Cut stock 92725T3 with R3 corners; deburr. Perforation phase is illustrative. Four large-flange rivets hold it to the frame.'
        for x, z in fixes:
            m.rivet(f'Rear_mesh_rivet_{x:g}_{z:g}', (x, FRAME_REAR + .9144, z), (0, -1, 0), .9144 + s, LARGE_FLANGE_RIVET, 'rear_frame_mounts')
    # Cable entry: base on the frame, cap web on the base. The cap's stiffening flange passes forward through the notch.
    base_y = FRAME_REAR
    top = ENTRY_TOP
    base = bx(138, base_y, FRAME_BOTTOM, 302, base_y + T059, top).cut(bx(ENTRY_X[0], base_y - 1, MCIO_NOTCH, ENTRY_X[1], base_y + 3, top + 1))
    base = cut_all(base, [hx(x, base_y, z, 3.4, 'y') for x in (143, 297) for z in (MCIO_NOTCH - 6, MCIO_CAP_SCREW_Z)])
    m.sheet('Rear_MCIO_lower_U_frame_140x35_entry', base, 'external_entry', 1.5,
            f'SCS .059 in CRS flat frame. Opening 140 wide, {top - CAP_WEB - MCIO_NOTCH:g} high with the cap fitted and {LID_UNDERSIDE - MCIO_NOTCH:g} high with it removed. '
            'Two M3 x 5 base screws into SCS taps; two cap screw clearance holes.',
            old='Rear_MCIO_lower_U_frame_140x35_entry', color='#304553')
    t, r = T059, R059
    cy = base_y + T059
    outer = cy + t; tongue = (ENTRY_X[0] + 2, ENTRY_X[1] - 2)
    strip = bx(138, cy, top - CAP_WEB, 302, outer, top)
    legs = [bx(a, cy, top - 22, a + 10, cy + t, top) for a in (138, 292)]
    flange = bx(tongue[0], outer - 8.5, top - t, tongue[1], outer, top)
    cap = form([strip, flange] + legs, [('x', (outer, top), (-1, -1), dict(span=tongue, relief=True))], t, r)
    cap = cut_all(cap, [hx(x, cy, MCIO_CAP_SCREW_Z, 3.4, 'y') for x in (143, 297)])
    m.sheet('Rear_MCIO_removable_folded_brush_cap', cap, 'external_entry', 1.5,
            'SCS .059 in CRS cap, R1.6 bend. The 8.5 mm flange points forward through the notch and stiffens the 8.5 mm web. Remove two M3 x 8 screws for connector passage.',
            old='Rear_MCIO_removable_folded_brush_cap', color='#304553')
    m.drop(lambda q: q['name'].startswith(('Rear_MCIO_cap_M3x', 'Rear_MCIO_base_M3x', 'Rear_MCIO_lower_brush', 'Rear_MCIO_upper_brush')))
    for x in (143, 297):
        nut = f'SCS_M3_nut_rear_frame_cap_{x}'
        m.nut(nut, (x, FRAME_FRONT, MCIO_CAP_SCREW_Z), (0, 1, 0), 'M3', 'Fixed_rear_mesh_frame', 'entry_fasteners')
        m.screw(f'Rear_MCIO_cap_M3x8_{x}', (x, cy + t, MCIO_CAP_SCREW_Z), (0, -1, 0), 'M3', 8, nut, 'entry_fasteners')
        m.screw(f'Rear_MCIO_base_M3x5_{x}', (x, base_y + T059, MCIO_NOTCH - 6), (0, -1, 0), 'M3', 5, 'Fixed_rear_mesh_frame', 'entry_fasteners')
    brush = dict(role='reference', group='brush', color='#303a41', visible=True, moving=False)
    m.parts.append(dict(name='Rear_MCIO_lower_brush_strip', shape=bx(150, base_y + .2, MCIO_NOTCH, 290, base_y + 1.2, 425), **brush))
    m.parts.append(dict(name='Rear_MCIO_upper_brush_strip', shape=bx(150, base_y + .2, 425, 290, base_y + 1.2, top - CAP_WEB - .5), **brush))
    # Reference route for one external cable: through the middle of the opening, over the cards, then down between two GPU power plugs.
    from build_chassis import tube
    zc = (MCIO_NOTCH + top - CAP_WEB) / 2
    m.get('External_MCIO_rear_entry_optional_route')['shape'] = tube([(220, 540, zc), (220, 180, zc), (333, 180, zc), (333, 180, 273.2), (333, 193.7, 273.2)], 3)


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


def apply(parts, report, finish='recommended'):
    """Rebuild the module for SendCutSend; returns the report section."""
    m = Module(parts, report)
    COAT.clear()
    for name in ('GPU_bracket_tapped_shelf',):
        COAT[name] = fab.DESIGN_COATING_PER_FACE_MM if finish_for(name, finish) == 'powder_coat' else 0.
    _AXES[:] = screw_axes_x(parts)
    assert len(_AXES) == 21
    handhold_x = handholds(m)
    u_body(m)
    lid(m)
    intake = next(p['name'] for p in parts if p['name'].startswith('Upper_module_front_carrier_'))[len('Upper_module_front_carrier_'):]
    plate, rows = front_plate(m, intake)
    corner_angles(m, plate)
    front_cover(m, plate)
    rear_sill(m)
    side_angles(m)
    restraint_angles(m)
    crossbar(m)
    tray(m, handhold_x)
    handhold_hardware(m, handhold_x)
    rear_panel(m)
    rear_closure(m)
    for p in parts:
        assert p.get('catalog') not in ('95185A530', '95185A590'), ('Unconverted catalog press nut', p['name'])
    threads = []
    for p in parts:
        if p.get('scs_installed'):
            b = bounds(p['shape'])
            threads.append(dict(host=p['thread_host'], centre=[round((b[k] + b[k + 3]) / 2, 3) for k in range(3)], thread=p['specification'][:2],
                                status='SCS-installed self-clinching hardware', catalog=p['catalog']))
        for c in p.get('scs_taps', []):
            threads.append(dict(host=p['name'], centre=c, thread='M3', status='SCS-tapped hole, drawn 2.6', catalog=''))
    report['panel_threads'] = threads
    report['fixed_rear_closure'].update(
        rear_frame_inner_y_mm=FRAME_FRONT, frame_thickness_mm=T074, rivet_holes_xz_mm=None, rivet_catalog=None, grip_stack_mm=None,
        attachment='Four M3 x 6 screws through the walls into SCS-tapped holes in the frame flanges', hole_diameter_mm=4.5,
        wall_screws_yz_mm=[[FRAME_TAP_Y, z] for z in REAR_JOINT_Z], frame_face_y_mm=FRAME_REAR, flange_tip_y_mm=FRAME_TIP, return_inside_radius_mm=R074, return_width_mm=FRAME_RETURN,
        rear_return_tangent_y_mm=None, rivet_tail_front_y_mm=FRAME_FRONT - 3., cartridge_rear_y_mm=dict(side_returns=CARTRIDGE_REAR, shelf=SHELF_REAR),
        lid_rear_y_mm=round(FRAME_REAR + T059, 3), lid_retention='Two M3 x 6 screws through 3.4 x 10.7 tab slots into SCS nuts on the inner face of the frame',
        installation='Rivet the mesh to the frame on a bench, then screw the frame between the walls before installing the cartridge, lid or cable entry.')
    report['front_carrier_side_joints'] = dict(attachment='Front corner angles', wall_screws_yz_mm=[[CORNER_WALL_Y, z] for z in CORNER_WALL_Z],
                                               plate_screws_xz_mm=[[x, z] for x in (CORNER_SCREW_X, W - CORNER_SCREW_X) for z in CORNER_SCREW_Z])
    report['fan_axes_xz_mm'] = [dict(size=row['size'], x=list(row['xs']), z=row['z']) for row in rows]
    report['service_crossbar']['removal'] = ('Remove lid, four crossbar top screws and crossbar; disconnect all cartridge harnesses; release two front M4 hold-downs '
                                             'and four rear M4 sill screws; lift 1 mm, shift rearward 0.8 mm and lift vertically. The rear closure stays installed.')
    finishes = {}
    for name in m.changed:
        q = next((q for q in parts if q['name'] == name), None)
        if q is not None and q['role'] == 'fabricated':
            q['scs_finish'] = finishes[name] = finish_for(name, finish)
    return dict(profile='sendcutsend', finish=finish, rebuilt_parts=sorted(set(m.changed)), part_finishes=finishes,
                design_coating_allowance_mm={k: v for k, v in COAT.items()},
                gauges={k: v['gauge'] for k, v in fab.SCS_GAUGES.items()}, design_coating_per_face_mm=fab.DESIGN_COATING_PER_FACE_MM,
                gaps_mm=dict(lid_return_to_wall=LID_GAP), lid_guide_y_mm=list(LID_PIN_Y), crossbar_y_mm=list(CROSSBAR_Y))

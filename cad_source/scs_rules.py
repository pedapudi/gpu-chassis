"""Check one custom sheet part against the SendCutSend (SCS) process rules.

The check reads only the part geometry, as SCS does. Bends are found as
coaxial pairs of cylindrical faces whose radii differ by the sheet thickness.
The part is then developed with `sheetmetal.unfold`, which fails unless the
part is one continuous sheet of uniform thickness whose panels are joined only
by those bends. Fused strips, extruded collars and embossed bosses therefore
fail the development. The flat pattern then gives flange lengths and the
distances from holes and cutouts to bends and edges.

Hole roles follow their diameters: 4.22 mm and 5.41 mm receive SCS-installed
M3 and M4 nuts, 2.6 mm is an SCS-tapped M3 hole and 2.5 mm is the former
formed-thread pilot, which SCS cannot make.
"""
import math


import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

import fabricator as fab
from sheetmetal import unfold, bounds

AXES = 'xyz'
HOLE_ROLES = ((4.22, 'nut M3'), (5.41, 'nut M4'), (7.14, 'standoff M4'), (2.6, 'tap M3'), (2.5, 'formed thread pilot'))


# Hardware SCS presses into the sheet, by hole role.
INSERTS = {'nut M3': fab.SCS_NUTS['M3'], 'nut M4': fab.SCS_NUTS['M4'], 'standoff M4': fab.SCS_STANDOFF}


def hole_role(diameter):
    return next((role for d, role in HOLE_ROLES if abs(diameter - d) < .015), 'none')


def _axis_index(direction):
    comps = [abs(direction.X()), abs(direction.Y()), abs(direction.Z())]
    i = max(range(3), key=lambda k: comps[k])
    return i if comps[i] > 1 - 1e-6 else None


def sheet_thickness(shape):
    """Distance from the largest planar face to the nearest parallel opposite face."""
    planes = []
    for f in shape.Faces():
        if f.geomType() != 'PLANE':
            continue
        n = f.normalAt()
        i = max(range(3), key=lambda k: abs(n.toTuple()[k]))
        if abs(abs(n.toTuple()[i]) - 1) > 1e-6:
            continue
        planes.append((f, i, 1 if n.toTuple()[i] > 0 else -1, f.Center().toTuple()[i], bounds(f)))
    face, i, s, c, b = max(planes, key=lambda q: q[0].Area())
    best = None
    for g, j, sj, cj, bj in planes:
        if j != i or sj != -s:
            continue
        d = (c - cj) * s
        overlap = all(min(b[k + 3], bj[k + 3]) - max(b[k], bj[k]) > -1e-6 for k in range(3) if k != i)
        if d > 1e-4 and overlap and (best is None or d < best):
            best = d
    return round(best, 4) if best else None


def find_bends(shape, t, tol=.012):
    """Bend zones (fold-style corner boxes) from inner/outer cylinder pairs."""
    cylinders = []
    for f in shape.Faces():
        if f.geomType() != 'CYLINDER':
            continue
        c = BRepAdaptor_Surface(f.wrapped).Cylinder()
        i = _axis_index(c.Axis().Direction())
        if i is None:
            continue
        loc = c.Location()
        p = [loc.X(), loc.Y(), loc.Z()]
        key = tuple(round(p[k], 3) for k in range(3) if k != i)
        cylinders.append(dict(face=f, axis=i, key=key, radius=c.Radius(), centre=p, bounds=bounds(f)))
    bends = []
    for inner in cylinders:
        partners = [o for o in cylinders if o['axis'] == inner['axis'] and o['key'] == inner['key']
                    and abs(o['radius'] - inner['radius'] - t) < tol
                    and min(o['bounds'][inner['axis'] + 3], inner['bounds'][inner['axis'] + 3])
                    - max(o['bounds'][inner['axis']], inner['bounds'][inner['axis']]) > 1e-3]
        if not partners:
            continue
        i = inner['axis']; other = [k for k in range(3) if k != i]
        fc = inner['face'].Center().toTuple()
        q = {k: (1 if fc[k] > inner['centre'][k] else -1) for k in other}
        size = inner['radius'] + t
        lo = [0., 0., 0.]; ln = [0., 0., 0.]
        for k in other:
            a, b = inner['centre'][k], inner['centre'][k] + q[k] * size
            lo[k] = min(a, b); ln[k] = size
        lo[i] = inner['bounds'][i]; ln[i] = inner['bounds'][i + 3] - inner['bounds'][i]
        zone = cq.Solid.makeBox(ln[0], ln[1], ln[2], cq.Vector(*lo))
        bends.append(dict(zone=zone, axis=AXES[i], t=t, r=round(inner['radius'], 4)))
    return bends


def _segment(a, b):
    return cq.Edge.makeLine(cq.Vector(a[0], a[1], 0), cq.Vector(b[0], b[1], 0))


def _point(x, y):
    return cq.Vertex.makeVertex(x, y, 0)


def _ray_length(face, start, direction, limit=2000.):
    """Length of face material along a ray that starts on the face."""
    end = (start[0] + direction[0] * limit, start[1] + direction[1] * limit)
    common = face.intersect(_segment(start, end))
    p = _point(*start)
    return max((e.Length() for e in common.Edges() if e.distance(p) < 1e-3), default=0.)


def _crossing(a, b, c, d):
    """Parameter along segment a-b where it crosses segment c-d, or None."""
    r = (b[0] - a[0], b[1] - a[1]); s = (d[0] - c[0], d[1] - c[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12:
        return None
    q = (c[0] - a[0], c[1] - a[1])
    tt = (q[0] * s[1] - q[1] * s[0]) / den; uu = (q[0] * r[1] - q[1] * r[0]) / den
    return tt if 0 <= tt <= 1 and 0 <= uu <= 1 else None


def finishes(t, has_nuts, size, formed_size, hanging):
    """SCS finish feasibility for one part: powder coat on CRS, or G90 galvanized."""
    pc = fab.POWDER_COAT; g90 = fab.G90
    flat = sorted(size); formed = sorted(formed_size)[-2:]
    reasons = []
    if flat[0] < pc['min_part_mm'][0] - 1e-6 or flat[1] < pc['min_part_mm'][1] - 1e-6:
        reasons.append(f'flat {flat[0]:.1f} x {flat[1]:.1f} is under the 1 x 3 in powder-coat minimum')
    if formed[0] > pc['max_part_mm'][0] or formed[1] > pc['max_part_mm'][1]:
        reasons.append('larger than the 30 x 36 in powder-coat maximum')
    if not hanging:
        reasons.append('no opening of .063 in or more to hang the part')
    g_reasons = []
    if t > g90['max_thickness_mm'] + 1e-6:
        g_reasons.append('G90 is .074 in maximum')
    if has_nuts and (flat[0] < g90['hardware_min_part_mm'][0] - 1e-6 or flat[1] < g90['hardware_min_part_mm'][1] - 1e-6):
        g_reasons.append(f'hardware on G90 needs a 1 x 5 in part; flat is {flat[0]:.1f} x {flat[1]:.1f}')
    return dict(powder_coat=dict(feasible=not reasons, reasons=reasons), g90=dict(feasible=not g_reasons, reasons=g_reasons))


def analyze(part):
    """Return the SCS record for one sheet part. Every SCS warning or caution counts as a failure."""
    shape = part['shape']
    name = part['name']
    row = dict(part=name, violations=[], holes=[], bends=[])
    if len(shape.Solids()) != 1:
        row['violations'].append(dict(rule='single_solid', detail=f'{len(shape.Solids())} solids'))
        return row
    t = sheet_thickness(shape)
    row['thickness_mm'] = t
    g = fab.gauge_for_thickness(t) if t else None
    if g is None:
        row['violations'].append(dict(rule='gauge', detail=f'{t} mm is not an SCS mild-steel gauge'))
        # Develop with the nearest radius so the remaining checks still run.
        g = fab.gauge(t) if t else fab.gauge(1.5)
    row['gauge'] = g['gauge']; row['material'] = fab.SCS_MATERIAL + ' ' + g['gauge']
    bends = find_bends(shape, t)
    for b in bends:
        if g['radius'] is None or abs(b['r'] - g['radius']) > .01:
            row['violations'].append(dict(rule='bend_radius', detail=f"inside R{b['r']:g}; SCS R{g['radius']} for {g['gauge']}"))
    k = g['k'] if g['k'] else .40
    try:
        flat = unfold(shape, bends, t, k)
    except AssertionError as error:
        row['violations'].append(dict(rule='single_formed_sheet', detail='Not one continuous formed sheet of uniform thickness: ' + str(error.args[0] if error.args else error)))
        row['bend_count'] = len(bends)
        return row
    face = flat['face']
    row['bend_count'] = len(flat['bends'])
    row['flat_size_mm'] = flat['size_mm']
    row['k_factor'] = k
    outer = face.outerWire()
    centre_lines, tangents, lines = [], [], []
    for b in flat['bends']:
        a, e = b['start'], b['end']
        d = (e[0] - a[0], e[1] - a[1]); L = math.hypot(*d); u = (d[0] / L, d[1] / L); n = (-u[1], u[0]); h = b['bend_allowance_mm'] / 2
        centre_lines.append(_segment(a, e))
        tl = [((a[0] + s * n[0] * h, a[1] + s * n[1] * h), (e[0] + s * n[0] * h, e[1] + s * n[1] * h)) for s in (1, -1)]
        tangents += [_segment(*q) for q in tl]
        lines.append(dict(a=a, e=e, u=u, n=n, h=h, L=L, tangents=tl, direction=b['direction'], bend=b))
    # Flange contact: sample each bend; a flange runs to the part edge, a hole or the next bend.
    zone = (g['radius'] or t) + t
    for i, ln in enumerate(lines):
        b = ln['bend']; samples = 21; ok = [0, 0]; lengths = [[], []]
        for j in range(samples):
            f = (j + .5) / samples
            c = (ln['a'][0] + ln['u'][0] * ln['L'] * f, ln['a'][1] + ln['u'][1] * ln['L'] * f)
            for side, sgn in enumerate((1, -1)):
                start = (c[0] + sgn * ln['n'][0] * (ln['h'] + .02), c[1] + sgn * ln['n'][1] * (ln['h'] + .02))
                dvec = (sgn * ln['n'][0], sgn * ln['n'][1])
                length = _ray_length(face, start, dvec)
                far = (start[0] + dvec[0] * 2000, start[1] + dvec[1] * 2000)
                for k2, other in enumerate(lines):
                    if k2 != i:
                        for q in other['tangents']:
                            tt = _crossing(start, far, *q)
                            if tt is not None:
                                length = min(length, tt * 2000)
                out = length + zone if length > 0 else 0.
                lengths[side].append(out)
                if g['min_flange'] is None or out >= g['min_flange'] - 1e-6:
                    ok[side] += 1
        fractions = [v / samples for v in ok]
        b['median_outside_flange_mm'] = [sorted(v)[len(v) // 2] for v in lengths]
        row['bends'].append(dict(inside_radius_mm=b['inside_radius_mm'], length_mm=b['length_mm'], outside_flange_lengths_mm=b['outside_flange_lengths_mm'],
                                 flange_contact_fraction=[round(v, 3) for v in fractions], median_outside_flange_mm=[round(v, 3) for v in b['median_outside_flange_mm']]))
        flange = min(b['outside_flange_lengths_mm'])
        if g['min_flange'] and flange < g['min_flange'] - 1e-6:
            row['violations'].append(dict(rule='min_flange', detail=f"flange {flange:.2f} < {g['min_flange']} mm", measured_mm=flange, required_mm=g['min_flange']))
        if min(fractions) < fab.SCS_FLANGE_CONTACT_FRACTION - 1e-6:
            row['violations'].append(dict(rule='flange_contact', detail=f"only {min(fractions):.0%} of bend {i + 1} has the {g['min_flange']} mm minimum flange on both sides"))
    # Channel rule: facing bends of one direction need a base at least twice the flange.
    for i, p in enumerate(lines):
        for q in lines[i + 1:]:
            if abs(abs(p['u'][0] * q['u'][0] + p['u'][1] * q['u'][1]) - 1) > 1e-6 or p['direction'] != q['direction']:
                continue
            sep = (q['a'][0] - p['a'][0]) * p['n'][0] + (q['a'][1] - p['a'][1]) * p['n'][1]
            if abs(sep) < 1e-3:
                continue
            proj = sorted(((q['a'][0] - p['a'][0]) * p['u'][0] + (q['a'][1] - p['a'][1]) * p['u'][1],
                           (q['e'][0] - p['a'][0]) * p['u'][0] + (q['e'][1] - p['a'][1]) * p['u'][1]))
            if min(proj[1], p['L']) - max(proj[0], 0) <= 1e-3:
                continue
            # Each bend's flange lies on the side away from the other bend.
            pside = 1 if sep > 0 else 0; qside = 0 if sep > 0 else 1
            base = abs(sep) - 2 * p['h'] + 2 * zone
            flange = max(p['bend']['median_outside_flange_mm'][pside], q['bend']['median_outside_flange_mm'][qside])
            if base < fab.SCS_CHANNEL_BASE_RATIO * flange - 1e-6:
                row['violations'].append(dict(rule='channel_base', detail=f'channel base {base:.2f} < 2 x flange {flange:.2f}'))
    holes = []
    for w in face.innerWires():
        edges = w.Edges()
        circle = len(edges) == 1 and edges[0].geomType() == 'CIRCLE'
        wb = w.BoundingBox()
        if circle:
            r = edges[0].radius(); c = edges[0].Center()
            holes.append(dict(wire=w, circle=True, diameter=round(2 * r, 3), centre=(c.x, c.y), role=hole_role(2 * r)))
        else:
            holes.append(dict(wire=w, circle=False, diameter=None, centre=(wb.center.x, wb.center.y), role='cutout', size=min(wb.xlen, wb.ylen)))
    half_die = g['half_die']
    size = flat['size_mm']
    for h in holes:
        w = h['wire']
        to_centre = min((w.distance(cl) for cl in centre_lines), default=None)
        if to_centre is not None and to_centre < half_die - 1e-6:
            label = f"DIA {h['diameter']:g}" if h['circle'] else 'cutout'
            row['violations'].append(dict(rule='feature_to_bend', detail=f'{label} edge {to_centre:.2f} mm from a bend centerline; SCS needs {half_die}',
                                          diameter=h['diameter'], measured_mm=round(to_centre, 3), required_mm=half_die))
        if not h['circle']:
            continue
        p = _point(*h['centre'])
        record = dict(diameter_mm=h['diameter'], role=h['role'], centre_flat_mm=[round(v, 3) for v in h['centre']])
        record['centre_to_edge_mm'] = round(outer.distance(p), 3)
        record['centre_to_other_hole_mm'] = round(min((o['wire'].distance(p) for o in holes if o is not h), default=1e9), 3)
        record['centre_to_bend_tangent_mm'] = round(min((tl.distance(p) for tl in tangents), default=1e9), 3)
        record['edge_to_bend_centerline_mm'] = round(to_centre, 3) if to_centre is not None else None
        row['holes'].append(record)
        role = h['role']
        if role in INSERTS:
            spec = INSERTS[role]; need = spec['min_center_to_edge']
            for key, label in (('centre_to_edge_mm', 'edge'), ('centre_to_other_hole_mm', 'other hole'), ('centre_to_bend_tangent_mm', 'bend')):
                if record[key] < need - 1e-6:
                    row['violations'].append(dict(rule='hardware_' + label.replace(' ', '_'), detail=f'{role} center {record[key]:.2f} mm from {label}; SCS needs {need}',
                                                  diameter=h['diameter'], measured_mm=record[key], required_mm=need))
            for o in holes:
                if o is h or not o['circle'] or o['role'] not in INSERTS:
                    continue
                other = INSERTS[o['role']]
                need_c = spec['same_sku_spacing'] if o['role'] == role else max(need + other['hole'] / 2, other['min_center_to_edge'] + spec['hole'] / 2)
                dist = math.dist(h['centre'], o['centre'])
                if dist < need_c - 1e-6:
                    row['violations'].append(dict(rule='hardware_spacing', detail=f'{role} centers {dist:.2f} mm apart; SCS needs {need_c:.2f}', diameter=h['diameter']))
            if min(size) < fab.SCS_HARDWARE_MIN_PART_MM - 1e-6:
                row['violations'].append(dict(rule='hardware_part_size', detail=f'{role} in a part {min(size):.1f} mm wide; SCS needs 25.4', diameter=h['diameter']))
        elif role == 'tap M3':
            tap = fab.SCS_TAP
            if t < tap['min_thickness'] - 1e-6:
                row['violations'].append(dict(rule='tap_thickness', detail=f'M3 tap in {t} mm sheet', diameter=h['diameter']))
            if record['centre_to_edge_mm'] < tap['min_center_to_edge'] - 1e-6 or record['centre_to_other_hole_mm'] < tap['min_center_to_edge'] - 1e-6:
                row['violations'].append(dict(rule='tap_edge', detail=f"M3 tap {min(record['centre_to_edge_mm'], record['centre_to_other_hole_mm']):.2f} mm from an edge; SCS needs {tap['min_center_to_edge']}",
                                              diameter=h['diameter']))
            if sorted(size)[0] < tap['min_part_mm'][0] - 1e-6 or sorted(size)[1] < tap['min_part_mm'][1] - 1e-6:
                row['violations'].append(dict(rule='tap_part_size', detail=f'M3 tap in a {size[0]:.1f} x {size[1]:.1f} part; SCS needs 1 x 1.5 in', diameter=h['diameter']))
        elif role == 'formed thread pilot':
            row['violations'].append(dict(rule='formed_thread', detail='DIA 2.5 thread pilot; SCS taps M3 from a 2.6 hole and cannot form threads', diameter=h['diameter']))
    if row['bend_count'] and (sorted(size)[0] > fab.SCS_MAX_BENT_FLAT_MM[0] or sorted(size)[1] > fab.SCS_MAX_BENT_FLAT_MM[1]):
        row['violations'].append(dict(rule='bent_part_size', detail=f'flat {size[0]:.0f} x {size[1]:.0f} exceeds 30 x 44 in'))
    if 'weld' in name.lower():
        row['violations'].append(dict(rule='weld_named', detail='Part name describes a weld'))
    hardware = {}
    for h in row['holes']:
        if h['role'] != 'none':
            hardware[h['role']] = hardware.get(h['role'], 0) + 1
    row['hardware'] = hardware
    hanging = any((h['circle'] and h['diameter'] >= fab.POWDER_COAT['hanging_hole_mm']) or (not h['circle'] and h['size'] >= fab.POWDER_COAT['hanging_hole_mm'])
                  for h in holes)
    b3 = bounds(shape)
    row['finish'] = finishes(t, any(r in INSERTS for r in hardware), size, [b3[k + 3] - b3[k] for k in range(3)], hanging)
    if not row['finish']['powder_coat']['feasible'] and not row['finish']['g90']['feasible']:
        row['violations'].append(dict(rule='finish', detail='Neither SCS powder coat nor G90 can be ordered for this part'))
    return row

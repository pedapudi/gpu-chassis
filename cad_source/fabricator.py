"""Fabricator process profiles.

The `original` profile is the design as drawn: inside bend radius equal to
sheet thickness, K-factor 0.40 and McMaster-Carr self-clinching nuts. The
`sendcutsend` profile holds the published SendCutSend (SCS) process limits
and the values observed in a live SCS quote of the 5U module, 2026-10-14.
Lengths are millimeters. Check the SCS guidelines again before ordering;
these values describe one point in time.
"""

ORIGINAL = 'original'
SENDCUTSEND = 'sendcutsend'
PROFILES = (ORIGINAL, SENDCUTSEND)
INCH = 25.4

# SCS cold-rolled mild steel gauges: nominal design thickness -> ordered thickness.
SCS_GAUGES = {
    1.2: dict(gauge='.048 in', thickness=1.22, radius=1.14, k=.38, min_flange=7.57, half_die=6.0),
    1.5: dict(gauge='.059 in', thickness=1.50, radius=1.60, k=.40, min_flange=7.85, half_die=6.0),
    2.0: dict(gauge='.074 in', thickness=1.88, radius=1.60, k=.40, min_flange=8.13, half_die=6.0),
    2.6: dict(gauge='.104 in', thickness=2.64, radius=None, k=None, min_flange=None, half_die=8.0),
    3.0: dict(gauge='.119 in', thickness=3.02, radius=1.60, k=.38, min_flange=11.84, half_die=8.0),
}
SCS_MATERIAL = 'Mild steel, cold rolled'

# SCS-installed self-clinching nuts (PEM S-M3-0 / S-M4-0 class). SCS sizes the
# installation hole; the 4.22 / 5.41 holes drawn here were accepted in the quote.
# K/N: hole center to an edge or to the edge of the bend-allowance area; M: center spacing between nuts of one SKU.
SCS_NUTS = {
    'M3': dict(catalog='SCS S-M3-0', hole=4.22, od=6.35, height=1.5, shank=.76, diameter=3., min_center_to_edge=6.35, same_sku_spacing=8.53,
               description='M3 x 0.5 self-clinching nut, SendCutSend-installed (PEM S-M3-0 class)'),
    'M4': dict(catalog='SCS S-M4-0', hole=5.41, od=7.87, height=2., shank=.76, diameter=4., min_center_to_edge=6.91, same_sku_spacing=9.63,
               description='M4 x 0.7 self-clinching nut, SendCutSend-installed (PEM S-M4-0 class)'),
}
# SCS-installed through standoff for the front cover (PEM SO-M4-6 class): PEM sodata.pdf gives the hole, 1.27 mm minimum
# sheet and 8 mm to an edge. SCS lists SO-M4-6 in its hardware catalog.
SCS_STANDOFF = dict(catalog='SCS SO-M4-6', hole=7.14, od=7.12, length=6., flange_od=7.9, flange=.38, diameter=4., min_center_to_edge=8., min_thickness=1.27,
                    same_sku_spacing=11.58, description='M4 x 0.7 x 6 self-clinching standoff, SendCutSend-installed (PEM SO-M4-6 class)')
# SCS tapping: M3 only, in .059 in and thicker sheet; the drawn hole is 2.6 mm.
# Edge rule as published: hole center to any cut edge >= hole/2 + the material's minimum, .020 in for .059 in and .022 in for .074 in steel.
SCS_TAP = dict(thread='M3', hole=2.6, min_thickness=1.5, min_center_to_edge=1.86, min_part_mm=(INCH, 1.5 * INCH))
SCS_HARDWARE_MIN_PART_MM = INCH
# The largest flat SCS bends, 30 x 44 in.
SCS_MAX_BENT_FLAT_MM = (30 * INCH, 44 * INCH)
# Channels: the base must be at least twice the flange; about half of each bend needs the minimum flange on both sides.
SCS_CHANNEL_BASE_RATIO = 2.
SCS_FLANGE_CONTACT_FRACTION = .5

# Published SCS tolerances (sendcutsend.com/faq/what-is-your-cut-tolerance, /guidelines/bending, /guidelines/hardware).
TOLERANCES = dict(
    cut_small_mm=.005 * INCH,         # parts under 12 in
    cut_large_mm=.010 * INCH,         # parts over 12 in
    bend_angle_deg=1.,                # bends up to 24 in
    bend_to_edge_mm=.015 * INCH,      # first bend; each further bend in the chain adds at least the same
    hardware_hole_plus_mm=.003 * INCH,
    # Not published by SCS: ASTM A1008/A568 cold-rolled sheet thickness tolerance used as an assumption.
    thickness_mm=.13,
)

# Finishes. Powder coat: CRS only, .002-.005 in per side, 1 x 3 in to 30 x 36 in, needs a hanging hole of .063 in or more;
# SCS caps inserted hardware but does not plug tapped holes. G90: .048-.074 in only, hardware only on parts at least 1 x 5 in,
# no powder coat. Bare CRS is not an option for this build.
FINISHES = ('recommended', 'powder_coat', 'g90')
POWDER_COAT = dict(per_side_mm=(.002 * INCH, .005 * INCH), min_part_mm=(INCH, 3 * INCH), max_part_mm=(30 * INCH, 36 * INCH),
                   hanging_hole_mm=.063 * INCH, colors=('Gloss Black', 'Matte Black', 'Textured Black', 'Wrinkle Black', 'Gloss Gray',
                   'Metallic Gray', 'Textured Gray', 'Gloss White', 'Matte White', 'Gloss Blue', 'Bronze', 'Gloss Green', 'Safety Orange',
                   'Gloss Red', 'Gloss Yellow'))
G90 = dict(max_thickness_mm=1.88, hardware_min_part_mm=(INCH, 5 * INCH), k_059=.36)
DESIGN_COATING_PER_FACE_MM = POWDER_COAT['per_side_mm'][1]


def gauge(nominal):
    """SCS gauge record for a nominal design thickness."""
    key = min(SCS_GAUGES, key=lambda k: abs(k - nominal))
    assert abs(key - nominal) < .05 or abs(SCS_GAUGES[key]['thickness'] - nominal) < .005, ('No SCS gauge for', nominal)
    return SCS_GAUGES[key]


def gauge_for_thickness(t):
    """SCS gauge record whose ordered thickness is `t`, or None."""
    return next((g for g in SCS_GAUGES.values() if abs(g['thickness'] - t) < .005), None)


def is_scs_nut(catalog):
    return catalog in {v['catalog'] for v in SCS_NUTS.values()} | {SCS_STANDOFF['catalog']}


def is_mcmaster(sku):
    """True for McMaster-Carr item numbers such as 92005A118."""
    import re
    return bool(sku) and re.fullmatch(r'\d{4,5}[A-Z]\d{1,4}', sku) is not None


def from_report(report):
    """Profile recorded in a package's manufacturing-changes.json; absent means original."""
    return report.get('fabricator', {}).get('profile', ORIGINAL)


def of_package(folder):
    import json
    from pathlib import Path
    path = Path(folder) / 'manufacturing-changes.json'
    return from_report(json.loads(path.read_text())) if path.exists() else ORIGINAL

"""Shared card datums, GPU positions and neutral STEP export headers.

Heights come from the PCI Express Card Electromechanical (CEM) specification:
a card edge seats 3.40 mm above the PCB carrying the socket (CEM 4.0, Figs 33
and 35), and the bracket flange underside sits 104.86 mm above that edge
(Fig 63). The 4.40 mm dimension in the same figures is the height of the
contact point above the seated edge, not the seat height.
"""
CARD_SEAT_ABOVE_PCB = 3.40
BRACKET_SHELF_ABOVE_CARD_EDGE = 104.86
SOCKET_HEIGHT = 11.25
# The backplane has ten double-width positions. Miwin's photo labels the middle eight as GPU
# sockets #00-#07; the outer two sit beside connectors marked for network cards. Eight GPUs use the middle eight.
DOUBLE_WIDTH_POSITIONS = 10
GPU_POSITIONS = range(1, 9)
from pathlib import Path
import re
def neutral_headers(out):
 for p in Path(out).rglob('*.step'):
  s=p.read_text();m=re.search(r"FILE_NAME\('[^']*','([^']*)'",s);assert m
  start=s.index('FILE_DESCRIPTION(');end=s.index('FILE_SCHEMA(');assert start<end
  s=s[:start]+"FILE_DESCRIPTION(('Mechanical assembly'),'2;1');\n"+f"FILE_NAME('{p.name}','{m.group(1)}',(''),(''),'','','');\n"+s[end:]
  p.write_text(s)


def cable_route(part):
    """Routed cable occupancy tubes; assembly STEP files omit them, cable_routes.json keeps them."""
    return part['group'] in ('power','mcio','external_route') and ('_route' in part['name'] or '_stub' in part['name'])

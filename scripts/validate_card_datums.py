"""Check card seating and rack width against published values, not the builders' own formulas.

The other checks compare the model with itself, so an error in a shared constant passes them all.
The limits here are typed in from the standards and are not imported from cad_source.
"""
import json
import sys
from pathlib import Path

sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'cad_source'),str(Path(__file__).resolve().parent)]
from manufacturing_revision import load
from sheetmetal import bounds
from mounting_hardware import box

# PCI Express CEM 4.0: seated card edge 3.40 above the PCB (Figs 33, 35); bracket flange 104.86 above that edge (Fig 63).
SHELF_ABOVE_PCB = 3.40+104.86
SEAT_TOLERANCE = .05
RACK_OPENING = 450.0


def shelf_top(panel, x, y, z):
    """Top of the horizontal sheet found at (x, y) within 6 mm of the expected height."""
    probe = panel.intersect(box(x-.5,y-.5,z-6,1,1,12))
    assert probe.Volume()>1e-6, ('No bracket shelf at', x, y, z)
    return bounds(probe)[5]


def run(folder):
    parts = load(folder); by = {p['name']: p for p in parts}; rows = []
    def bank(label, pcb, panel, brackets):
        top = bounds(by[pcb]['shape'])[5]
        for p in brackets:
            b = bounds(p['shape']); x = (b[0]+b[3])/2
            # Sample beside the retention screw, just inside the panel.
            seat = shelf_top(by[panel]['shape'], x+7, b[4]-5, top+SHELF_ABOVE_PCB)
            rows.append(dict(bank=label,bracket=p['name'],shelf_above_PCB_mm=round(seat-top,4),
                             error_mm=round(seat-top-SHELF_ABOVE_PCB,4)))
    upper = [p for p in parts if p['group']=='brackets']
    # The SendCutSend build carries the shelf as a separate tapped part.
    shelf = next((n for n in ('GPU_bracket_tapped_shelf',) if n in by), 'Full_width_twenty_one_slot_rear_with_side_returns')
    bank('GPU', 'Miwin_MG_SW510B_429x225_PCB_photo_reference', shelf, upper)
    if folder.name.startswith('nine'):
        lower = [p for p in parts if p['group']=='lower_blank' or (p['group']=='retimers' and p['name'].endswith('_bracket'))]
        assert len(lower)==8, [p['name'] for p in lower]
        bank('motherboard', 'WRX90E_SAGE_SE_EEB_reference', 'Lower_bank_retention_flange', lower)
    # Everything more than 5 mm behind the front plane must pass between the rack posts.
    boxes = []
    for p in parts:
        b = bounds(p['shape'])
        if p['role']=='clearance' or p['group'] in ('oem_reference','oem_cage','board_alternatives') or b[4]<=5:continue
        if b[1]<5 and (b[0]<0 or b[3]>440):
            rest = p['shape'].intersect(box(-100,5,-100,700,900,900))
            if rest.Volume()<1e-6:continue
            b = bounds(rest)
        boxes.append(b)
    width = max(b[3] for b in boxes)-min(b[0] for b in boxes)
    gpus = [p for p in parts if p['name'].startswith('GPU_') and p['group']=='gpus']
    # The 9U body and its inserts each vary by about +/-0.76 in width. Low on the wall that needs 0.8 per side; the GPU panel's
    # end aperture limits one side to 0.5, high enough on the wall for the sheet to flex.
    gaps = []
    if folder.name.startswith('nine'):
        for name, need in (('Front_fan_carrier_with_side_returns',.8),('Lower_rear_1p2mm_IO_eight_slots_exhaust_side_returns',.8),
                           ('Full_width_twenty_one_slot_rear_with_side_returns',.5),('GPU_tray_two_side_bends',.8)):
            b = bounds(by[name]['shape'].intersect(box(-50,-50,1.6,600,600,395)))
            gaps.append(dict(part=name,left_mm=round(b[0]-1.5,3),right_mm=round(438.5-b[3],3),needed_mm=need))
    result = dict(wall_gaps=gaps,card_seats=rows,width_behind_rack_face_mm=round(width,3),rack_opening_mm=RACK_OPENING,GPU_envelopes=len(gpus),
                  passed=all(abs(r['error_mm'])<=SEAT_TOLERANCE for r in rows) and width<RACK_OPENING and len(gpus)==8 and all(min(g['left_mm'],g['right_mm'])>=g['needed_mm']-1e-3 for g in gaps))
    (folder/'card-datum-validation.json').write_text(json.dumps(result,indent=2))
    print(folder.name,'card datums',result['passed'],'worst seat error',max((abs(r['error_mm']) for r in rows)),'brackets',len(rows),'width',result['width_behind_rack_face_mm'],'GPUs',len(gpus),'wall gaps',[(g['left_mm'],g['right_mm']) for g in gaps],flush=True)
    return result


if __name__=='__main__':
    if not all(run(Path(v))['passed'] for v in sys.argv[1:]):raise SystemExit(1)

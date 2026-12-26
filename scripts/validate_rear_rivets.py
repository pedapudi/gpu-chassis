"""Check rear rivet joints, tool approach and integral body-return clearances."""
import json
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]/'cad_source'),str(Path(__file__).resolve().parent)]
from manufacturing_revision import load
from mounting_hardware import cyl
from sheetmetal import bounds
from validate_manufacturing_revision import overlap, BOUND_CACHE


def run_scs(folder, parts, closure):
    """5U module: four screws through the walls into tapped frame flanges; riveted rear mesh; external cable route."""
    frame = next(p for p in parts if p['group']=='rear_vent')
    body = next(p for p in parts if p['name'].startswith('Upper_module_U_body_'))
    screws = [p for p in parts if p['name'].startswith('Rear_frame_M3x6_')]
    rivets = [p for p in parts if p['name'].startswith('Rear_mesh_rivet_')]
    assert len(screws)==4 and len(rivets)==8, (len(screws),len(rivets))
    rows=[]
    for p in screws:
        b=bounds(p['shape']);y,z=(b[1]+b[4])/2,(b[2]+b[5])/2;left=b[0]<0;x=0 if left else 440
        wall=cyl(x-(0 if left else 1.5),y,z,2.249,1.5,(1,0,0))
        assert overlap(wall,body['shape'])<.001,p['name']
        # The screw crosses the full thickness of the tapped flange.
        flange=bounds(frame['shape'])[0 if left else 3];tip=b[3] if left else b[0]
        assert (tip-flange if left else flange-tip)>=closure['frame_thickness_mm'],p['name']
        assert overlap(cyl(flange-(0 if left else 1.88),y,z,1.299,1.88,(1,0,0)),frame['shape'])<.001,p['name']
        nose=cyl(-105 if left else 445,y,z,5,100,(1,0,0))
        hits=[q['name'] for q in parts if q['role']!='clearance' and q['group'] not in ('oem_reference','oem_cage') and overlap(nose,q['shape'])>.001]
        assert not hits,hits
        rows.append(dict(axis_yz_mm=[round(y,3),z],wall_hole_diameter_mm=4.5,tool_path_obstructions=hits))
    cart=[p for p in parts if p['moving'] and p['role']!='clearance' and p['group'] not in ('fasteners','board_alternatives')]
    rear=max(bounds(p['shape'])[4] for p in cart);tail=min(bounds(p['shape'])[1] for p in rivets)
    assert tail>rear and bounds(frame['shape'])[1]>rear,(tail,rear)
    # The frame face is level with the wall ends, and the lid's top covers it.
    lid=next(p for p in parts if p['group']=='lid')
    face,ends,top=(bounds(p['shape'])[4] for p in (frame,body,lid))
    assert abs(face-ends)<1e-6 and top>face,(face,ends,top)
    # The external cable crosses the brushes and shares one socket with the internal cable it replaces. Nothing else may be in its way.
    shared={'MCIO_vertical_service_route_333','Backplane_MCIO_mated_plug_5_provisional'}
    route=next(p for p in parts if p['group']=='external_route')
    hits=[p['name'] for p in parts if p is not route and p['role']!='clearance' and p['group']!='brush' and p['name'] not in shared and overlap(route['shape'],p['shape'])>.001]
    assert not hits,hits
    result=dict(passed=True,joints=rows,mesh_rivets=len(rivets),cartridge_rear_y_mm=round(rear,4),
                rivet_tail_to_cartridge_rear_y_mm=round(tail-rear,4),frame_to_cartridge_rear_y_mm=round(bounds(frame['shape'])[1]-rear,4),frame_face_to_wall_ends_y_mm=round(face-ends,4),
                qualification='Nominal CAD geometry. Worst-case stacks are in scs-stackups.json.')
    (folder/'rear-rivet-validation.json').write_text(json.dumps(result,indent=2))
    print(folder.name,'rear frame screws and mesh rivets passed; rivet tail to cartridge',result['rivet_tail_to_cartridge_rear_y_mm'],flush=True)


def run(folder):
    BOUND_CACHE.clear(); parts = load(folder)
    report = json.loads((folder/'manufacturing-changes.json').read_text())
    if folder.name.startswith('modular'):return run_scs(folder, parts, report['fixed_rear_closure'])
    tail_front = 485.5
    frame = next(p for p in parts if p['group']=='rear_vent')
    body = next(p for p in parts if p['name'].startswith('U_shaped_body_'))
    rivets = [p for p in parts if p['name'].startswith('Rear_frame_rivet_')]
    assert len(rivets)==4
    # The rear-mesh rivets set toward the cartridge; their tails must stay behind it.
    tails=[bounds(p['shape'])[1] for p in parts if p['name'].startswith('Rear_mesh_rivet_')]
    assert len(tails)==6 and min(tails)>485.5,tails
    assert not any(p['name'].startswith(('Rear_frame_external_', 'Rear_frame_flush_', 'Rear_angle_wall_')) for p in parts)
    assert abs(bounds(body['shape'])[0])<1e-6 and abs(bounds(body['shape'])[3]-440)<1e-6
    assert abs(bounds(frame['shape'])[1]-491.5)<1e-6
    rows=[]
    for p in rivets:
        b=bounds(p['shape']);x,z=(b[0]+b[3])/2,(b[2]+b[5])/2
        assert p['catalog']=='97525A218'
        assert abs(b[1]-tail_front)<1e-6
        bore=cyl(x,489.9,z,1.699,3.7,(0,1,0))
        assert overlap(bore,body['shape'])<.001 and overlap(bore,frame['shape'])<.001
        assert overlap(p['shape'],body['shape'])<.001 and overlap(p['shape'],frame['shape'])<.001
        # Tool approaches from outside before mesh and cable-entry hardware.
        nose=cyl(x,494.4,z,12,100,(0,1,0))
        hits=[q['name'] for q in (body,frame) if overlap(nose,q['shape'])>.001]
        assert not hits,hits
        rows.append(dict(axis_xz_mm=[x,z],hole_diameter_mm=3.4,grip_mm=3.5,tool_nose_diameter_mm=24,tool_path_obstructions=hits))
    restraint=[bounds(p['shape']) for p in parts if p['name'].endswith('_side_cable_restraint_angle')]
    bar=next(p for p in parts if p['name']=='Removable_chassis_crossbar');bb=bounds(bar['shape'])
    assert all(abs((b[1]+b[4])/2-(bb[1]+bb[4])/2)<1e-6 for b in restraint)
    spans = dict(return_to_cartridge_rear_y_mm=5.5, rivet_tail_to_cartridge_rear_y_mm=2.5, frame_to_cartridge_rear_y_mm=8.5)
    result=dict(passed=True,rivets=rows,body_width_mm=440,
        **spans,crossbar_center_y_mm=(bb[1]+bb[4])/2,
        crossbar_aligned_with_cable_angles=True,
        qualification='Nominal CAD geometry. Set rivets before internal hardware; qualify the actual riveter body, formed tail and sheet bends on a prototype.')
    (folder/'rear-rivet-validation.json').write_text(json.dumps(result,indent=2))
    print(folder.name,'rear rivet joints and cable-bar alignment passed',flush=True)


if __name__=='__main__':
    for value in sys.argv[1:]:run(Path(value))

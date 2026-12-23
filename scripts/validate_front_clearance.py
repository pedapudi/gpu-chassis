"""Check the cover stack, standoff engagement and crossbar mounting datums."""
import json
import sys
from pathlib import Path

sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'cad_source'),str(Path(__file__).resolve().parent)]
from manufacturing_revision import load,step_shape
from sheetmetal import bounds
from mounting_hardware import cyl
from audit_fastener_access import screw_geometry
from validate_manufacturing_revision import overlap,BOUND_CACHE


def run(folder):
    BOUND_CACHE.clear()
    parts=load(folder)
    mesh=next(p for p in parts if p['name']=='Stock_hex_perforated_mesh_cut_to_size')
    frame=next(p for p in parts if p['name']=='Front_full_face_mesh_clamping_frame')
    bar=next(p for p in parts if p['name']=='Removable_chassis_crossbar')
    wall=next(p for p in parts if p['name'].startswith(('U_shaped_body_','Upper_module_U_body_')))
    screws=[p for p in parts if p['name'].startswith('Front_frame_M4x6_')]
    report=json.loads((folder/'manufacturing-changes.json').read_text())
    nine=folder.name.startswith('nine')
    # M4 standoffs pressed into the fan plate carry the cover; there are no nuts, spacers or washers.
    nuts=[p for p in parts if p['name'].startswith('Front_cover_') and '_standoff_M4_' in p['name']]
    reach=[]
    for p in screws:
        g=screw_geometry(p);cx,_,cz=g['centre']
        matches=[q for q in nuts if abs((bounds(q['shape'])[0]+bounds(q['shape'])[3])/2-cx)<.001 and abs((bounds(q['shape'])[2]+bounds(q['shape'])[5])/2-cz)<.001]
        assert len(matches)==1,(p['name'],[q['name'] for q in matches])
        n=bounds(matches[0]['shape'])
        # At least one screw diameter engaged, and the tip stays inside the standoff, clear of the fan.
        assert g['shaft_max']-n[1]>=4 and g['shaft_max']<n[4],(p['name'],g,n)
        reach.append(dict(screw=p['name'],standoff=matches[0]['name'],engagement_mm=round(g['shaft_max']-n[1],4)))
    cover_parts=[mesh,frame]+[p for p in parts if p['name'].startswith(('Front_cover_','Front_frame_'))]
    cover_parts=[p for p in cover_parts if p not in nuts]
    cover_shapes=[(p,step_shape(p)) for p in cover_parts]
    internal=[]
    for i,(p,shape) in enumerate(cover_shapes):
        for q,other in cover_shapes[i+1:]:
            if overlap(shape,other)>.01:internal.append([p['name'],q['name']])
    assert not internal,internal
    screw_heads=[p for p in parts if 'self_tapping' in p['name'] and bounds(p['shape'])[1]<0]
    assert screw_heads,folder.name
    head_gap=min(bounds(p['shape'])[1] for p in screw_heads)-bounds(mesh['shape'])[4]
    assert head_gap>=.5,head_gap
    contacts=[]
    for p in cover_parts:
        shape=step_shape(p)
        for q in parts:
            if q in cover_parts or q['role']=='clearance' or q['group'] in ('board_alternatives','io_shield','oem_reference','oem_cage'):continue
            if q['name'] in {r['standoff'] for r in reach}:continue
            if overlap(shape,q['shape'])>.01:contacts.append([p['name'],q['name']])
    assert not contacts,contacts
    for p in parts:
        if not p['name'].startswith('Crossbar_wall_M4x8_'):continue
        b=bounds(p['shape']);y,z=(b[1]+b[4])/2,(b[2]+b[5])/2
        x=0 if b[0]<0 else 438.5
        assert abs(y-148.2)<1e-6
        assert overlap(cyl(x,y,z,2.24,1.5,(1,0,0)),wall['shape'])<.001
        assert abs(overlap(cyl(x,180,z,2.24,1.5,(1,0,0)),wall['shape'])-3.141592653589793*2.24**2*1.5)<.001
    gpu_front=min(bounds(p['shape'])[1] for p in parts if p['group']=='gpus')
    clearance=gpu_front-bounds(bar['shape'])[4]
    expected=report['service_crossbar']['crossbar_to_GPU_nose_y_clearance_mm']
    assert abs(clearance-expected)<1e-5
    mesh_gap=-bounds(mesh['shape'])[4];projection=-bounds(frame['shape'])[1]
    # The frame bears on the standoff ends.
    assert abs(bounds(frame['shape'])[4]-min(bounds(q['shape'])[1] for q in nuts))<1e-6
    assert len(screws)==(8 if nine else 5)
    rivets=[p for p in parts if p['name'].startswith('Front_cover_rivet_')]
    assert len(rivets)==12
    for x,z in mesh['rivet_holes_xz']:
        assert overlap(cyl(x,-7,z,1.64,4,(0,1,0)),frame['shape'])<.001
    for p in rivets:
        # The factory heads stay clear of the fan plate and its screw heads' neighborhood.
        assert bounds(p['shape'])[4]<=-1.9,p['name']
    rivet_report=report['riveted_front_cover'];low,high=rivet_report['allowed_grip_mm']
    assert low < rivet_report['grip_stack_mm'] < high
    removal=[]
    for travel in (5,20,60):
        hits=[]
        for p in cover_parts:
            if p['group']!='intake_grilles':continue
            shape=step_shape(p).translate((0,-travel,0))
            for q in parts:
                if q in cover_parts or q['role']=='clearance' or q['group'] in ('board_alternatives','io_shield','oem_reference','oem_cage'):continue
                if overlap(shape,q['shape'])>.01:hits.append([p['name'],q['name']])
        assert not hits,(travel,hits)
        removal.append(dict(forward_travel_mm=travel,intersections=hits))
    result=dict(passed=True,mesh_to_carrier_mm=round(mesh_gap,4),mesh_to_fan_screw_head_mm=round(head_gap,4),
        cover_projection_mm=round(projection,4),cover_screws=reach,crossbar_y_mm=[bounds(bar['shape'])[1],bounds(bar['shape'])[4]],
        crossbar_to_GPU_nose_y_mm=round(clearance,4),crossbar_wall_screw_y_mm=148.2,
        obsolete_wall_holes_filled=True,cover_interference=contacts,
        rivet_count=len(rivets),rivet_grip_stack_mm=rivet_report['grip_stack_mm'],rivet_head_to_carrier_mm=rivet_report['rivet_head_to_carrier_mm'],
        cover_internal_interference=internal,
        front_cover_removal_samples=removal,
        qualification='Nominal geometry; custom printed supports, filters and fabrication tolerances require separate checks.')
    (folder/'front-clearance-validation.json').write_text(json.dumps(result,indent=2))
    print(folder.name,'cover and crossbar clearance passed',flush=True)


if __name__=='__main__':
    for value in sys.argv[1:]:run(Path(value))

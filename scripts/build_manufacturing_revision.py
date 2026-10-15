"""Build compact manufacturing deliverables from the analytic baseline rebuild.

Usage: python scripts/build_manufacturing_revision.py BASELINE OUTPUT [VARIANT ...] [--fabricator NAME] [--finish NAME]

The default fabricator, `original`, is the design as drawn. `--fabricator
sendcutsend` rebuilds the 5U module variants for SendCutSend after the
original revision (cad_source/sendcutsend.py); the 9U variants are unchanged.
"""
import csv
import io
import json
import html
import pickle
import re
from collections import Counter
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'cad_source'))
from manufacturing_revision import load, save, revise, step_shape, VARIANTS
from validity_cache import is_valid
from sheetmetal import bounds, sheet_parts
from gpu_geometry import neutral_headers
from catalog_hardware import assign
from service_crossbar import round_rack_ears, bolt_on_handholds, shorten_lid_guide_screws, custom_support_interface
from rear_mesh_closure import apply as fixed_rear_closure
from inward_psu import apply as inward_psu
from front_carrier_fasteners import apply as front_carrier_fasteners
from complete_front_plate import apply as complete_front_plate
from front_clearance import apply as front_clearance
from riveted_front_cover import apply as riveted_front_cover
from riveted_rear_frame import apply as riveted_rear_frame


def export(parts, report, output, fabricator='original', finish='recommended'):
    front_clearance(parts,report)
    riveted_front_cover(parts,report)
    custom_support_interface(parts,report['service_crossbar'])
    joints=front_carrier_fasteners(parts)
    if joints:report['front_carrier_side_joints']=joints
    complete_front_plate(parts,report)
    bolt_on_handholds(parts)
    shorten_lid_guide_screws(parts)
    closure=fixed_rear_closure(parts)
    if closure:report['fixed_rear_closure']=closure
    riveted_rear_frame(parts,report)
    psu=inward_psu(parts)
    if psu:report['inward_psu']=psu
    report['service_crossbar']['removal']='Remove lid, four crossbar top screws and crossbar; disconnect all cartridge harnesses; release four front M4 and four rear-side M3 cartridge screws; lift vertically with the rear closure and its fasteners installed.'
    retained_names={p['name'] for p in parts}
    report['panel_threads']=[r for r in report['panel_threads'] if r['host'] in retained_names]
    assign(parts)
    round_rack_ears(parts)
    if fabricator == 'sendcutsend' and report['configuration'].startswith('modular'):
        import sendcutsend
        report['fabricator'] = sendcutsend.apply(parts, report, finish)
        assign(parts)
    output.mkdir(parents=True,exist_ok=True)
    save(parts,output)
    (output/'manufacturing-changes.json').write_text(json.dumps(report,indent=2))
    folder=output/'parts';folder.mkdir(exist_ok=True)
    rows=[]
    for p in sheet_parts(parts):
        target=folder/(p['name']+'.step')
        s=step_shape(p)
        cq.exporters.export(s,str(target))
        if p['group']=='printed_adapter':
            local=p['shape'].translate(tuple(-a for a in bounds(p['shape'])[:3]))
            cq.exporters.export(local,str(folder/(p['name']+'.stl')),tolerance=.05,angularTolerance=.1)
        rows.append(dict(part=p['name'],group=p['group'],file='parts/'+target.name,
                         bounds_mm=[round(v,4) for v in bounds(p['shape'])],
                         volume_mm3=round(s.Volume(),4),solid_count=len(s.Solids()),
                         notes=p.get('notes',''),catalog=p.get('catalog',''),optional=p.get('optional',False),drawing_family=p.get('drawing_family',p['name'])))
    assembly=cq.Assembly(name='chassis_assembly')
    included=[]
    for p in parts:
        if p['role'] not in ('fabricated','purchased'):continue
        c=p['color'];color=cq.Color(*[int(c[i:i+2],16)/255 for i in (1,3,5)])
        if not p.get('optional'):assembly.add(step_shape(p),name=p['name'],color=color);included.append(p['name'])
    assembly.export(str(output/'chassis_assembly.step'))
    cassette=cq.Assembly(name='gpu_cartridge')
    for p in parts:
        if p['moving'] and p['role'] in ('fabricated','purchased'):cassette.add(p['shape'],name=p['name'])
    cassette.export(str(output/'gpu_cartridge.step'))
    if report['configuration'] in ('nine-u','modular'):
        cover=cq.Assembly(name='front_cover')
        for p in parts:
            if p['group']=='intake_grilles':
                cover.add(step_shape(p),name=p['name'])
        cover.export(str(output/'front_cover.step'))
    (output/'parts-index.json').write_text(json.dumps(rows,indent=2))
    interface=report['service_crossbar']['custom_support_interface']
    (output/'crossbar-interface.json').write_text(json.dumps(interface,indent=2))
    with (output/'crossbar-interface.csv').open('w') as f:
        writer=csv.writer(f);writer.writerow(['pair','hole','local_x_mm','local_y_mm','local_z_mm','assembly_x_mm','assembly_y_mm','assembly_z_mm','thread'])
        for i,(local,assembly_point) in enumerate(zip(interface['hole_centres_local_mm'],interface['hole_centres_assembly_mm'])):
            writer.writerow([i//2+1,i%2+1,*local,*assembly_point,interface['thread']])
    links=[]
    for r in rows:
        name=html.escape(r['part']);file=html.escape(Path(r['file']).name)
        stl=' · <a href="'+file[:-5]+'.stl">STL for printing</a>' if r['group']=='printed_adapter' else ''
        links.append('<li><a href="'+file+'">'+name.replace('_',' ')+'</a>'+stl+'</li>')
    (folder/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Chassis part STEP files</title><style>body{font:16px system-ui;max-width:1000px;margin:40px auto;padding:20px}li{margin:12px 0}a{color:#176483}</style><a href="../interactive_model.html">3D viewer and drawings</a><h1>Chassis part STEP files</h1><p>Manufactured chassis parts. Component fit references are excluded.</p><ul>'+''.join(links)+'</ul>')
    hardware=Counter();optional_hardware=Counter()
    manufactured={p['name'] for p in sheet_parts(parts)}
    for p in parts:
        if p['role'] not in ('fabricated','purchased') or p['name'] in manufactured:continue
        n=p['name'];m=re.search(r'M([34])x(\d+)',n)
        spec=p.get('specification')
        if not spec:
            if p.get('catalog'):spec='McMaster-Carr '+p['catalog']
            elif '6_32' in n:spec='PSU factory screw, #6-32; supplier thread exception'
            elif 'self_tapping' in n:spec='Short case-fan thread-forming screw; match fan manufacturer'
            elif m:spec=f'M{m[1]} x {m[2]} mm machine screw'
            elif 'washer' in n:spec='M3 washer, 7 mm OD x 0.5 mm'
            elif 'ATX_male_female_standoff' in n:spec='M3 motherboard standoff, 6.5 mm body; verify purchased post and stud dimensions'
            else:spec=n
        (optional_hardware if p.get('optional') else hardware)[(spec,p.get('catalog',''))]+=1
    for filename,inventory in [('hardware.csv',hardware),('optional-hardware.csv',optional_hardware)]:
        with (output/filename).open('w') as f:
            w=csv.writer(f);w.writerow(['specification','McMaster_item','quantity'])
            for (spec,sku),qty in sorted(inventory.items()):w.writerow([spec,sku,qty])
    with (output/'parts-index.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=['part','group','file','solid_count','catalog','notes']);w.writeheader()
        for r in rows:w.writerow({k:r[k] for k in w.fieldnames})
    report['assembly_parts']=included
    report['part_STEP_count']=len(rows)
    report['valid_shapes']=all(is_valid(p['shape']) for p in parts)
    (output/'manufacturing-changes.json').write_text(json.dumps(report,indent=2))
    save(parts,output)
    neutral_headers(output)


def main():
    args=sys.argv[1:];options={}
    for key in ('--fabricator','--finish'):
        if key in args:
            i=args.index(key);options[key[2:]]=args[i+1];del args[i:i+2]
    fabricator=options.get('fabricator','original');finish=options.get('finish','recommended')
    from fabricator import PROFILES,FINISHES
    assert fabricator in PROFILES and finish in FINISHES,(fabricator,finish)
    baseline,out=map(Path,args[0:2]);variants=args[2:] or VARIANTS
    for variant in variants:
        print('Revising',variant,flush=True)
        parts=load(baseline/variant)
        report=revise(parts,variant.startswith('modular'))
        report['configuration']=variant
        export(parts,report,out/variant,fabricator,finish)
        print('Exported',variant,report['part_STEP_count'],'chassis parts',flush=True)


if __name__=='__main__':main()

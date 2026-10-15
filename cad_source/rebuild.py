"""Rebuild analytic STEP geometry with the installed CAD dependencies.

Each family builds its seed once per process: nine-u seeds nine-u-180 and
nine-u-120; the eight-unit chassis seeds the three modular variants. When a
process builds only some variants of a family, the seed is written to a
private directory that is removed afterward, so separate processes can build
variants of one family in parallel. `--legacy-exports` also writes the
assembly STEP, formed-part STEP, flat-pattern and model_meshes.json files
that only the legacy package scripts read. The OCCT STEP writer stores extra
p-curves on the shapes it exports, so those exports change the serialized
parts without changing their geometry.
"""
from pathlib import Path
import argparse,io,os,pickle,json,shutil
from build_nine_u import build as build_full
from build_chassis import build as build_seed
from build_modular import build_modular
from gpu_geometry import neutral_headers
from sheetmetal import formed_part_report
import cadquery as cq
NINE_U=('nine-u','nine-u-180','nine-u-120');MODULAR=('modular','modular-120-80','modular-180')
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--variant',nargs='+',choices=('both',)+NINE_U+MODULAR,default=['both'])
ap.add_argument('--legacy-exports',action='store_true',help='also write files read only by the legacy package scripts');a=ap.parse_args()
selected=set(NINE_U+MODULAR) if 'both' in a.variant else set(a.variant);exports=a.legacy_exports
def save_parts(parts,out):
 out=Path(out);serial=[]
 for p in parts:
  q=p.copy();q.pop('pieces',None);buf=io.BytesIO();q.pop('shape').exportBrep(buf);q['brep']=buf.getvalue();serial.append(q)
  if exports and p['role']=='fabricated' and '_guide_strip_' in p['name']:cq.exporters.export(p['shape'],str(out/'formed_parts'/(p['name']+'.step')))
 (out/'parts.brep.pickle').write_bytes(pickle.dumps(serial));neutral_headers(out)
def seed_folder(name,keep):
 return a.out/name if keep in selected else a.out/f'.seed-{name}-{os.getpid()}'
if selected&set(NINE_U):
 seed=seed_folder('nine-u','nine-u')
 parts,_=build_full(seed,a.out/'cache',return_parts=True,exports=exports)
 if 'nine-u' in selected:save_parts(parts,seed);formed_part_report(parts,seed,exports)
 from full_intake import configure,export_variant
 for name,mode in (('nine-u-180','2x180'),('nine-u-120','3x120')):
  if name not in selected:continue
  chosen,_=configure(parts,mode);export_variant(chosen,json.loads((seed/'validation.json').read_text()),a.out/name,mode,exports);formed_part_report(chosen,a.out/name,exports)
  for filename in ('rear_panel_design.json','rear_interface_checks.json','cable_routes.json','removable_gpu_cassette.step','asus_pro_ws_3000p_reference.step','miwin_switch_backplane_reference.step'):
   src=seed/filename
   if src.exists():shutil.copy2(src,a.out/name/filename)
 if 'nine-u' not in selected:shutil.rmtree(seed)
if selected&set(MODULAR):
 # The intermediate eight-unit chassis is kept with the first modular variant.
 seed=seed_folder('intermediate-eight-u','modular')
 parts,_=build_seed(seed,a.out/'cache',return_parts=True,exports=exports)
 for name,intake in (('modular','3x140'),('modular-120-80','3x120_80'),('modular-180','2x180')):
  if name in selected:
   variant,_=build_modular(parts,a.out/name,return_parts=True,intake=intake,exports=exports);save_parts(variant,a.out/name);formed_part_report(variant,a.out/name,exports)
 if 'modular' not in selected:shutil.rmtree(seed)

"""Static, offline-capable site: landing page, CAD viewers, part lists and notes.

The page sources are in `site/`; every page shares its stylesheet and the header from `page`.

Usage:
  python scripts/build_compact_viewers.py ROOT LIBRARIES              # models and pages
  python scripts/build_compact_viewers.py ROOT LIBRARIES VARIANT...   # models only, for parallel builds
  python scripts/build_compact_viewers.py ROOT                        # pages only
"""
import csv
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

import fitz
import markdown

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
sys.path.insert(0,str(ROOT/'cad_source'))
from manufacturing_revision import load,step_shape,VARIANTS
from sheetmetal import bounds,sheet_parts
from render_preview import FRAME,project,render


def build(root,libraries,variants=VARIANTS):
    assets=root/'assets';assets.mkdir(exist_ok=True)
    for name in ('three.min.js','OrbitControls.js'):
        # Parallel single-variant builds write the same files, so each one is replaced atomically.
        temporary=assets/f'.{name}.{os.getpid()}';temporary.write_bytes((libraries/name).read_bytes());os.replace(temporary,assets/name)
    for variant in variants:
        pp=load(root/variant);rows=[];scad=['// Chassis structure and metric assembly hardware. Units: mm.'];fabricated={p['name'] for p in sheet_parts(pp)}
        part_files={p['part']:p['file'] for p in json.loads((root/variant/'parts-index.json').read_text())}
        for p in pp:
            if p['role']=='clearance' or p['group'] in ('board_alternatives','io_shield','oem_cage'):continue
            vs,fs=p['shape'].tessellate(.15,.25)
            rows.append(dict(name=p['name'],group=p['group'],role=p['role'],moving=p['moving'],color=p['color'],
                bounds=[round(q,3) for q in bounds(p['shape'])],notes=p.get('notes',''),optional=p.get('optional',False),file=part_files[p['name']] if p['name'] in fabricated else None,
                v=[round(q,4) for v in vs for q in v.toTuple()],f=[q for f in fs for q in f]))
            if p['role'] in ('fabricated','purchased'):
                sv,sf=step_shape(p).tessellate(.15,.25) if p['name'].startswith('Stock_hex_') else (vs,fs)
                scad.append('// '+p['name']+'\n'+'polyhedron(points='+json.dumps([[round(q,4) for q in v.toTuple()] for v in sv],separators=(',',':'))+',faces='+json.dumps(sf,separators=(',',':'))+',convexity=10);')
        (root/variant/'assembly.scad').write_text('\n'.join(scad))
        (root/variant/'model.js').write_text('window.chassisModel='+json.dumps(rows,separators=(',',':'))+';window.modelReady();')
        render(rows,root/variant/'preview.webp')
    # Pages index every variant's model, so a partial build leaves them to a pages-only run.
    if tuple(variants)==VARIANTS:refresh_pages(root)


# Each chassis has one viewer folder per fan option; the first is the base option.
CHASSIS={
    'full-chassis':dict(name='9U chassis',options={'nine-u':'6 × 120 mm','nine-u-180':'2 × 180 mm','nine-u-120':'3 × 120 mm'},
                        legacy={'6x120':'nine-u','2x180':'nine-u-180','3x120':'nine-u-120'}),
    'module':dict(name='5U module',options={'modular':'3 × 140 mm','modular-120-80':'3 × 120 + 5 × 80 mm','modular-180':'2 × 180 mm'},
                  legacy={'140':'modular','120':'modular-120-80','180':'modular-180'})}
PACKAGE='https://github.com/pedapudi/gpu-chassis/releases/latest/download/chassis-engineering-package.zip'
MARK='<svg viewBox="0 0 26 26" aria-hidden="true"><path fill="#fff" d="M1 4h24v18H1z"/>'+''.join(f'<path fill="#ff7a1f" d="M{3.2+2.5*i:g} 6.5h1.7v13H{3.2+2.5*i:g}z"/>' for i in range(8))+'</svg>'
ICON='data:image/svg+xml,'+MARK.replace(' aria-hidden="true"',' xmlns="http://www.w3.org/2000/svg"').replace('"',"'").replace('#','%23').replace('<','%3C').replace('>','%3E')


def fill(text,**values):
    for key,value in values.items():
        assert f'__{key}__' in text,key
        text=text.replace(f'__{key}__',str(value))
    return text


def page(title,body,up='',current=None,kind=''):
    """Every page: the shared head and header around one body. `up` is the relative path to the site root."""
    links=[('nine-u/interactive_model.html','9U chassis'),('modular/interactive_model.html','5U module'),('hardware.html','Notes')]
    nav=''.join(f'<a href="{up}{href}"'+(' aria-current="page"' if text==current else '')+f'>{text}</a>' for href,text in links)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>'
            f'<link rel="icon" href="{ICON}"><link rel="stylesheet" href="{up}assets/site.css?rev={revision(SITE/"site.css")}"></head><body class="{kind}">'
            f'<header class="top"><a class="brand" href="{up}index.html">{MARK}GPU chassis</a><nav aria-label="Pages">{nav}</nav><a class="button" href="{PACKAGE}">Download</a></header>\n{body}</body></html>')


def revision(path):return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def size(path):
    n=path.stat().st_size
    return f'{n/1e6:.0f} MB' if n>=9.5e6 else f'{n/1e6:.1f} MB' if n>=1e5 else f'{max(1,round(n/1e3))} KB'


def label(name):
    """Readable part name; shared STEP files carry a variant prefix only to keep file names distinct."""
    name=re.sub(r'^(modular_120_80|modular_180|modular|nine_u_180|nine_u_120|nine_u)_','',name)
    return html.escape(re.sub(r'(\d)p(\d)',r'\1.\2',name[0].upper()+name[1:]).replace('_',' '))


def figure(root,variant,text):
    """The chassis picture with its height dimensioned; one SVG unit is 1 mm of the shared projection."""
    shell=[p['bounds_mm'] for p in json.loads((root/variant/'parts-index.json').read_text()) if p['group'] in ('shell','lid')]
    low,high=min(b[2] for b in shell),max(b[5] for b in shell)
    (x,bottom),(_,top)=project(0,485,low),project(0,485,high)
    line=x-34;dimension=(f'<g class="dim"><path fill="none" style="stroke:#fff" d="M{x-6:.1f} {bottom:.1f}H{line-8:.1f}M{x-6:.1f} {top:.1f}H{line-8:.1f}M{line:.1f} {bottom:.1f}V{top:.1f}"/>'
        f'<path d="M{line:.1f} {top:.1f}l-5 16h10zM{line:.1f} {bottom:.1f}l-5 -16h10z"/></g><text transform="translate({line-12:.1f} {(top+bottom)/2:.1f}) rotate(-90)" text-anchor="middle">{high-low:.2f} mm</text>')
    if low>1:
        a,b=project(220,0,low/2-14);dimension+=f'<text x="{a:.0f}" y="{b:.0f}" text-anchor="middle">SilverStone RM53-502 case</text>'
    width,height=FRAME[2]-FRAME[0],FRAME[3]-FRAME[1]
    return f'<svg viewBox="-62 0 {width+72} {height+8}" role="img" aria-label="{text}"><image href="{variant}/preview.webp" width="{width}" height="{height}"/>{dimension}</svg>'


def thumbnail(sheet,target):
    # Drawn at twice the width and averaged down, then darkened, so thin lines stay visible.
    from PIL import Image
    pixels=sheet.get_pixmap(matrix=fitz.Matrix(1280/sheet.rect.width,1280/sheet.rect.width))
    Image.frombytes('RGB',(pixels.width,pixels.height),pixels.samples).resize((640,round(pixels.height/2)),Image.LANCZOS).point([round(255*(v/255)**2.2) for v in range(256)]*3).save(target,quality=82,method=6)


# Short names for sheet captions, matched in order against the part name.
SHORT={'U_shaped_body':'Body','U_body':'Body','rack_ear':'Rack ears','Lid_with':'Lid','lid_with':'Lid','cradle':'Power-supply cradle','Lower_rear_1p2mm':'Lower rear panel','MCIO':'Cable-entry frame',
       'GPU_tray':'GPU tray','cable_restraint_angle':'Cable-restraint angles','retention_flange':'Lower bracket flange','toe_receiver':'Lower toe receiver','handhold':'Handholds','WRX90':'Motherboard tray',
       'tie_tab':'Cable tie tab','side_ledge':'Crossbar ledges','crossbar':'Crossbar','rear_mesh_frame':'Rear frame','hex_rear_mesh':'Rear mesh','Cartridge_side_angle':'Cartridge side angles',
       'corner_angle':'Front corner angles','sill':'Rear sill','bracket_tapped_shelf':'Bracket shelf'}


def sheet_list(family,base,sheets,listed,rev):
    """One preview per drawing sheet. A sheet that holds part details names those parts."""
    out=''
    for sheet in sheets:
        n,title=sheet['page'],sheet['title'];parts=''
        if title.startswith('Part details'):
            names=dict.fromkeys(next((short for key,short in SHORT.items() if key in p['part']),label(p['part'])) for p in listed if int(p['drawing_sheet'])==n)
            first,*rest=names;title='Part details';parts='<small>'+', '.join([first]+[q if q.startswith('GPU') else q[0].lower()+q[1:] for q in rest])+'</small>'
        out+=(f'<li><a href="{base}/interactive_model.html?sheet={n}"><img src="drawings/{family}-{n}.webp?rev={rev}" width="640" height="453" loading="lazy" alt="">'
              f'<b>{n}. {title}</b>{parts}</a></li>')
    return out


def refresh_pages(root):
    assets=root/'assets';assets.mkdir(exist_ok=True);drawings=root/'drawings';drawings.mkdir(exist_ok=True)
    for name in ('site.css','viewer.js'):(assets/name).write_bytes((SITE/name).read_bytes())
    landing={}
    for family,chassis in CHASSIS.items():
        base=next(iter(chassis['options']));book=root/(family+'-drawings.pdf');doc=fitz.open(book)
        for i,sheet in enumerate(doc):
            (drawings/f'{family}-{i+1}.svg').write_text(sheet.get_svg_image(text_as_path=False))
            thumbnail(sheet,drawings/f'{family}-{i+1}.webp')
        listed=list(csv.DictReader((root/(family+'-parts-list.csv')).open()));sheets={p['part']:int(p['drawing_sheet']) for p in listed}
        manifests={v:json.loads((root/v/'parts-index.json').read_text()) for v in chassis['options']}
        data=dict(family=family,legacy=chassis['legacy'],sheets=json.loads((root/(family+'-drawings.index.json')).read_text()),sheetRatio=round(doc[0].rect.width/doc[0].rect.height,5),
                  drawingRevision=revision(book),partSheets={p['part']:sheets[p['drawing_family']] for rows in manifests.values() for p in rows},
                  options={v:dict(name=name,revision=revision(root/v/'model.js')) for v,name in chassis['options'].items()})
        viewer=fill((SITE/'viewer.html').read_text(),NAME=chassis['name'],FAMILY=family,BASE=base,SCRIPT=revision(SITE/'viewer.js'))
        for variant,rows in manifests.items():
            (root/variant/'interactive_model.html').write_text(page(chassis['name']+' model and drawings',fill(viewer,DATA=json.dumps(dict(data,variant=variant),separators=(',',':'))),'../',chassis['name'],'viewer'))
            (root/variant/'parts').mkdir(exist_ok=True)
            (root/variant/'parts/index.html').write_text(part_page(chassis,variant,rows,sheets))
        key='MODULE' if family=='module' else 'NINE_U'
        files=[(book.name,'All sheets, PDF',size(book)),
               (base+'/chassis_assembly.step','Assembly, STEP',size(root/base/'chassis_assembly.step')),(base+'/parts/index.html','Part files, STEP',f'{len({p["file"] for p in manifests[base]})} files'),
               (family+'-parts-list.csv','Parts list, CSV',size(root/(family+'-parts-list.csv'))),(family+'-hardware-list.csv','Hardware list, CSV',size(root/(family+'-hardware-list.csv')))]
        landing|={key+'_FIGURE':figure(root,base,f'{chassis["name"]} with its lid off, showing eight GPUs'),key+'_FANS':', '.join(f'<a href="{v}/interactive_model.html">{name}</a>' for v,name in chassis['options'].items()),
                  key+'_SHEETS':sheet_list(family,base,data['sheets'],listed,data['drawingRevision']),
                  key+'_FILES':''.join(f'<li><a href="{href}">{text}</a><span>{note}</span></li>' for href,text,note in files)}
    (root/'index.html').write_text(page('GPU chassis',fill((SITE/'index.html').read_text(),PACKAGE=PACKAGE,**landing)))
    (root/'hardware.html').write_text(notes())
    (root/'compact-package.json').write_text(json.dumps(dict(format='compact-manufacturing',variants=VARIANTS),indent=2))


def part_page(chassis,variant,rows,sheets):
    """One row per STEP file. Quantities count installed pieces of the chosen fan option."""
    grouped={}
    for p in rows:grouped.setdefault(p['file'],[]).append(p)
    body=''
    for file,pieces in grouped.items():
        p=pieces[0];sheet=sheets[p['drawing_family']];stl=f' · <a href="../{file[:-5]}.stl">STL for printing</a>' if p['group']=='printed_adapter' else ''
        body+=(f'<tr><td><a href="../interactive_model.html?part={p["part"]}">{label(p.get("step_part",p["part"]))}</a>'+(' (optional)' if p.get('optional') else '')+f'</td><td>{len(pieces)}</td>'
               f'<td><a href="../interactive_model.html?sheet={sheet}">Sheet {sheet}</a></td><td><a href="../{file}">STEP</a>{stl}</td></tr>')
    return page(chassis['name']+' parts',f'<main class="page"><article><h1>{chassis["name"]} parts</h1><p>Every part to make or cut for the {chassis["options"][variant]} fan option. Select a name to see the part in the model. '
        'Each STEP file has its own origin. The complete assembly gives the installed positions.</p>'
        f'<div class="scroll"><table><thead><tr><th>Part</th><th>Quantity</th><th>Drawing</th><th>Files</th></tr></thead><tbody>{body}</tbody></table></div></article></main>','../../',chassis['name'])


def notes():
    # One page holds all three documents, so their links to each other become section links.
    documents=('MANUFACTURING.md','SENDCUTSEND.md','ENGINEERING.md');body=contents='';titles={};converter=markdown.Markdown(extensions=['tables','fenced_code','toc'],extension_configs={'toc':dict(baselevel=2)})
    for name in documents:
        anchor=name[:-3].lower();section=converter.reset().convert((ROOT/name).read_text())
        title,*_=converter.toc_tokens;titles[name]=title['name'];prefix=lambda i:f'{anchor}-{i}'
        section=re.sub(r'(<h\d id=")([^"]+)',lambda m:m[1]+(anchor if m[2]==title['id'] else prefix(m[2])),section)
        contents+=f'<li><a href="#{anchor}">{title["name"]}</a><ul>'+''.join(f'<li><a href="#{prefix(t["id"])}">{t["name"]}</a></li>' for t in title['children'])+'</ul></li>'
        body+=section
    for name,title in titles.items():body=body.replace(f'>{name}</a>',f'>{title}</a>')
    for name in documents:body=re.sub(rf'href="{name}(?:#([^"]+))?"',lambda m:f'href="#{name[:-3].lower()}'+(f'-{m[1]}' if m[1] else '')+'"',body)
    body=body.replace('<table>','<div class="scroll"><table>').replace('</table>','</table></div>')
    return page('Construction, ordering and engineering notes',f'<main class="reading"><nav class="toc" aria-label="Contents"><details open><summary>Contents</summary><ul>{contents}</ul></details></nav>'
        f'<article><h1>Construction, ordering and engineering notes</h1>{body}</article></main>{CONTENTS_SCRIPT}',current='Notes')


# Marks the section being read, and keeps the contents folded on a phone.
CONTENTS_SCRIPT='''<script>const links=[...document.querySelectorAll('.toc a')],heads=links.map(a=>document.getElementById(a.hash.slice(1))),toc=document.querySelector('.toc'),fold=toc.firstElementChild,phone=matchMedia('(max-width:860px)');
function mark(){let i=heads.findLastIndex(h=>h.getBoundingClientRect().top<150);links.forEach((a,k)=>k===i?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));const a=links[i];if(a&&!phone.matches){const t=a.offsetTop;if(t<toc.scrollTop+40||t>toc.scrollTop+toc.clientHeight-80)toc.scrollTop=t-toc.clientHeight/2}}
addEventListener('scroll',()=>requestAnimationFrame(mark),{passive:true});fold.open=!phone.matches;phone.addEventListener('change',()=>fold.open=!phone.matches);toc.onclick=e=>{if(e.target.closest('a')&&phone.matches)fold.open=false};mark()</script>'''

if __name__=='__main__':
    if len(sys.argv)==2:refresh_pages(Path(sys.argv[1]))
    else:build(Path(sys.argv[1]),Path(sys.argv[2]),tuple(sys.argv[3:]) or VARIANTS)

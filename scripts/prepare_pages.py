"""Build a self-contained static viewer site from a verified engineering bundle."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('bundle', type=Path)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
config = json.loads((ROOT / 'bundle.json').read_text())
digest = hashlib.file_digest(args.bundle.open('rb'), 'sha256').hexdigest()
if digest != config['sha256']:
    raise SystemExit('Engineering bundle SHA-256 does not match bundle.json')
if args.out.exists():
    raise SystemExit('Output directory already exists; choose a fresh directory')
args.out.mkdir(parents=True)
with zipfile.ZipFile(args.bundle) as archive:
    for item in archive.infolist():
        path = PurePosixPath(item.filename)
        if '..' in path.parts or path.is_absolute() or path.parts[0] != 'chassis-engineering':
            raise SystemExit('Unexpected archive path: ' + item.filename)
        relative = PurePosixPath(*path.parts[1:])
        if not relative.parts or item.is_dir():
            continue
        if relative.parts[0] in ('cad_source', 'drawing_source') or relative.name == 'SHA256SUMS.json':
            continue
        destination = args.out.joinpath(*relative.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(item) as src, destination.open('wb') as dst:
            shutil.copyfileobj(src, dst)
spec = json.loads((args.out / 'compact-package.json').read_text())
required = ['index.html', 'hardware.html', 'full-chassis-drawings.pdf', 'module-drawings.pdf',
            'nine-u/front_cover.step', 'modular/front_cover.step']
for variant in spec['variants']:
    required += [variant + '/' + name for name in ('interactive_model.html', 'model.js', 'chassis_assembly.step', 'parts-index.json', 'revision-validation.json')]
    check = json.loads((args.out / variant / 'revision-validation.json').read_text())
    if not check['pass']:
        raise SystemExit('CAD validation failed: ' + variant)
    for name,field in (('service-validation.json','pass'),('assembly-validation.json','passed')):
        check_path=args.out/variant/name
        if not check_path.is_file() or not json.loads(check_path.read_text()).get(field):
            raise SystemExit('Missing or failed '+name+': '+variant)
    manifest=json.loads((args.out/variant/'parts-index.json').read_text())
    for part in manifest:
        target=(args.out/variant/part['file']).resolve()
        if not target.is_relative_to(args.out.resolve()) or not target.is_file():
            raise SystemExit('Missing or unsafe part STEP: '+variant+'/'+part['part'])
consolidation=args.out/'part-consolidation-validation.json'
if consolidation.exists() and not json.loads(consolidation.read_text()).get('passed'):
    raise SystemExit('Shared part STEP validation failed')
missing = [name for name in required if not (args.out / name).is_file()]
if missing:
    raise SystemExit('Missing compact viewer files: ' + ', '.join(missing))
(args.out / '.nojekyll').touch()
size = sum(p.stat().st_size for p in args.out.rglob('*') if p.is_file())
if size >= 1_000_000_000:
    raise SystemExit('Site exceeds the publication size budget')
print(f'Compact static site verified: {size / 1_000_000:.1f} MB')

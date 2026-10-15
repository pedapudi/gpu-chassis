"""Build, validate and package every chassis variant in dependency order.

This driver defines the manufacturing pipeline. Each step is one of the
scripts listed in README.md, run for one variant at a time where the work is
per variant, so independent variants run in parallel.

Usage:
  python scripts/build_all.py --out work --libs path/to/threejs-libraries [--node path/to/node]
  python scripts/build_all.py --out work --variant nine-u        # single-variant development loop
  python scripts/build_all.py --out work --libs LIBS --fabricator sendcutsend [--finish recommended|powder_coat|g90]

The baseline is cached: work/baseline/.build-stamp.json records a hash of
every local module that cad_source/rebuild.py imports, directly or
indirectly, together with the CAD library versions. When that hash matches
and the requested variants exist, the baseline step is skipped. The package
and consolidated trees are always rebuilt. Shape-validity results for large
shapes are shared through work/cache (see cad_source/validity_cache.py).

A full build writes work/package and work/consolidated. A --variant build
writes only the listed work/package/VARIANT folders and runs the per-variant
checks; drawing books, viewer pages and consolidation need every variant.
--fast skips the slowest checks for development; it is not a release gate.

`--fabricator sendcutsend` rebuilds the three 5U module variants for
SendCutSend after the original manufacturing revision and adds the SCS rule
and tolerance-stack checks for them. The 9U variants and the shared baseline
are the same as in the default `original` build.
"""
import argparse
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NINE_U = ('nine-u', 'nine-u-180', 'nine-u-120')
MODULAR = ('modular', 'modular-120-80', 'modular-180')
VARIANTS = NINE_U+MODULAR
# Per-variant checks in their required order. Both PSU and assembly checks
# write assembly-validation.json; the assembly-STEP check runs last and covers
# all three assembly files.
CHECKS = [('validate_revision', 'scripts/validate_manufacturing_revision.py'),
          ('validate_front', 'scripts/validate_front_clearance.py'),
          ('validate_crossbar', 'scripts/validate_service_crossbar.py'),
          ('audit_fasteners', 'scripts/audit_fastener_access.py'),
          ('validate_psu', 'scripts/validate_inward_psu.py'),
          ('validate_rivets', 'scripts/validate_rear_rivets.py'),
          ('validate_asm_steps', 'scripts/validate_assembly_steps.py')]
FAST_SKIPS = ('validate_revision', 'validate_crossbar', 'audit_fasteners')
# Module checks added by the SendCutSend profile.
SCS_CHECKS = [('check_scs', 'scripts/check_sendcutsend.py'), ('validate_scs_stackups', 'scripts/validate_scs_stackups.py')]


def import_closure(entry, folders):
    """Local source files imported by `entry`, directly or indirectly, including imports inside functions."""
    seen, todo = set(), [entry]
    while todo:
        path = todo.pop()
        if path in seen:continue
        seen.add(path)
        for node in ast.walk(ast.parse(path.read_text(), str(path))):
            if isinstance(node, ast.Import):names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:names = [node.module]
            else:continue
            for name in names:
                found = next((f/(name.split('.')[0]+'.py') for f in folders if (f/(name.split('.')[0]+'.py')).is_file()), None)
                if found:todo.append(found)
    return sorted(seen)


def library_versions():
    versions = {'python': sys.version.split()[0]}
    for name in ('cadquery', 'cadquery-ocp', 'ezdxf'):
        try:versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:versions[name] = None
    return versions


def baseline_key(legacy_exports):
    # rebuild.py runs with cad_source first on sys.path; build_nine_u also adds the repository root.
    files = import_closure(ROOT/'cad_source/rebuild.py', [ROOT/'cad_source', ROOT])
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.relative_to(ROOT).as_posix().encode()+b'\0'+f.read_bytes()+b'\0')
    digest.update(json.dumps(dict(library_versions(), legacy_exports=legacy_exports), sort_keys=True).encode())
    return digest.hexdigest(), [f.relative_to(ROOT).as_posix() for f in files]


def rebuild_groups(variants, jobs):
    """Split each family's variants into process groups; each group builds its family seed once."""
    groups = [[v for v in family if v in variants] for family in (NINE_U, MODULAR)]
    groups = [g for g in groups if g]
    while len(groups) < jobs and any(len(g) > 1 for g in groups):
        largest = max(groups, key=len)
        groups.append([largest.pop()])
    return groups


class Task:
    def __init__(self, name, stage, command, deps=(), variant=None):
        self.name, self.stage, self.command, self.deps, self.variant = name, stage, command, set(deps), variant
        self.start = self.end = None


def run_tasks(tasks, jobs, logs, env, t0, on_success=None):
    """Run tasks in list order as dependencies allow, with at most `jobs` at once; stop on the first failure."""
    pending = list(tasks); done = set(); running = {}; failed = []
    names = {t.name for t in tasks}
    for t in tasks:t.deps &= names
    with ThreadPoolExecutor(max(1, jobs)) as pool:
        while pending or running:
            if not failed:
                for t in [t for t in pending if t.deps <= done]:
                    if len(running) >= jobs:break
                    pending.remove(t)
                    t.start = time.time()
                    print(f'[{t.start-t0:7.1f}s] start {t.name}', flush=True)
                    running[pool.submit(execute, t, logs, env)] = t
            elif not running:break
            if not running:
                raise SystemExit('Dependency cycle among: '+', '.join(t.name for t in pending))
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in finished:
                t = running.pop(future); t.end = time.time(); code = future.result()
                status = 'ok  ' if code == 0 else f'FAIL (exit {code})'
                print(f'[{t.end-t0:7.1f}s] {status} {t.name} ({t.end-t.start:.1f}s)', flush=True)
                if code == 0:
                    done.add(t.name)
                    if on_success:on_success(t)
                else:
                    failed.append(t)
                    lines = (logs/(t.name+'.log')).read_text(errors='replace').splitlines()
                    print('\n'.join('    '+line for line in lines[-40:]), flush=True)
    return failed


def execute(task, logs, env):
    with open(logs/(task.name+'.log'), 'w') as log:
        log.write('$ '+' '.join(map(str, task.command))+'\n'); log.flush()
        return subprocess.call([str(c) for c in task.command], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', type=Path, required=True, help='build root; receives baseline/, package/, consolidated/, cache/ and logs/')
    ap.add_argument('--variant', nargs='+', choices=VARIANTS, help='build and check only these variants (development loop)')
    ap.add_argument('--libs', type=Path, help='folder with three.min.js and OrbitControls.js; required for a full build')
    ap.add_argument('--node', help='Node.js executable for validate_compact_package.py; the final package check is skipped without it')
    ap.add_argument('--jobs', type=int, default=8, help='maximum concurrent processes (default 8; each CAD process uses about 3 cores, and more jobs did not help on 24 cores)')
    ap.add_argument('--fast', action='store_true', help='skip the slowest checks ('+', '.join(FAST_SKIPS)+'); not a release gate')
    ap.add_argument('--force-baseline', action='store_true', help='rebuild the baseline even when its cache is current')
    ap.add_argument('--legacy-exports', action='store_true', help='also write baseline files read only by legacy package scripts')
    ap.add_argument('--fabricator', choices=('original', 'sendcutsend'), default='original', help='fabricator profile (default original: the design as drawn)')
    ap.add_argument('--finish', choices=('recommended', 'powder_coat', 'g90'), default='recommended', help='SendCutSend finish for the module parts')
    a = ap.parse_args()
    full = not a.variant
    variants = list(VARIANTS) if full else [v for v in VARIANTS if v in a.variant]
    if full and not a.libs:ap.error('--libs is required for a full build')
    out = a.out.resolve(); base, package, consolidated, logs = out/'baseline', out/'package', out/'consolidated', out/'logs'
    for folder in (base, logs, out/'cache'):folder.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUNBUFFERED='1', GPU_CHASSIS_CACHE=str(out/'cache'))
    py = sys.executable; t0 = time.time()
    if a.fast:
        print('FAST MODE: skipping '+', '.join(FAST_SKIPS)+' and the final package check. This build is not a release gate.', flush=True)

    # Baseline: rebuild only variants whose cached copy is missing or stale.
    key, closure = baseline_key(a.legacy_exports)
    stamp_path = base/'.build-stamp.json'
    try:stamp = json.loads(stamp_path.read_text())
    except (OSError, ValueError):stamp = {}
    built = set(stamp.get('variants', [])) if stamp.get('key') == key and not a.force_baseline else set()
    built = {v for v in built if (base/v/'parts.brep.pickle').is_file()}
    todo = [v for v in variants if v not in built]
    print(f'Baseline import closure: {len(closure)} files, key {key[:12]}', flush=True)
    if not todo:print('Baseline cache is current; skipping the baseline rebuild for '+', '.join(variants), flush=True)
    stamp_lock = threading.Lock()

    def record(task):
        if task.stage != 'baseline':return
        with stamp_lock:
            built.update(task.variant)
            stamp_path.write_text(json.dumps(dict(key=key, variants=sorted(built), closure=closure), indent=2))

    tasks = []; rebuild_task = {}
    for group in rebuild_groups(todo, a.jobs):
        for v in group:shutil.rmtree(base/v, ignore_errors=True)
        command = [py, 'cad_source/rebuild.py', '--out', base, '--variant', *group]+(['--legacy-exports'] if a.legacy_exports else [])
        t = Task('baseline-'+'+'.join(group), 'baseline', command, variant=group)
        tasks.append(t); rebuild_task.update({v: t.name for v in group})

    # Package: fresh folders, so stale results never survive a rebuild.
    if full:
        shutil.rmtree(package, ignore_errors=True); shutil.rmtree(consolidated, ignore_errors=True)
    else:
        for v in variants:shutil.rmtree(package/v, ignore_errors=True)
    package.mkdir(parents=True, exist_ok=True)
    profile = ['--fabricator', a.fabricator, '--finish', a.finish] if a.fabricator != 'original' else []
    for v in variants:
        tasks.append(Task('revision-'+v, 'revision', [py, 'scripts/build_manufacturing_revision.py', base, package, v]+profile, [rebuild_task.get(v, '')], v))
    if full:
        tasks.append(Task('drawings', 'drawings', [py, 'drawing_source/compact_drawings.py', package], ['revision-'+v for v in variants]))
    if a.libs:
        for v in variants:
            tasks.append(Task('viewer-model-'+v, 'viewers', [py, 'scripts/build_compact_viewers.py', package, a.libs.resolve(), v], ['revision-'+v], v))
    checks = []
    for stage, script in CHECKS:
        if a.fast and stage in FAST_SKIPS:continue
        for v in variants:
            if stage == 'validate_psu' and v not in NINE_U:continue
            deps = ['revision-'+v]+(['validate_psu-'+v] if stage == 'validate_asm_steps' else [])
            command = [py, script, base, package, v] if stage == 'validate_revision' else [py, script, package/v]
            checks.append(Task(stage+'-'+v, stage, command, deps, v))
    if a.fabricator == 'sendcutsend':
        for stage, script in SCS_CHECKS:
            for v in variants:
                if v in MODULAR:
                    checks.append(Task(stage+'-'+v, stage, [py, script, package/v], ['revision-'+v], v))
    # Slow checks first, so they overlap the shorter package steps.
    tasks += sorted(checks, key=lambda t: [s for s, _ in CHECKS].index(t.stage) if t.stage in FAST_SKIPS else 99)
    if full:
        tasks.append(Task('viewers', 'viewers', [py, 'scripts/build_compact_viewers.py', package], ['drawings']+['viewer-model-'+v for v in variants]))
        tasks.append(Task('consolidate', 'consolidate', [py, 'scripts/consolidate_part_steps.py', package, consolidated], ['viewers']+[t.name for t in checks]))
        tasks.append(Task('viewers_refresh', 'viewers_refresh', [py, 'scripts/build_compact_viewers.py', consolidated], ['consolidate']))
        tasks.append(Task('validate_fan_plates', 'validate_fan_plates', [py, 'scripts/validate_fan_plates.py', consolidated], ['viewers_refresh']))
        if a.node and not a.fast:
            tasks.append(Task('validate_compact_package', 'validate_compact_package', [py, 'scripts/validate_compact_package.py', consolidated, a.node], ['validate_fan_plates']))
    failed = run_tasks(tasks, a.jobs, logs, env, t0, record)

    stages = {}
    for t in tasks:
        if t.start and t.end:
            s = stages.setdefault(t.stage, [t.start, t.end, 0.]); s[0] = min(s[0], t.start); s[1] = max(s[1], t.end); s[2] += t.end-t.start
    total = time.time()-t0
    print(f'\n{"stage":28s} {"wall s":>8s} {"process s":>10s}')
    for stage, (start, end, busy) in stages.items():print(f'{stage:28s} {end-start:8.1f} {busy:10.1f}')
    print(f'{"total":28s} {total:8.1f}')
    (logs/'timings.json').write_text(json.dumps(dict(total_s=total, jobs=a.jobs, fast=a.fast, variants=variants,
        stages={k: dict(wall_s=v[1]-v[0], process_s=v[2]) for k, v in stages.items()},
        tasks={t.name: dict(start_s=t.start-t0, end_s=t.end-t0) for t in tasks if t.start and t.end}), indent=2))
    skipped = []
    if not full:skipped.append('drawings, viewer pages, consolidation and package checks (they need every variant)')
    if full and not (a.node and not a.fast):skipped.append('validate_compact_package.py ('+('fast mode' if a.fast else 'no --node')+')')
    if a.fast:skipped.append(', '.join(FAST_SKIPS)+' (fast mode; NOT A RELEASE GATE)')
    for s in skipped:print('Skipped:', s)
    if failed:raise SystemExit('Failed: '+', '.join(t.name for t in failed))


if __name__ == '__main__':main()

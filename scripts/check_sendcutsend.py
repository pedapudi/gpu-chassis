"""Check every custom sheet part in module packages against the SendCutSend rules.

Usage: python scripts/check_sendcutsend.py PACKAGE/VARIANT [PACKAGE/VARIANT ...] [--report-only]

Writes sendcutsend-checks.json in each folder. Stock mesh and printed parts
are not SendCutSend (SCS) parts and are skipped. Every SCS warning or
caution counts as a failure: a part fails when it is not one formed sheet of
an SCS gauge at the SCS bend radius, or when a flange, channel, hole, cutout,
nut, tapped hole or finish breaks a rule in cad_source/fabricator.py. There
are no accepted exceptions. With --report-only the results are written
without failing, which is how the original design is audited.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad_source'))
from manufacturing_revision import load
from sheetmetal import sheet_parts
from scs_rules import analyze
import fabricator


def scs_parts(parts):
    return [p for p in sheet_parts(parts) if not p['name'].startswith('Stock_hex_') and p['group'] != 'printed_adapter']


def run(folder, report_only=False):
    parts = load(folder)
    report = json.loads((folder / 'manufacturing-changes.json').read_text())
    finish = report.get('fabricator', {}).get('finish', 'recommended')
    rows = []
    for p in scs_parts(parts):
        row = analyze(p)
        chosen = p.get('scs_finish')
        row['ordered_finish'] = chosen
        if chosen and 'finish' in row and not row['finish'][chosen]['feasible']:
            row['violations'].append(dict(rule='ordered_finish', detail=f'{chosen} is not available for this part: ' + '; '.join(row['finish'][chosen]['reasons'])))
        rows.append(row)
    failed = [r for r in rows if r['violations']]
    result = dict(configuration=folder.name, fabricator=fabricator.from_report(report), finish=finish, parts=rows,
                  failed_parts=[r['part'] for r in failed], passed=not failed,
                  rules='Gauge and SCS bend radius; one continuous formed sheet; minimum flange and flange contact; channel base at least twice '
                        'the flange; features 6 mm (.048-.074 in) or 8 mm (.104-.119 in) from bend centerlines; SCS nut edge, bend and spacing '
                        'distances and 1 in part width; SCS M3 taps in .059 in and thicker, 1.86 mm from edges, in parts at least 1 x 1.5 in; '
                        'no formed threads or welds; the ordered finish is available. Cautions count as failures.',
                  scope='Geometric process rules. Fits and tolerance stacks are in scs-stackups.json.')
    (folder / 'sendcutsend-checks.json').write_text(json.dumps(result, indent=2))
    for r in rows:
        status = 'ok  ' if not r['violations'] else 'FAIL'
        print(status, r['part'], r.get('gauge'), 'bends', r.get('bend_count'), r.get('hardware'), r.get('ordered_finish'), flush=True)
        for v in r['violations']:
            print('      ', v['rule'], '-', v['detail'], flush=True)
    print(folder.name, 'SendCutSend rules', 'passed' if result['passed'] else f'FAILED for {len(failed)} parts', flush=True)
    return result


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    only = '--report-only' in sys.argv
    results = [run(Path(a), only) for a in args]
    if not only and not all(r['passed'] for r in results):
        raise SystemExit(1)

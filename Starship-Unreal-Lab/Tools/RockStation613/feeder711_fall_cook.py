"""Isolated candidate package for the Feeder711 intermittent fall: 40 objects in ONE package = the fixed part with the splash guard,
the original split drum and ore stones 00-37. Scene rows: the two existing feeder rows of feeder711_spin_client.cook() (belt_mine/feeder711/
fixed-fit -> the guarded fixed part, belt_mine/feeder711/drum unchanged); the 38 stones are shipped only (no rows) for the four-slot runtime.
Truth = the native readback: batch/import/import-table.json + each asset's create.json / reopen.json (feeder711_fall_batch.py native, table)
and uv/split/drum. Reuses playable_study.bundle(..., extra_assets=...) unchanged. Isolated folders only; the release assembly, saves and frozen
packages are only read. Usage (from Starship-Unreal-Lab): python Tools/RockStation613/feeder711_fall_cook.py check | cook | verify"""
import re
import hashlib
import sys
from pathlib import Path
from candidate_review import game, observe_stop_request
from feeder711_rotor import root
from feeder711_splash import out as splash

IMPORT = splash / 'batch/import'
CONTENT = splash / 'batch/cook'
STONES = 38


def readback(name, folder, asset=None):
    spec = game.read(folder / 'input.json'); made = game.read(folder / 'create.json'); again = game.read(folder / 'reopen.json')
    assert again == made, (name, 'reopen != create')
    assert asset is None or spec['asset'] == made['asset'] == asset, (name, spec['asset'], made['asset'], asset)
    assert game.digest(Path(spec['obj']['path'])) == spec['obj']['sha256'] == made['objSHA'], (name, 'obj sha')
    assert made['counts'] == spec['counts'] and made['collisionTriangles'] is False and made['simpleColliders'] == 0, (name, 'counts / collision')
    return spec, made


def objects():
    table_file = IMPORT / 'import-table.json'
    missing = [p for p in (table_file, root / 'drum/reopen.json') if not p.exists()]
    if missing: raise SystemExit('missing input: ' + ', '.join(str(p) for p in missing) + ' (run feeder711_fall_batch.py native then table)')
    t = game.read(table_file)
    ids = sorted(s['id'] for s in t['stones'])
    if ids != list(range(STONES)): raise SystemExit('stone ids in import-table.json: missing %s, extra %s' % (sorted(set(range(STONES)) - set(ids)), sorted(set(ids) - set(range(STONES)))))
    rows = [dict(kind='fixed', name='fixed-guard', asset=t['fixed']['asset'], folder=IMPORT / 'fixed-guard')]
    rows += [dict(kind='stone', id=s['id'], name='ore-%02d' % s['id'], asset=s['asset'], folder=IMPORT / ('ore-%02d' % s['id'])) for s in sorted(t['stones'], key=lambda s: s['id'])]
    for r in rows: r['spec'], r['made'] = readback(r['name'], r['folder'], r['asset'])
    spec, made = readback('drum', root / 'drum')
    rows.insert(1, dict(kind='drum', name='drum', asset=spec['asset'], folder=root / 'drum', spec=spec, made=made))
    assert len({r['asset'] for r in rows}) == len(rows) == STONES + 2, 'object paths not unique'
    return rows


def check():
    rows = objects()
    CONTENT.mkdir(parents=True, exist_ok=True)
    game.write(CONTENT / 'objects.json', dict(count=len(rows), objects=[dict(kind=r['kind'], id=r.get('id'), asset=r['asset'], objSHA=r['made']['objSHA'], counts=r['made']['counts']) for r in rows]))
    print('objects', len(rows))


def cook():
    observe_stop_request()
    rows = objects()
    stock = game.read(game.lab / 'Automation/Evidence/YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert game.digest(Path(stock['path'])) == stock['sha256']
    table = game.read(Path(stock['path']))
    for part, r in (('fixed-fit', rows[0]), ('drum', rows[1])):
        origin = r['spec']['placementCm']
        bounds = [[a + b for a, b in zip(v, origin)] for v in r['made']['boundsCm']]
        table['pieces'].append(dict(id='belt_mine/feeder711/' + part, asset=r['asset'], site='belt_mine', scale=1, forcedLod=1,
            xAxisUe=[0, -1, 0], yAxisUe=[1, 0, 0], zAxisUe=[0, 0, 1], boundsUeCm=bounds, locationUeCm=origin))
        table['instances'] += 1
    CONTENT.mkdir(parents=True, exist_ok=True)
    game.write(CONTENT / 'asset.json', dict(asset=rows[0]['asset']))
    game.bundle(CONTENT, Path(rows[0]['asset'][6:]), 'Feeder711FallCook', assembly=table, extra_assets=[r['asset'] for r in rows[1:]])


def listed(lines):
    # '/Game/<rel>' for every '<root>/Content/<rel>.uasset' named in a pak listing or a response file
    return {'/Game/' + m.group(1) for m in re.finditer(r'(?:WayfarerCandidate|HostProject)/Content/([^"\s]+?)\.uasset', lines)}


def verify():
    rows = objects(); expected = {r['asset'] for r in rows}
    bundle = CONTENT / 'bundle'; pak = bundle / 'Cavern613_P.pak'
    assert pak.exists() and (bundle / 'files.json').exists(), 'no package yet: run cook'
    assert game.read(bundle / 'files.json')[pak.name] == game.digest(pak), 'pak changed after cook'
    opts = ['-unattended', '-NoCrashDialog', '-notraceserver', '-notracethreading', '-traceautostart=0']
    game.run_tool([str(game.engine / 'UnrealPak.exe'), str(pak), '-List', *opts], game.host, 'pak-list-headless', bundle)
    listing = (bundle / 'pak-list-headless.log').read_text('utf8', errors='replace')
    mount, = re.findall(r'with mount point "([^"]+)"', listing)
    members = {mount + path: digest.lower() for path, digest in
               re.findall(r'Display: "([^"]+)" offset: [^\n]+?sha1: ([a-fA-F0-9]{40})', listing)}
    actual = listed('\n'.join(members))
    assembly_member = '../../../WayfarerCandidate/Content/World428/Data/assembly.json'
    io = listed((bundle / 'io.txt').read_text('utf8'))
    assembly = game.read(bundle / 'assembly.json')
    feeder = {p['id']: p['asset'] for p in assembly['pieces'] if p['id'].startswith('belt_mine/feeder711/')}
    stoneIds = sorted(int(re.search(r'_(\d+)$', a).group(1)) for a in actual if '/SM_FeederOre_' in a)
    report = dict(expected=len(expected), inPak=len(actual & expected), missingInPak=sorted(expected - actual), missingInIoStore=sorted(expected - io),
                  stoneIdsInPak=stoneIds, stonesComplete=stoneIds == list(range(STONES)),
                  assemblyInPak=members.get(assembly_member)==hashlib.sha1((bundle/'assembly.json').read_bytes()).hexdigest(),
                  feederRows=feeder, rowsOk=feeder == {'belt_mine/feeder711/fixed-fit': rows[0]['asset'], 'belt_mine/feeder711/drum': rows[1]['asset']},
                  stoneRows=sorted(k for k, v in feeder.items() if '/SM_FeederOre_' in v))
    report['ok'] = not report['missingInPak'] and not report['missingInIoStore'] and report['stonesComplete'] and report['assemblyInPak'] and report['rowsOk'] and not report['stoneRows']
    game.write(CONTENT / 'package-check.json', report)
    if not report['ok']: raise SystemExit('package check failed: %s' % {k: report[k] for k in ('missingInPak', 'missingInIoStore', 'stonesComplete', 'assemblyInPak', 'rowsOk')})
    print('package ok', report['inPak'], 'objects')


if __name__ == '__main__':
    {'check': check, 'cook': cook, 'verify': verify}[sys.argv[1]]()

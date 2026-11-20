"""Dry run of feeder711_fall_cook.py without Unreal. Stand-ins: candidate_review (game, observe_stop_request), feeder711_rotor (root),
feeder711_splash (out). game.bundle mirrors playable_study.bundle's response files (io.txt / pak.txt mapping lines, assembly.json) without
cooking; game.run_tool('pak-list') writes an UnrealPak -List style log from pak.txt. The readback (create / reopen / import-table) is SYNTHETIC,
built from the frozen p0 inputs, only to exercise the code; the drum readback and the stock assembly are the real files, read only.
Scenarios: missing import-table; full 40; package missing ore-23; import-table missing stone 7.
Usage: python test_cook.py <dir with feeder711_fall_cook.py> <scratch root> <Starship-Unreal-Lab> <p0 package> <out json>"""
import sys, os, json, types, hashlib, shutil
from pathlib import Path
NEW, ROOT, LAB, P0, OUTJ = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5]
DROP = {'asset': None}
class Game:
    lab = LAB; host = Path('isolated-host'); engine = Path('Engine/Binaries/Win64')
    def read(self, p): return json.loads(Path(p).read_bytes())
    def write(self, p, d): Path(p).write_text(json.dumps(d, indent=1), 'utf8')
    def digest(self, p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    def bundle(self, study_out, mesh_path, cook_root, *, assembly=None, extra_assets=()):
        b = Path(study_out) / 'bundle'; b.mkdir(exist_ok=True); content = ROOT / 'Work' / cook_root / 'Windows/HostProject/Content'
        assets = [Path(mesh_path), *(Path(p[6:]) for p in extra_assets)]
        if DROP['asset']: assets = [a for a in assets if '/Game/' + a.as_posix() != DROP['asset']]
        files = [content / (a.as_posix() + s) for a in assets for s in ('.uasset', '.uexp')]
        self.write(b / 'assembly.json', assembly)
        m = lambda src, mount: f'"{src}" "../../../{mount}"'
        (b / 'io.txt').write_text('\n'.join(m(p, 'HostProject/Content/' + p.relative_to(content).as_posix()) for p in files) + '\n', 'utf8')
        pak = [*(m(p, 'WayfarerCandidate/Content/' + p.relative_to(content).as_posix()) for p in files), m(b / 'assembly.json', 'WayfarerCandidate/Content/World428/Data/assembly.json')]
        (b / 'pak.txt').write_text('\n'.join(pak) + '\n', 'utf8'); (b / 'Cavern613_P.pak').write_bytes('\n'.join(pak).encode())
        self.write(b / 'files.json', {'Cavern613_P.pak': self.digest(b / 'Cavern613_P.pak')})
    def run_tool(self, args, cwd, name, folder, env=None):
        assert name == 'pak-list' and args[0].endswith('UnrealPak.exe') and args[2] == '-List'
        lines = [l.split('" "../../../')[1].rstrip('"') for l in (Path(folder) / 'pak.txt').read_text('utf8').splitlines() if l]
        (Path(folder) / 'pak-list.log').write_text('\n'.join('LogPakFile: Display: "%s" offset: %d, size: 1024 bytes, sha1: 00, compression: None.' % (p, i * 1024) for i, p in enumerate(lines)) + '\n', 'utf8')
game = Game()
cr = types.ModuleType('candidate_review'); cr.game = game; cr.observe_stop_request = lambda: None
rot = types.ModuleType('feeder711_rotor'); spl = types.ModuleType('feeder711_splash')
rot.root = ROOT / 'split'; spl.out = ROOT / 'splash'
sys.modules.update({'candidate_review': cr, 'feeder711_rotor': rot, 'feeder711_splash': spl})
sys.path.insert(0, str(NEW)); import feeder711_fall_cook as FC
REALDRUM = LAB / 'Automation/Evidence/Feeder711/uv/split/drum'
def setup(name, table=True, drop_stone=None):
    base = ROOT / name; shutil.rmtree(base, ignore_errors=True)
    FC.root = base / 'split'; FC.IMPORT = base / 'splash/batch/import'; FC.CONTENT = base / 'splash/batch/cook'
    (FC.root / 'drum').mkdir(parents=True)
    for f in ('input.json', 'create.json', 'reopen.json'): shutil.copyfile(REALDRUM / f, FC.root / 'drum' / f)
    order = json.loads((P0 / 'batch/batch.json').read_bytes())['importOrder']; stones = []
    for a in order:
        d = FC.IMPORT / a['name']; d.mkdir(parents=True); spec = json.loads((P0 / a['dir'] / 'input.json').read_bytes()); shutil.copyfile(P0 / a['dir'] / 'input.json', d / 'input.json')
        rec = dict(asset=spec['asset'], counts=spec['counts'], materials=spec['materials'], boundsCm=[[-40, -40, -40], [40, 40, 40]], collisionTriangles=False, simpleColliders=0, objSHA=spec['obj']['sha256'])
        for ph in ('create', 'reopen'): game.write(d / (ph + '.json'), rec)
        if a['name'].startswith('ore-'): stones.append(dict(id=int(a['name'][4:]), asset=a['asset'], localOriginUeCm=a['localOriginUeCm'], localBoundsCm=rec['boundsCm']))
    if drop_stone is not None: stones = [s for s in stones if s['id'] != drop_stone]
    if table: game.write(FC.IMPORT / 'import-table.json', dict(basis='synthetic for the dry run', fixed=dict(asset=order[0]['asset'], localOriginUeCm=[0, 0, 0], counts=order[0]['counts']), stones=stones))
def run(step):
    try: step(); return None
    except SystemExit as e: return str(e)
    except AssertionError as e: return 'AssertionError ' + str(e)
rep = {}
setup('missing-table', table=False); rep['missingTable'] = {'check': run(FC.check)}
setup('full'); DROP['asset'] = None
rep['full'] = {'check': run(FC.check), 'objects': game.read(FC.CONTENT / 'objects.json')['count'], 'cook': run(FC.cook), 'verify': run(FC.verify)}
rep['full']['packageCheck'] = game.read(FC.CONTENT / 'package-check.json')
setup('pak-missing-ore23'); DROP['asset'] = '/Game/World428/Feeder711/Batch/SM_FeederOre_23'
rep['pakMissingOre23'] = {'cook': run(FC.cook), 'verify': run(FC.verify)}; rep['pakMissingOre23']['packageCheck'] = {k: v for k, v in game.read(FC.CONTENT / 'package-check.json').items() if k != 'feederRows'}
setup('table-missing-7', drop_stone=7); DROP['asset'] = None; rep['tableMissing7'] = {'check': run(FC.check)}
pc = rep['full']['packageCheck']; pm = rep['pakMissingOre23']['packageCheck']
checks = {
 'missing import-table is named, nothing cooked': rep['missingTable']['check'] is not None and 'missing input' in rep['missingTable']['check'] and 'import-table.json' in rep['missingTable']['check'],
 'full: 40 objects checked against the readback': rep['full']['check'] is None and rep['full']['objects'] == 40,
 'full: package listing holds all 40, stones 00-37, assembly, two feeder rows only': rep['full']['verify'] is None and pc['ok'] and pc['inPak'] == 40 and pc['stonesComplete'] and pc['assemblyInPak'] and pc['rowsOk'] and not pc['stoneRows'],
 'full: rows = fixed-fit -> FixedGuard, drum -> split drum': pc['feederRows'] == {'belt_mine/feeder711/fixed-fit': '/Game/World428/Feeder711/Batch/SM_Feeder_FixedGuard', 'belt_mine/feeder711/drum': '/Game/World428/Feeder711/Split/SM_Feeder_drum'},
 'package missing ore-23 is caught and named': rep['pakMissingOre23']['verify'] is not None and pm['missingInPak'] == ['/Game/World428/Feeder711/Batch/SM_FeederOre_23'] and not pm['stonesComplete'] and not pm['ok'],
 'import-table missing stone 7 is caught': rep['tableMissing7']['check'] is not None and 'missing [7]' in rep['tableMissing7']['check']}
rep['checks'] = checks; rep['allPassed'] = all(checks.values())
json.dump(rep, open(OUTJ, 'w'), indent=1, default=str); print('DRY_OK' if rep['allPassed'] else 'DRY_FAIL', json.dumps(checks, ensure_ascii=False))

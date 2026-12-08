"""Prepare only two existing launch links after MAIN233 visual acceptance.

No launches or player-data access. Reuses the reviewed link parser/transaction.
"""
from pathlib import Path
import ast
import ctypes
import hashlib
import json
import shutil
import struct

LAB = Path(__file__).resolve().parents[1]
E = LAB / 'Automation/Evidence'
OUT = E / 'Flight233-20261029'
OLD = E / 'EngineerGait-20261028'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    visual = read(OUT / 'visual-review.json')
    assert visual['task'] == 'MAIN233' and visual['passed']
    assert not (OUT / 'launch-before.json').exists(), 'Inspect existing proposal instead'
    cpu = Path(visual['cpuRun'])
    assert cpu.parent == E / 'Flight233-20261029'
    assert read(cpu / 'status.json')['passed']
    for key in ('runtime-package-verification', 'player-package-verification'):
        assert read(E / (key + '.json'))['passed']
    assert len(visual['runs']) == 2
    resolutions = set()
    for path in visual['runs']:
        run = read(Path(path) / 'status.json')
        assert run['scope'] == 'fixed-shipping-flight-10-11'
        assert run['passed'] and run['state'] == 'completed' and run['pid'] is None
        assert run['executableSha256'] == visual['executableSha256']
        assert [p['phase'] for p in run['phases']] == [10, 11]
        assert all(p['passed'] and not any(p[k] for k in ('elevated', 'nativeWindows', 'networkEndpoints', 'consentProcesses')) for p in run['phases'])
        resolutions.add(tuple(run['resolution']))
    assert resolutions == {(1920, 1080), (1280, 720)}
    tree = ast.parse((OLD / 'install_shortcuts.py').read_text('utf-8'))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'link')
    ns = {'struct': struct}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), 'existing-link-parser', 'exec'), ns)
    rows = []
    for index, path in enumerate((Path('C:/Users/A/Desktop/逐光：边境航线.lnk'), LAB / '启动逐光 Unreal 候选版.lnk'), 1):
        parsed = ns['link'](path)
        assert not parsed['runAs']
        assert parsed['arguments'] == '-NoEpicPortal -UserDir="C:\\Users\\A\\Documents\\ChatGPT\\游戏\\Starship-Unreal-Lab\\PlayerData\\Standalone"'
        shutil.copy2(path, OUT / f'shortcut-before-{index}.lnk')
        rows.append(dict(path=str(path), sha256=sha(path), **parsed))
    unity = Path('C:/Users/A/Desktop/逐光：边境航线（Unity 备用）.lnk')
    (OUT / 'launch-before.json').write_text(json.dumps(dict(links=rows, unityShortcut=str(unity), unityShortcutSha256=sha(unity)), ensure_ascii=False, indent=2), 'utf-8')
    for key in ('runtime-package-verification', 'player-package-verification'):
        shutil.copy2(E / (key + '.json'), OUT / (key + '.json'))
    stage = (OLD / 'stage_shortcuts.ps1').read_text('utf-8').replace('MAIN215', 'MAIN233')
    (OUT / 'stage_shortcuts.ps1').write_text(stage, 'utf-8')
    installer = (OLD / 'install_shortcuts.py').read_text('utf-8').replace('MAIN215', 'MAIN233')
    replacements = {
        "assert run['scope']=='fixed-shipping-player-21' and [p['phase'] for p in run['phases']]==[21]": "assert run['scope']=='fixed-shipping-flight-10-11' and [p['phase'] for p in run['phases']]==[10,11]",
        "assert read(HERE/'cpu-review.json')['passed'] and read(HERE/'cpu-review.json')['checks']==821": "assert read(Path(visual['cpuRun'])/'flight233-verification.json')['passed']",
        "assert read(HERE/'20261028-161916-7e4a315c/status.json')['passed']": "assert read(Path(visual['cpuRun'])/'status.json')['passed']",
        "read(HERE/'20261028-161916-7e4a315c/build-status.json')": "read(Path(visual['cpuRun'])/'build-status.json')",
    }
    for old, new in replacements.items():
        assert installer.count(old) == 1
        installer = installer.replace(old, new)
    # Recheck both resolutions at application time, before any shortcut writes.
    guard = """
assert len(visual['runs'])==2
assert {tuple(read(Path(p)/'status.json')['resolution']) for p in visual['runs']}=={(1920,1080),(1280,720)}
for path in visual['runs']:
    item=read(Path(path)/'status.json')
    assert item['passed'] and item['state']=='completed' and item['pid'] is None and item['executableSha256']==expected
    assert item['scope']=='fixed-shipping-flight-10-11' and [p['phase'] for p in item['phases']]==[10,11]
    assert all(p['passed'] and not any(p[k] for k in ['elevated','nativeWindows','networkEndpoints','consentProcesses']) for p in item['phases'])
"""
    anchor = 'baseline=read(HERE/\'launch-before.json\');'
    assert installer.count(anchor) == 1
    installer = installer.replace(anchor, guard + '\n' + anchor)
    compile(installer, 'main233-shortcut-installer', 'exec')
    (OUT / 'install_shortcuts.py').write_text(installer, 'utf-8')
    print('MAIN233 two-link proposals prepared; existing links unchanged; nothing launched.')

if __name__ == '__main__':
    main()

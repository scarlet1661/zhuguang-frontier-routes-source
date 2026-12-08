"""Ordinary MAIN637 revision with the corrected stellar freight observer."""
from pathlib import Path
import sys
import subprocess

lab = Path(__file__).resolve().parents[2]
base = lab / 'Automation/Evidence/BridgeFreight639'
normal = base / 'normal'
prior = base.parent / 'BinBridge637/normal'

def prepare():
    from bin_bridge_release import game, check_table, table, previous
    from Workflow import plan
    corrected = game.read(base/'result.json')
    assert corrected['passed'] and corrected['phases']==[0,1,2,3]
    check_table(game.read(table))
    old = game.read(prior/'acceptance-plan.json')
    changed = [k for k,v in old['sourceHashes'].items() if game.digest(plan.SOURCE/k)!=v]
    paths = [game.lab/p for p in old['paths']] + [plan.SOURCE/p for p in changed]
    paths += [Path(__file__), Path(__file__).with_name('bridge_native.py')]
    scope = plan.create(paths,task='MAIN637',publish=True,impacts=['visual','audit'],
        baseline=previous/'normal/static.json',
        scope_review='Preserve bridge mesh and materials. Correct freight audit position and elapsed observations during stellar cruise. Full native and independent process freight evidence required.')
    normal.mkdir(exist_ok=True)
    game.write(normal/'acceptance-plan.json',scope)
    game.write(normal/'capture-plan.json',game.read(prior/'capture-plan.json'))

if __name__=='__main__':
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action=='plan':
        prepare()
    elif action=='native':
        from bridge_native import main as native
        sys.exit(native(base))
    elif action in ('build','flow'):
        sys.path.insert(0,str(lab/'Tools/UI298'))
        import release
        release.DEST = lab / 'Builds/Wayfarer-Playable-637-r1'
        release.OUT = normal
        if action=='build':
            subprocess.run([sys.executable,'-B',__file__,'plan'],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            release.build(637)
        else:
            release.smoke('flow')
    elif action in ('720','1080'):
        from bin_bridge_release import desktop_capture, observe_stop_request
        observe_stop_request()
        desktop_capture.out,desktop_capture.normal=base,normal
        desktop_capture.capture(int(action))
    else:
        raise SystemExit('build | native | flow | 720 | 1080')

"""Publish the same ore-bin bridge after the outer-port contact audit correction."""
import subprocess
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
base = lab / 'Automation/Evidence/BerthContact641'
normal = base / 'normal'
prior = base.parent / 'BridgeFreight639/normal'


def prepare():
    from bin_bridge_release import game, check_table, table, previous
    from Workflow import plan
    check_table(game.read(table))
    old = game.read(prior / 'acceptance-plan.json')
    paths = [lab / p for p in old['paths']]
    paths.extend([Path(__file__), lab / 'Tools/Playable273/verify.py'])
    scope = plan.create(paths, task='MAIN637', publish=True, impacts=['visual', 'audit'],
                        surfaces=3, baseline=previous/'normal/static.json',
                        scope_review='Review berth exterior, onboard flight and cargo operations. '
                        'Measure the single pad separately from the full environment envelope. '
                        'Keep all four originals from the required ordinary freight regression.')
    normal.mkdir(parents=True, exist_ok=True)
    game.write(normal/'acceptance-plan.json', scope)
    captures = game.read(prior/'capture-plan.json')
    captures.extend(dict(height=1080, state=f'phase-{phase}') for phase in range(4))
    game.write(normal/'capture-plan.json', captures)


if __name__ == '__main__':
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    action = sys.argv[1]
    if action == 'plan':
        prepare()
    elif action == 'native':
        from bridge_native import main
        sys.exit(main(base))
    elif action in ('720', '1080'):
        from bin_bridge_release import desktop_capture, observe_stop_request
        observe_stop_request()
        desktop_capture.out, desktop_capture.normal = base, normal
        desktop_capture.capture(int(action))
    elif action in ('build', 'flow', 'install'):
        sys.path.insert(0, str(lab/'Tools/UI298'))
        import release
        release.DEST = lab/'Builds/Wayfarer-Playable-637-r3'
        release.OUT = normal
        if action == 'build':
            subprocess.run([sys.executable, '-B', __file__, 'plan'], check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            release.build(637)
        elif action == 'flow':
            release.smoke('flow')
        else:
            client = release.playable
            assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
            client.OUT, client.DEST, client.paths = normal, release.DEST, release.paths
            client.OLD = base.parent/'Mouth624/normal/installed.json'
            client.install(624,637)
    else:
        raise SystemExit('plan | build | native | flow | 720 | 1080 | install')

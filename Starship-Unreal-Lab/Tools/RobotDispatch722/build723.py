"""Build the scoped MAIN723 Shipping program against the frozen MAIN722 assets."""
from dispatch import build, game, lab, observe_stop_request, out, reserve
from Workflow import acceptance, plan as planning


def main():
    observe_stop_request()
    normal = out.parent / 'RobotDispatch723/normal-r1'
    normal.mkdir(parents=True, exist_ok=True)
    if not (normal / 'acceptance-plan.json').exists():
        previous = out/'normal'
        original = game.read(previous/'acceptance-plan.json')
        refreshed = planning.create([planning.SOURCE/'WayfarerRuntime/Private/WayfarerEngineerPawn.cpp'],
                                    task='MAIN723', publish=True, baseline=previous/'static.json', surfaces=2,
                                    baseline_sources=original['options']['baseline_sources'],
                                    scope_review='First dispatch search validates support only on the search frontier and caches directed edge clearance. Verify ordinary arrival, cross-process freight and native regression; use unchanged MAIN722 cooked assets.')
        game.write(normal / 'acceptance-plan.json', refreshed)
        captures = [dict(height=h,state=s) for h in (720,1080) for s in ('standby','at-console')]
        captures.extend(dict(height=1080,state=f'phase-{i}') for i in range(4))
        game.write(normal / 'capture-plan.json', captures)
    plan, _ = acceptance.validate_plan(normal, 723)
    acceptance.freeze(normal, 723)
    folder = normal.parent / 'shipping-build-r1'
    if not (folder / 'build.json').is_file():
        pins = {key: lab / path for key, path in plan['options']['baseline_sources'].items()}
        with reserve('build'):
            build(folder, 722, isolated_sources=pins)
    result = game.read(folder / 'build.json')
    assert result['sourceHashes'] == plan['sourceHashes'] and result['hostRestored']
    assert result['ordinarySources'] and game.digest(folder / result['binary']) == result['sha256']
    print(folder / 'build.json')


if __name__ == '__main__':
    main()

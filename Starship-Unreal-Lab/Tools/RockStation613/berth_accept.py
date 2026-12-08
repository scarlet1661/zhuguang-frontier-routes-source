"""Combine independent native, actual voyage, and reviewed image evidence for the bridge."""
from pathlib import Path
import subprocess
import sys
import bin_bridge_release as bridge
from berth_release import lab, base, normal

read, write, digest = bridge.read, bridge.write, bridge.digest


def evidence():
    plan = read(normal/'acceptance-plan.json')
    flow = read(normal/'flow.json')
    assert flow['passed'] and flow['phases'] == [0, 1, 2, 3]
    location = Path(flow['output'])
    phases = [read(location/f'phase-{i}.json') for i in range(4)]
    for i, phase in enumerate(phases):
        assert phase['phase'] == i and phase['actualPackagedClient'] and phase['passed']
        assert all(item['pass'] for item in phase['checks'])
    checks = [{row['name'] for row in phase['checks']} for phase in phases]
    assert 'real client locked save blocks departure without altering campaign' in checks[0]
    assert 'real client retries checkpoint after storage unlock' in checks[0]
    for rows in checks[1:]:
        assert 'new process restored exact committed cargo, balance, upgrades and voyage' in rows
    assert 'leaving helm retains automatic navigation' in checks[1]
    movement = phases[1]['presentationMetrics']
    assert movement['stellarMetresMoved'] > 0 and movement['stellarElapsedAfter'] > movement['stellarElapsedBefore']
    assert 'fault remains after full process restart' in checks[2]
    assert 'physical terminal repair survives packaged resource bindings' in checks[2]
    assert 'repair stays complete after full process restart' in checks[3] and phases[3]['stage']=='settled'
    flow_receipt = normal/'checked-flow.json'
    write(flow_receipt, dict(flow, transactionRecovery=True, crossProcessFreight=True,
          phaseHashes=[digest(location/f'phase-{i}.json') for i in range(4)]))

    checks_by_name = {}
    def use(name, path, flag):
        checks_by_name[name] = dict(receipt=str(path), sha256=digest(path), assertions=['/'+flag])
    use('transaction-recovery', flow_receipt, 'transactionRecovery')
    use('cross-process-freight', flow_receipt, 'crossProcessFreight')
    frames = []
    def image(height, state, path, receipt):
        frames.append(dict(height=height, state=state, path=str(path), sha256=digest(path), sourceReceipt=str(receipt)))
    for i in range(4):
        image(1080, f'phase-{i}', location/f'phase-{i}.png', flow_receipt)
    for h in (720,1080):
        folder = base/f'terminal/shipping/{h}'
        route = read(folder/'phase-108.json')['presentationMetrics']
        bridge.desktop_capture.metrics(route)
        assert route['bridgeAtBerth'] and route['rimAtBerth'] and route['wallAtBerth']
        prior = read(bridge.previous/f'terminal/shipping/{h}/phase-108.json')['presentationMetrics']
        client = normal/f'client{h}.json'
        for old, new in zip(prior['samples'],route['samples'],strict=True):
            bridge.same_view(old,new)
            file = new['file']
            assert read(folder/'originals.json')[file] == digest(folder/file)
            image(h,Path(file).stem,folder/file,client)
        use(f'affected-client-{h}',client,'returnedToHub')
    use('flight-handoff',normal/'client720.json','manualAndResume')
    use('normal-entry',normal/'client720.json','normalEntry')
    native = max((base/'native').glob('*/result.json'),key=lambda p:p.parent.name)
    result = read(native)
    assert result['passed'] and result['exitCode']==0
    assert result['reportSHA']==digest(native.parent/'client-integration.json')
    use('full-native',native,'passed')
    packed = read(normal/'packaged-world/review.json')
    assembled = read(Path(packed['actual']['path']))
    assert packed['passed'] and assembled==read(bridge.table)
    mesh = bridge.mesh_info
    assert mesh == read(bridge.candidate/'create.json')
    assert mesh['counts'] == [60,312,48] and mesh['collisionTriangles'] is False and mesh['simpleColliders'] == 0
    assert digest(bridge.asset) == read(bridge.candidate/'release-input.json')['meshSHA']
    bridge.check_table(assembled)
    assembled['pieces'][-1]['locationUeCm'][0]+=100
    try: bridge.check_table(assembled)
    except AssertionError: pass
    else: raise AssertionError('Misplaced bridge accepted')
    write(normal/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],rejectsMisplacedBridge=True))
    write(normal/'workflow-tests.json',dict(passed=True,inputHashes=plan['inputs'],singleBridgeInCook=True))
    use('audit-negative',normal/'audit-negative.json','rejectsMisplacedBridge')
    use('workflow-tests',normal/'workflow-tests.json','singleBridgeInCook')
    return frames, checks_by_name


def approve():
    frames, checks = evidence()
    judgement=read(base/'visual-decision.json')
    assert judgement['accepted'] and judgement['images']=={r['path']:r['sha256'] for r in frames}
    review=normal/'visual-review.json'
    write(review,dict(passed=True,sha256=read(normal/'plan.json')['normalExecutableSHA'],images=frames,judgement=judgement['judgement']))
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(review)))
    write(normal/'acceptance-verified.json',bridge.acceptance.verify(normal,637))


if __name__=='__main__':
    if sys.argv[1]=='index':
        write(base/'review-images.json',evidence()[0])
    elif sys.argv[1]=='approve':
        approve()
    elif sys.argv[1]=='install':
        bridge.acceptance.verify(normal,637)
        bridge.normal,bridge.out=normal,base
        def program(action):
            assert action=='install'
            subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('berth_release.py')),action],
                           check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        bridge.program=program
        bridge.install()
    else:
        raise SystemExit('index | approve | install')

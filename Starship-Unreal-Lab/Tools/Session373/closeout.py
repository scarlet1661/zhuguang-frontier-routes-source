"""Index reviewed evidence without copying author or gameplay images."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from capture import LAB, OUT, EXE, SHOTS, read, sha, write, sources, accepted


def closeout():
    resource = read(OUT/'resources.json')
    browser = read(OUT/'browser/r11-shots.json')
    visual = read(OUT/'visual-review.json')
    build = read(OUT/'shipping/build.json')
    assert resource['passed'] and browser['passed'] and browser['pageErrors'] == []
    assert build['testOnly'] and build['hostRestored'] and not build['installed']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in build['productionSources'].items()} == sources()
    binary = OUT/'shipping'/EXE.name
    digest = sha(binary)
    assert digest == build['sha']
    assert visual['testClientSHA'] == digest and visual['allReviewed']
    reviews = {r['path']:r for r in visual['images']}
    images = []
    process_checks = 0
    for height in (720,1080):
        directory = OUT/f'shipping/{height}'
        assert accepted(directory,digest,height)
        for phase in SHOTS:
            report_path = directory/f'phase-{phase}.json'
            report = read(report_path)
            process_checks += len(report['checks'])
            for sample in report['presentationMetrics']['samples']:
                path = directory/sample['file']
                review = reviews[str(path)]
                assert sha(path) == review['sha256']
                images.append(dict(path=str(path),sha256=sha(path),height=height,phase=phase,
                    phaseReport=str(report_path),phaseReportSha256=sha(report_path),
                    state=sample['state'],ui=sample['ui'],firstScreen=sample['firstScreen'],
                    cargo={k:sample[k] for k in ('bayUnits','pendingUnits','received','busy','finalReturn','onBoard')},
                    ledger=sample['ledger'],instrument0=sample['instrument0'],message=sample['message'],
                    reviewed=True,reusable=review['reusable'],notes=review['notes']))
    assert len(images) == len(reviews) == 22
    mapping = {
        't-crew-arrive':'mine-arrived.png',
        't-crew-fail':'mine-delivery-failed.png',
        't-crew-unload':'mine-unloading.png',
        'BR-001 receipt':'mine-BR001-receipt.png',
        'historical settled first screen':'mine-settled-reopen-first.png',
    }
    write(OUT/'originals-for-claude.json',dict(task='MAIN373',testOnly=True,actualShipping=True,
        testClientSHA=digest,baseVersion=372,productionSourceFiles=len(sources()),
        scope='真实Shipping测试宿主；相同正式代码与MAIN372资源，只有审计入口不同。观察者定位、固定步长推进与定格取图，不是人工整趟游玩。',
        seed=read(OUT/'seed-source.json'),images=images,mapping=mapping,
        rules=['路径+SHA引用原图，不改数字或像素。','历史派人后接手档839→2456；不能冒充919 CR局部维修档或2536 CR自修分支。',
            '22张均需按reusable和notes判断；画面缺陷不得由作者涂改。','MAIN372接手/完工失败等原图仍沿其独立索引复用。']))
    write(OUT/'native-values-for-claude.json',dict(task='MAIN373',beforeCredits=839,afterCredits=2456,
        contract='BR-001',port='mine_surface',units=8,freightNet=1617,maintenance=91,crewCost=80,realized=1446,
        duplicatePayment=False,writeFailureChangesState=False,processReopenExact=True,
        warning='派人后玩家接手分支；不与919 CR局部测试档或自修2536 CR分支混合。'))
    receipt = LAB/'Docs/ArtContracts/ART-UI-11-session-main373-review.json'
    write(receipt,dict(task='MAIN373',status='resource-accepted-and-historical-delivery-captured',
        package=resource['package'],packageSha256sums=resource['sha256sums'],
        resourceAcceptance=dict(files=resource['files'],referenceAliases=len(resource['images']),
            uniqueImages=resource['uniqueImages'],newNativeMappings=11,browserChecks=browser['checks'],
            authorWritingBuildersRun=False),
        runtimeAcceptance=dict(actualShipping=True,testOnly=True,testClientSHA=digest,baseVersion=372,
            processChecks=process_checks,processes=4,images=len(images),resolutions=[720,1080],
            manualFullVoyagePlayed=False,observerPositioning=True,fixedStepSimulation=True),
        blockingAuthorRepairs=[],authorFrozenPackagesChanged=False,personalSaveAccessed=False,unityChanged=False,
        productionCodeChanged=False,desktopVersion=372,testBinaryInstalled=False,
        allowedNext='NEED-01：合并MAIN372与MAIN373匹配状态的原图一次收口；随后继续OPT-01诊断台材质三机位小样，不扩展教学。',
        evidence=[str(OUT/n) for n in ('resources.json','browser/r11-shots.json','visual-review.json',
            'originals-for-claude.json','native-values-for-claude.json','pending-captures.json','cleanup.json')]))
    sys.path.insert(0,str(LAB/'Tools/Workflow'))
    import handoff
    handoff.record(Path(resource['package']),resource['sha256sums'],receipt=receipt)
    print(json.dumps(dict(receipt=str(receipt),images=len(images),processChecks=process_checks),ensure_ascii=False))


if __name__ == '__main__':
    closeout()

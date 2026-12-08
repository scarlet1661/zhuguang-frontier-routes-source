"""Record inspected P16 originals, scoped acceptance, and desktop identity."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Detail509'
O = E / 'normal-r2'
sys.path.insert(0, str(L / 'Tools'))
from Session370.capture import read, write, sha
from Workflow import acceptance


def review():
    note = read(E / 'ordinary-visual-observations.json')
    identity = read(O / 'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256'] == identity
    images = []
    for height in (720, 1080):
        receipt = O / f'client{height}.json'
        r = read(receipt)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256'] == identity
        out = Path(r['output'])
        a = read(out / 'phase-108.json')
        m = a['presentationMetrics']
        assert a['passed'] and m['normalEntry'] and m['installedAssets'] and m['meshesRestored']
        assert m['comparisonOnly'] and len(m['samples']) == 4
        assert all(x['state'] == m['samples'][0]['state'] for x in m['samples'])
        for state in ('aisle-before', 'aisle-after', 'service-before', 'service-after'):
            p = out / (state + '.png')
            assert note['images'][str(p)] == sha(p)
            images.append(dict(height=height, state=state, path=str(p), sha256=sha(p), sourceReceipt=str(receipt)))
    assert len(images) == len(note['images']) == 8
    write(O / 'visual-review.json', dict(note, images=images))
    checks = {}
    for name, kind in read(O / 'acceptance-plan.json')['requiredChecks'].items():
        p = O / (f'client{1080 if name.endswith("1080") else 720}.json' if kind == 'client'
                 else 'workflow-tests.json' if name == 'workflow-tests'
                 else 'audit-negative.json' if name == 'audit-negative' else 'cpu.json')
        assertions = ['/passed']
        if kind == 'client':
            assertions.append('/normalEntry')
        if name == 'focused-native':
            assertions += ['/nativeImportedAndReopened', '/protectedFaces', '/unionContained']
        checks[name] = dict(receipt=str(p), sha256=sha(p), assertions=assertions)
    write(O / 'acceptance.json', dict(planSHA256=sha(O / 'acceptance-plan.json'), checks=checks,
                                    visualReview=str(O / 'visual-review.json')))
    write(O / 'acceptance-verified.json', acceptance.verify(O, 510))
    write(E / 'originals-for-claude.json', dict(task='MAIN510', ordinaryClient=True,
        sha256=identity, images=images, syntheticSave=True, fixedCamera=True,
        baselineMeshSwaps=True, candidateMeshesRestored=True, manualWalkTest=False,
        scope='Two normal-view before/after pairs per resolution; existing lighting, material and camera held constant.'))
    print('P16: eight inspected ordinary originals and scoped release accepted.')


def desktop():
    prior = L / 'Automation/Evidence/Haul507/desktop-installation.json'
    r = read(prior)
    assert read(O / 'installed.json')['installed']
    identity = read(O / 'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable'])) == identity
    assert all(sha(Path(x['path'])) == x['sha256'] for x in r['links'])
    r.update(version=510, executableSha256=identity, programReceipt=str(O / 'installed.json'),
             priorReceipt=str(prior), programUpdated=True, shortcutChanged=False, personalSaveAccessed=False)
    write(E / 'desktop-installation.json', r)
    print('Desktop MAIN510 program identity verified; original shortcuts and save parameters unchanged.')


def closeout():
    from Workflow.shared_markdown import replace_section
    assert read(O/'acceptance-verified.json')['passed'] and read(E/'desktop-installation.json')['programUpdated']
    note=read(E/'ordinary-visual-observations.json')
    assert note['passed'] and note['benefitAtNormalDistance']
    paths=[E/'candidate-guards.json',E/'union-review.json',E/'native-r1/assets.json',
           O/'acceptance-verified.json',E/'originals-for-claude.json',E/'desktop-installation.json']
    result=dict(task='MAIN510',authorTask='MAIN509',package='candidate-p16-coldchain-detail',
        packageSHA256SUMS='2e8360fb6e9de3986199321a60ad4acba11aebba57b0618eed0c457def4379e1',
        installed=True,unrealVerified=True,gpuVerified=True,authorPackageFlagsUnchanged=True,
        trianglesLOD0=dict(SM_C03_Cooling_A=572,SM_C03_Cooling_B=572,SM_C03_Interior=5178),netTriangles=2792,
        cabinetsLOD1=dict(source='Inspection472 installed P8',triangles=24,screenSize=0.12),
        baselineVolumes='56 flagged triangles lie in the union of original cabinet/panel solids; exact polygon subtraction uncovered area zero.',
        interfaceEvidence='Protected original surfaces and interfaces unchanged; 48 finite screen/contact sightline samples per cabinet. No claim of exhaustive motion simulation.',
        observations=note['findings'],ordinaryScope='Two fixed-camera before/after pairs at 720p and 1080p; synthetic save, same ordinary binary, baseline mesh swaps restored. Not a manual walkthrough.',
        personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,osInput=False,nativeWindows=0,
        nextContract=str(L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-detail-main510.json'),
        authorBlockingRepairs=[],evidence={str(p):sha(p) for p in paths})
    cleanup=[]
    for revision in ('normal','normal-r1'):
        p=E/f'cleanup-{revision}.json'
        if p.exists():
            r=read(p);assert r['completed'];cleanup.append(r)
    result['cleanup']=dict(bytesFreed=sum(r['bytes'] for r in cleanup),filesRemoved=sum(len(r['files']) for r in cleanup),
        scope='Only same-SHA duplicate packaging-host backup files with a retained counterpart; unique rollback and evidence retained.')
    write(E/'review.json',result)
    write(L/'Docs/ArtContracts/ART-SHIP-C03-coldchain-detail-main510-review.json',result)
    block='''## MAIN510 · 雪鸮冷链作业区精修已发布；驾驶舱结构阶段制作中（Codex，2026-11-14）

P16 candidate-p16-coldchain-detail（2e8360fb…，作者a23c6fa3）已通过只读身份、保护面/槽位/预算、联合实体复核、隔离原生导入与重开及普通客户端两档前后对照，安装到桌面MAIN510。三件LOD0为572/572/5178，净增2792；柜体LOD1复用已装P8的24面，阈值0.12。无新材质、灯光或碰撞。两柜跨单盒的56面全部位于原柜体/面板联合实体内，未新增通道或货位侵入；每柜48条有限屏面/接触视线样本通过，不冒称全机构连续实测。

Detail509/originals-for-claude.json给出两个机位×720/1080的8张同版普通客户端原图及SHA。固定相机、独立合成档、相同灯光材质，临时换旧网格作对照后恢复；不是手动通行验收。正常视距可辨新增格栅、面板层次、底座与货位框接合；具体观察见review.json。首次封包漏带旧对照网格，未出图即失败；r1仅补3个旧资源依赖，源码不变，原生检查复用，失败记录保留。桌面快捷方式与原存档参数不变，未读取个人PlayerData，Unity及作者包不动；编辑器模块仍MAIN507，工作区新资产和绑定已接入。不重复货运/交易/维修回归。

给Claude：P16无作者阻断返修，不重渲、不重包。继续ART-SHIP-C03-cockpit-detail-main510.json的完整P17驾驶舱阶段：台壳、三屏后支撑、座椅基座/靠背；三屏盒18面和其它Interior/P16冷链保护。净增≤3000，复用P8，最多两组720前后图/两次尝试，交source-p17-cockpit-detail与candidate-p17-cockpit-detail。备用同包只做主船壳/双喷口下一批边界表，不建网格。本目标四批已有第一批完成，待P17交付继续；不扩其它船站或新玩法。原图索引与工程回执均在Detail509。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(p,'## MAIN510 · P16已交，隔离验收；','## MAIN509 ·',block)
    replace_section(L/'Docs/美术资源与优化清单.md','MAIN509：','MAIN508：',
        'MAIN510：雪鸮四批精修第一批P16冷链作业区已安装桌面，净增2792面，原生与普通720/1080两机位前后对照通过。Claude按cockpit-detail-main510继续完整驾驶舱P17（净增≤3000），备用同包主壳/双喷口范围设计。旧件/P8/屏面/存档/Unity/冻结包保护；不重开已通过项、不重跑旧玩法。第三、四批仍待后续候选，总净增预算30000。证据Detail509/review.json和originals-for-claude.json。\n\n')
    print('MAIN510 acceptance, author receipt and current project records updated.')


if __name__ == '__main__':
    {'review': review, 'desktop': desktop, 'closeout': closeout}[sys.argv[1]]()

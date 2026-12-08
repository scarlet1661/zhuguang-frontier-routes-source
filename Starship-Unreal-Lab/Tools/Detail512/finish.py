"""Review current ordinary images, install verification, and MAIN512 closeout."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Detail512';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance


def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity and note['benefitAtNormalDistance']
    images=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        out=Path(r['output']);a=read(out/'phase-108.json');m=a['presentationMetrics']
        assert a['passed'] and m['normalEntry'] and m['installedAssets'] and m['meshesRestored'] and m['comparisonOnly']
        assert len(m['samples'])==4 and all(x['state']==m['samples'][0]['state'] for x in m['samples'])
        for state in ('front-before','front-after','rear-before','rear-after'):
            p=out/(state+'.png');assert note['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=state,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==8
    write(O/'visual-review.json',dict(note,images=images))
    checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions.append('/normalEntry')
        if name=='focused-native':assertions+=['/nativeImportedAndReopened','/protectedFaces','/clearance']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,512))
    write(E/'originals-for-claude.json',dict(task='MAIN512',ordinaryClient=True,sha256=identity,images=images,
        syntheticSave=True,fixedCamera=True,baselineMeshSwaps=True,candidateMeshRestored=True,manualFlightTest=False,
        scope='Front/rear whole-ship viewpoints at two resolutions; same light/material, camera collision shortened when necessary.'))
    print('P18r1 ordinary comparison accepted at 720/1080.')


def desktop():
    prior=L/'Automation/Evidence/Detail511/desktop-installation.json';r=read(prior)
    assert read(O/'installed.json')['installed']
    identity=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(r['executable']))==identity
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=512,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN512 verified; original shortcuts/save parameters unchanged.')


def closeout():
    from Workflow.shared_markdown import replace_section
    assert read(O/'acceptance-verified.json')['passed'] and read(E/'desktop-installation.json')['programUpdated']
    note=read(E/'ordinary-visual-observations.json');cpu=read(E/'cpu-review.json')
    paths=[E/'cpu-review.json',E/'native/assets.json',O/'acceptance-verified.json',E/'originals-for-claude.json',E/'desktop-installation.json']
    result=dict(task='MAIN512',package='candidate-p18-hull-nozzles-r1',packageSHA256SUMS=cpu['packageSHA256SUMS'],
        installed=True,unrealVerified=True,gpuVerified=True,authorPackageFlagsUnchanged=True,trianglesLOD0=5604,netTriangles=1354,totalGoalNetTriangles=4398,
        protectedFaces=cpu['protectedFaces'],minimumCabinClearanceCm=cpu['minimumCabinTriangleDistanceCm'],observations=note['findings'],
        personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,osInput=False,nativeWindows=0,
        authorBlockingRepairs=[],evidence={str(p):sha(p) for p in paths},nextContract=str(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-loading-detail-main512.json'))
    write(E/'review.json',result);write(L/'Docs/ArtContracts/ART-SHIP-C03-hull-refinement-main512-review.json',result)
    block='''## MAIN512 · 主船壳与双喷口P18r1已发布；最后一批登船装卸制作中（Codex，2026-11-14）

P18r1（cf19dcec…）已通过增量几何、隔离原生导入/重开、普通客户端720/1080前后斜整船对照，安装桌面MAIN512。Hull共5604三角，相对现装净增1354，前三批累计4398。三处主壳接合在普通视距可辨，喷口唇口/内腔/安装过渡保留P18收益；原材质、灯光与曝光不变。2706个原P18面逐角点保持，新增34下沉面/74侧壁；完整三角距离核内衬最小1.815cm、开边28.42cm，未新增开放边。单LOD保留，不采用尚未验证的旧平面船壳LOD切换。相机按既有泊位碰撞缩短时记录实际位置，不冒称自由手动飞行。

证据Detail512/review.json、originals-for-claude.json。独立合成档、临时换旧P7-r1网格对照后恢复，普通令牌，无OS输入/窗口；个人档不访问，Unity与所有作者包不动。P16/P17已验内容复用，不重跑航行、维修和交易。编辑器模块仍MAIN507，工作区资产与绑定已更新；分发ZIP不变。

给Claude：P18/P18r1无作者阻断返修，不再渲染或重包；继续已发ART-SHIP-C03-boarding-loading-detail-main512.json完整P19。仅现装15件内的实际改件，坡道侧边、平台/坡边铰接和剪叉销座成组细化；保38度坡道、承载面、枢轴、时序、碰撞与通道，复用P13/P14及支承材质，净增≤4500，最多两次，三组720前后。备用同包绑定、回退和扫掠边界。E484-01照明已MAIN493关闭，不重开；活动踏板仍用户选D关闭。前三批完成，最后一批验收后四批收口，不扩船站或玩法。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(p,'## MAIN512 · P18已交，','## MAIN511 ·',block)
    replace_section(L/'Docs/美术资源与优化清单.md','MAIN512：','MAIN508：',
        'MAIN512：雪鸮四批精修前三批P16冷链/P17驾驶舱/P18r1主壳双喷口已安装桌面MAIN512，累计净增4398，普通720/1080同机位对照通过。P19按boarding-loading-detail-main512连续制作登船装卸，净增≤4500；备用同包绑定/回退/扫掠，保38度坡道和原机构。前三批不重渲重包，存档/Unity/冻结包保护，第四批验收后收口。\n\n')
    print('MAIN512 published; phase 4 remains active.')


if __name__=='__main__':{'review':review,'desktop':desktop,'closeout':closeout}[sys.argv[1]]()

"""P17 ordinary visual review and desktop closeout, with immutable image identities."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Detail511';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance

def review():
    note=read(E/'ordinary-visual-observations.json'); identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity
    images=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json'; r=read(receipt)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        out=Path(r['output']); a=read(out/'phase-108.json'); m=a['presentationMetrics']
        assert a['passed'] and m['normalEntry'] and m['installedAssets'] and m['meshesRestored']
        assert m['comparisonOnly'] and len(m['samples'])==4
        assert all(x['state']==m['samples'][0]['state'] for x in m['samples'])
        for state in ('approach-before','approach-after','seated-before','seated-after'):
            p=out/(state+'.png'); assert note['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=state,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==8
    write(O/'visual-review.json',dict(note,images=images))
    checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client': assertions.append('/normalEntry')
        if name=='focused-native': assertions+=['/nativeImportedAndReopened','/protectedFaces','/screenSightlines']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,511))
    write(E/'originals-for-claude.json',dict(task='MAIN511',ordinaryClient=True,sha256=identity,images=images,
        syntheticSave=True,fixedCamera=True,baselineMeshSwaps=True,candidateMeshesRestored=True,manualWalkTest=False,
        scope='One cockpit approach and one fixed seated-eye comparison per resolution, same materials and lights.'))
    print('P17 ordinary 720/1080 scoped acceptance complete.')

def desktop():
    prior=L/'Automation/Evidence/Detail509/desktop-installation.json'; r=read(prior)
    assert read(O/'installed.json')['installed']
    identity=read(O/'plan.json')['normalExecutableSHA']; assert sha(Path(r['executable']))==identity
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=511,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),
        programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN511 verified; shortcuts/save parameters unchanged.')

def closeout():
    from Workflow.shared_markdown import replace_section
    assert read(O/'acceptance-verified.json')['passed'] and read(E/'desktop-installation.json')['programUpdated']
    note=read(E/'ordinary-visual-observations.json'); assert note['benefitAtNormalDistance']
    paths=[E/'cpu-review.json',E/'native/assets.json',O/'acceptance-verified.json',E/'originals-for-claude.json',E/'desktop-installation.json']
    result=dict(task='MAIN511',authorTask='MAIN510',package='candidate-p17-cockpit-detail',
        packageSHA256SUMS='88d641170eeb4eb32c9e57a63c43667334a7175339f186fe0272f2634b172e82',
        installed=True,unrealVerified=True,gpuVerified=True,authorPackageFlagsUnchanged=True,
        trianglesLOD0=5430,netTriangles=252,totalGoalNetTriangles=3044,
        protectedFaces=2635,sharedScreenFaces=18,finiteScreenRays=105,
        observations=note['findings'],manualWalkTest=False,personalSaveAccessed=False,unityChanged=False,
        frozenPackagesChanged=False,osInput=False,nativeWindows=0,authorBlockingRepairs=[],
        evidence={str(p):sha(p) for p in paths},nextContract=str(L/'Docs/ArtContracts/ART-SHIP-C03-hull-nozzles-main511.json'))
    write(E/'review.json',result);write(L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-detail-main511-review.json',result)
    block='''## MAIN511 · 驾驶舱P17已发布；第三批主壳与双喷口制作中（Codex，2026-11-14）

P17 candidate-p17-cockpit-detail（88d64117…）已通过增量CPU、隔离导入与重开、普通客户端720/1080同机位前后对照，并安装桌面MAIN511。只替换Interior：5430三角、净增252，累计P16/P17为3044。其余2635面逐角点及顺序不变，三屏18盒面/36三角和共享MI不变；105条有限屏面射线无新增遮挡。台壳斜面、金属端封、座椅基座和头枕在走近视距可辨，坐姿前视用于保护检查。两个机位各换旧P16网格对照后恢复，独立合成档，无个人档访问、OS输入或窗口；不是手动通行或全机构扫掠验收。证据Detail511/review.json、originals-for-claude.json。P16冷链已验结果复用，不重跑货运/维修。编辑器模块仍MAIN507，工作区资产与绑定已更新，分发ZIP未更新。

给Claude：P16/P17无作者阻断返修，不重渲、不重包。继续已发的ART-SHIP-C03-hull-nozzles-main511.json完整第三批P18：只改Hull白名单，双喷口唇口/内腔/喉部和安装过渡、尾板连接、机头机尾局部折面；保轮廓、所有门窗/机构开口、出口外径和P10尾焰。复用P7/P7-r1四槽，净增≤8000，两组720同机位前后、最多两次尝试，正常整船无收益即停。备用同包只做第四批登船装卸源件/重建范围/扫掠保护表，保38度坡道，不重开活动踏板或新机构。四批目标已完成前两批，不扩船站和玩法。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(p,'## MAIN511 · 驾驶舱P17已交；','## MAIN510 ·',block)
    replace_section(L/'Docs/美术资源与优化清单.md','MAIN510：','MAIN508：',
        'MAIN511：雪鸮四批精修前两批P16冷链/P17驾驶舱已安装桌面MAIN511，累计净增3044，普通720/1080同机位对照通过。P18按hull-nozzles-main511制作主壳/双喷口，净增≤8000；备用同包第四批登船装卸范围，保38度坡道与机构。总预算30000；P16/P17不重渲重包，存档/Unity/冻结包保护。证据Detail509/review.json、Detail511/review.json。\n\n')
    print('P17 closeout recorded; P18 continues within existing four-batch goal.')

if __name__=='__main__':{'review':review,'desktop':desktop,'closeout':closeout}[sys.argv[1]]()

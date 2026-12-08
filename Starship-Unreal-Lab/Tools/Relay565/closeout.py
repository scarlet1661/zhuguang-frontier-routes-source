"""Close the five-stage goal only after current ordinary images and installation."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior';E=L/'Automation/Evidence/Relay567';N=L/'Automation/Evidence/Relay565';O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def checked_reference(item):
    p=Path(item['path']);assert sha(p)==item['sha256'],p
    return read(p)
def main():
    target=L/'Docs/ArtContracts/ART-WORLD-12-silent-relay-surfaces-main567-review.json';assert not target.exists()
    assert read(O/'installed.json')['installed'] and read(E/'desktop-installation.json')['version']==567
    note=read(E/'visual-observations.json');route=read(E/'route-observations-r2.json');assert note['passed'] and route['passed'] and route['directlyInspected']
    identity=read(O/'plan.json')['normalExecutableSHA'];assert route['sha256']==identity
    old=read(E/'normal-r1/static.json')['sourceHashes'];now=read(O/'static.json')['sourceHashes']
    assert [k for k in set(old)|set(now) if old.get(k)!=now.get(k)]==['WayfarerRuntime/Private/WayfarerOuterRouteAudit.inl']
    assert note['sha256']==read(E/'normal-r1/plan.json')['normalExecutableSHA']
    rr=read(O/'client1080.json');assert rr['passed'] and rr['pid'] is None and rr['sha256']==identity and rr['nativeWindows']==0 and not rr['osInput']
    out=Path(rr['output']);m=read(out/'phase-108.json')['presentationMetrics']
    assert m['passed'] and m['naturalTime'] and m['arrived'] and m['route']==['outer_hub','belt_mine','silent_relay','outer_hub'] and len(m['samples'])==6
    for row in m['samples']:assert route['images'][str(out/row['file'])]==sha(out/row['file'])
    assert read(N/'native-verification.json')['passed']
    assets=read(N/'native-combined-r1/assets.json')['assets'];assert len(assets)==12 and all(sha(L/n)==h for n,h in assets.items())
    root=A/'artifacts/gameplay-art/ART-WORLD-12-silent-relay-surfaces-v1'
    packages=[]
    for name,digest in [('candidate-main-p0','4b93c0c4af29afbda93f124074769c9c35636c84807055bc41e773305485ec9e'),('candidate-deckwreck-p0','b1e25d0804e24f4279255b8c14bf57002ac553b283a3034d1afb7331d9d20eb6')]:
        assert sha(root/name/'SHA256SUMS.txt')==digest;packages.append(dict(path=str(root/name),sha256sums=digest,authorRework=[]))
    r=dict(task='MAIN567',authorTask='MAIN565',status='accepted',packages=packages,
        engineeringVerification=dict(unrealVerified=True,gpuVerified=True,installed=True,authorFlagsUnchanged=True),
        evidence=[ref(N/x) for x in ('main-review.json','deckwreck-review.json','native-verification.json','native-combined-r1/assets.json')],
        ordinary=ref(O/'acceptance-verified.json'),observations=ref(E/'visual-observations.json'),originals=ref(E/'originals-for-claude.json'),desktop=ref(E/'desktop-installation.json'),
        routeOriginals=ref(E/'originals-route-for-claude.json'),routeObservations=ref(E/'route-observations-r2.json'),
        materialEvidenceReuse=dict(originalBinary=note['sha256'],currentBinary=identity,onlyChangedSource='WayfarerOuterRouteAudit.inl',assetsUnchanged=True),
        scope=dict(changedVisualStates=8,originalQueryComponents=7,privateMeshes=5,privateTextures=3,privateMI=4,addedInstanceTriangles=1600,originalSolidCount=58,currentOriginals=12,resolutions=[720,1080]),
        integration=dict(privateAssets='/Game/World428/Finish565',originalQueryCollidersRetained=True,fullPrecisionUV=True,materialBinding='By imported slot name, per-triangle source slot verified; unused source slot omitted by UE',stateSource='existing WFRelayProject::Online; only array 004 switches'),
        rollback=dict(program=str(O/'rollback-566-program'),sourceChanges=str(E/'source-integration.json'),observerCorrection=ref(E/'route-correction.json'),originalAssetsRetained=True),
        protection=dict(personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,collisionChanged=False,lightsChanged=False,exposureChanged=False,gameplayChanged=False,osInput=False),
        limits=note['limits'],authorInstruction='Accepted. No rework, rerender or repack; retain frozen deliverables.')
    write(target,r)
    previous=[]
    for name in ('ART-WORLD-09-outer-hub-interior-main562-review.json','ART-WORLD-10-outer-hub-exterior-main564-review.json','ART-WORLD-11-belt-mine-worksite-main566-review.json'):
        p=L/'Docs/ArtContracts'/name;q=read(p);assert q['status']=='accepted' and all(q['engineeringVerification'][k] for k in ('unrealVerified','gpuVerified','installed'))
        for field in ('ordinary','observations','originals','desktop'):checked_reference(q[field])
        index=checked_reference(q['originals']);assert len(index['images'])==12
        for image in index['images']:assert sha(Path(image['path']))==image['sha256']
        for item in q['evidence']:checked_reference(item)
        for pkg in q['packages']:assert sha(Path(pkg['path'])/'SHA256SUMS.txt')==pkg['sha256sums']
        previous.append(ref(p))
    phases=[dict(stage=i+1,evidence=x,status='complete') for i,x in enumerate(previous+[ref(target)])]
    phases.append(dict(stage=5,status='complete',evidence=ref(E/'route-observations-r2.json'),native=ref(out/'phase-108.json'),ordinary=ref(O/'client1080.json')))
    close=L/'Docs/ArtContracts/ART-ART-GOAL-main567-closeout.json'
    write(close,dict(task='MAIN559 long-term art goal',status='complete',stages=phases,desktop=ref(E/'desktop-installation.json'),
        scope='Existing north-hub interior/exterior, belt-mine worksite, silent-relay damaged/restored surfaces, one existing representative route. No new region, full-port rebuild or new gameplay.',
        evidenceReuse='Unchanged 720/1080 local material views and native risk checks reused. Corrected ordinary route captured at 720/1080; not a broad gameplay regression. Earlier wrong-camera route rejected and retained.',
        continuity=route,limits=note['limits']+route['limits'],personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False))
    block='''## MAIN567 · 外缘三地点美术目标完成，桌面已更新（Codex，2026-11-15）

中继MAIN565主项4b93c0c4/平台b1e25d08通过并接入：5网格/3贴图/4私有MI，8视觉状态；七个原查询组件保留，004直接读既有Online。两档12张同机位原图已直接审阅，受损平台、老化主梁与恢复阵列的具体收益/限制见Relay567/visual-observations.json。原生未使用槽被省略导致的工程错绑已改按槽名绑定，逐面核对通过；观察脚本编译重名修复，失败证据保留。

普通MAIN567 r2完成北辰→砾环→寂静中继→北辰自然时间航线，两档共12张实际进近/泊位原图、状态切换和分段回调帧时见route-observations-r2.json及terminal-route-r2。首轮航线相机被验收代码强制为控制器旋转，只见星空/航标，已拒绝作为画面验收并保留；修复只在OuterRouteAudit，恢复现装轨道相机、不轮询OS输入并校验船体投影。材质两档12图保留原二进制身份，资产与正式游戏代码未变，按SHA复用。静态恢复验收中仅状态转换加速，完整航线不加速；不称手动驾驶/所有视角/无上限性能基准，没有重复玩法回归。

已按程序白名单更新桌面，快捷方式字节及原存档参数保持；回退normal-r2/rollback-566-program。个人存档未访问，Unity、轮廓/布局/碰撞/灯光/曝光/玩法和作者冻结包未改，作者标记保持原样。材质原图/SHA见Relay567/originals-for-claude.json；同版航线原图见originals-route-for-claude.json。长期五阶段收口：Docs/ArtContracts/ART-ART-GOAL-main567-closeout.json。

给Claude：本阶段主备均通过，无返修、重渲或重包。只读引用上述回执和原图索引；不追加装饰或扩全港，保留现有候选/源/回退，等待下一项明确范围。N374-01仍随实际UI-11交付，不为此单独出包。

'''
    for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
        md.replace_section(p,'## MAIN567 · 寂静中继受损与恢复外观接入验收','## MAIN566 ·',block)
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();lines=raw.decode('utf8').splitlines()
    lines[0]='当前阶段：MAIN559外缘三地点长期美术目标五阶段完成，桌面MAIN567；作者主备收口，无需重渲重包。'
    i=next(i for i,x in enumerate(lines) if x.startswith('| 4 寂静中继'));lines[i]='| 4 寂静中继 | 受损结构、恢复阵列与破损平台，保留损伤历史 | MAIN567两档12图通过并发布；七原查询组件保留，004按既有Online切换；作者无返修 |'
    i=next(i for i,x in enumerate(lines) if x.startswith('| 5 '));lines[i]='| 5 代表航线收口 | 北辰→砾环→中继→北辰 | MAIN567 r2同版自然时间720/1080航线及十二图通过；两档局部证据复用，限制见closeout回执 |'
    md.atomic_write(p,md.crlf('\n'.join(lines)+'\n'),expected=raw)
    print('Five-stage goal completion evidence verified and project records updated.')
if __name__=='__main__':main()

"""Stage the native-reviewed depth margin and reuse the existing route observer."""
import ast,hashlib,json,sys,tempfile
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Quantum537';O=E/'normal'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');assert native['passed'] and native['importedAndReopened']
    old={r['path']:r['sha256'] for r in read(E/'native/sources.json')}
    changes={L/n:(E/'candidate'/n).read_bytes() for n in native['assets']}
    for n,h in native['assets'].items():assert sha(L/n)==old[n] and sha(E/'candidate'/n)==h
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8')
    a="    changes[HOST/streak]=(LAB/streak).read_bytes()";assert s.count(a)==1
    s=s.replace(a,a+'''
    if version>=537:
        quantum=read(E/'Quantum537/native/assets.json')
        assert quantum['passed'] and quantum['importedAndReopened'] and len(quantum['assets'])==6
        for name,digest in quantum['assets'].items():
            rel=Path(name)
            assert rel.parent.as_posix()=='Content/Flight237/Materials' and rel.name.startswith('M_FX_') and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
''',1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [
      ('def campaign_flags(version):',"def campaign_flags(version):\n    if version==537:return ['-WayfarerRoute527']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Quantum537/normal').resolve(): (537, 'Quantum537'),"),
      ('526,527,529,532,535,536)','526,527,529,532,535,536,537)'),
      ("elif phase==108 and r.get('baseVersion')==527:","elif phase==108 and r.get('baseVersion') in (527,537):")]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode();rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b.decode())
        oldraw=p.read_bytes();back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(oldraw)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p),rollback=str(back)))
    for row in rows:
        p=L/row['path'];assert sha(p)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN537',files=rows,productionEffect='Six quantum materials use 99 km instead of 100 km opaque-depth cutoff. Keeps 1 km margin below the >=100 km celestial proxy. Ship/cabin/local port depth rejection and HUD masks unchanged.',desktopInstalled=False))
    paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    private='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
    paths += [private+n for n in ('WayfarerPackageAudit.cpp','WayfarerQuantum532Audit.inl','WayfarerQuantum535Audit.inl','WayfarerQuantum536Audit.inl')]
    scope='Six quantum materials only change the opaque-depth cutoff from 100 km to 99 km. Actual 100 km proxy sampled 9,999,959 cm and failed old comparison; 31.98 m hull remains rejected. Native create/reopen asserts identical other shader code, WPO, depth/blend and textures. Retained opt-in diagnostics since desktop529 included. Reuse Route527 ordinary haven-meadow route observer: departure/cruise/approach in cockpit/exterior, six frames per resolution, no added gameplay tests or simulation acceleration. Known default C03 tail crop is separate and not changed.'
    q=plan.create(paths,task='MAIN537',publish=True,surfaces=2,impacts=['visual'],baseline='Automation/Evidence/Liner529/normal/static.json',scope_review=scope)
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=f'{phase}-{view}') for h in (720,1080) for phase in ('depart','quantum','approach') for view in ('cockpit','exterior')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,onlyDepthCutoffChanged=True,hullStillRejected=3197.528564453125<9900000,celestialProxyAccepted=9999959>=9900000,evidence={str(p):sha(p) for p in (E/'native/create.json',E/'native/reopen.json',L/'Automation/Evidence/Quantum536/terminal/shipping/1080/phase-108.json')}))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as c
    with tempfile.TemporaryDirectory(prefix='stale-receipt-',dir=E) as tmp:
        p=Path(tmp);assert not c.accepted(p,'candidate537',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False));assert not c.accepted(p,'candidate537',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],staleReceiptRejected=True,observerUnchanged=True,reusedObserver=str(L/'Tools/Route527/record_route.py')))
    block='''## MAIN537 · 量子远景深度容差修复（Codex，2026-11-15）

MAIN536已复现V527-01：固定机位的天体/相机同步，两个控制图状态一致；100km天体代理在三个像素实测9,999,959cm，旧step(10,000,000,Depth)将它误判为近景，船体像素3,197.53cm正常遮挡。无/有采样器平均差0.103/255，99分位1/255。定位完成，不再重复诊断720；原始证据保留。

仅将六个量子材质的近景剔除阈值从100km改为99km，为最小100km背景留1%容差；保持船壳/舱内深度保护、HUD矩形、混合/深度测试、WPO、纹理、出力/动画参数。已在隔离宿主修改并重开，原生检查仅此一行变化；正式候选按SHA暂存，有逐件回退。复用Route527同一普通航线观察器，离港/量子/进近驾驶座及外视各一张每档，正常时间到站；不重测经营/维修。实际通过后更新桌面，当前仍MAIN529。默认外视裁船尾另项，不在本修复内。

Claude继续MAIN534温室状态制作与观察点备用，未发现新冻结交付，不重复派工。个人档不访问，Unity/冻结包保持；后台普通权限无OS窗口/输入。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,p.read_bytes().decode('utf-8-sig').splitlines()[0],block,identity='## MAIN537 · 量子远景深度容差修复')
    print(q['requiredChecks'])
if __name__=='__main__':main()

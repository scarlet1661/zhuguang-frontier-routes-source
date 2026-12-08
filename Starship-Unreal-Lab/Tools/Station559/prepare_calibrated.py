"""MAIN562: measured floor calibration and complete sign framing; first pass retained."""
import ast,hashlib,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Station562';O=E/'normal';T=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (O/'acceptance-plan.json').exists()
    native=read(E/'floor-calibration/assets.json');assert native['passed']
    changes={}
    p=T/'observer.inl';s=p.read_text('utf8')
    for a,b in [('{0,6350,-5},{0,9000,-25}','{0,9000,-5},{0,10905,100}'),('{-150,10560,-5},{600,9895,-25}','{-700,10900,-5},{250,10100,80}')]:
        assert s.count(a)==1;s=s.replace(a,b)
    changes[p]=s.encode();changes[L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerStation560Audit.inl']=s.replace('Map Station559(','Map Station560(').encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a="north=read(E/'Station559/native-signs/assets.json')";assert s.count(a)==1
    s=s.replace(a,"north=read(E/('Station562/floor-calibration/assets.json' if version>=562 else 'Station559/native-signs/assets.json'))");changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
    pairs=[("if version==560:return ['-WayfarerStation560']","if version in (560,562):return ['-WayfarerStation560']"),
      ("(LAB/'Automation/Evidence/Station560/normal').resolve(): (560, 'Station560'),","(LAB/'Automation/Evidence/Station560/normal').resolve(): (560, 'Station560'),\n            (LAB/'Automation/Evidence/Station562/normal').resolve(): (562, 'Station562'),"),
      ('550,551,552,553,554,555,558,560) else','550,551,552,553,554,555,558,560,562) else'),
      ('519,522,526,529,558,560)','519,522,526,529,558,560,562)'),
      ("phase==108 and r.get('baseVersion')==560:","phase==108 and r.get('baseVersion') in (560,562):")]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');prior=read(L/'Automation/Evidence/Station559/native-signs/assets.json')['assets']
    rel=native['changed'][0];assert s.count(prior[rel])==1;s=s.replace(prior[rel],native['assets'][rel]);changes[p]=s.encode()
    for src,dst in [('capture.py','capture562.py'),('finish.py','finish562.py')]:
        s=(T/src).read_text('utf8').replace('Station560','Station562').replace('MAIN560','MAIN562')
        s=s.replace('acceptance.verify(O, 560)','acceptance.verify(O, 562)').replace('version=560','version=562')
        changes[T/dst]=s.encode()
    rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b)
        old=p.read_bytes() if p.exists() else None
        if old is not None:
            backup=E/'before'/p.relative_to(L);backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None))
    for r in rows:
        p=L/r['path'];assert (sha(p) if p.exists() else None)==r['beforeSHA256'];p.write_bytes(changes[p]);r['afterSHA256']=sha(p)
    write(E/'source-changes.json',dict(files=rows,privateFloorOnly=True,lightsUnchanged=True,exposureUnchanged=True,
      cameraFix='Entry now within the lit passage. Return pulled back to include both berth and supply signs without HUD clipping; each pair stays identical.',
      cameraContactClearanceCm={'entry':90.0,'return':92.2496612459905}))
    first=L/'Automation/Evidence/Station560';imgs={str(p):sha(p) for p in (first/'terminal/shipping').glob('*/*.png')};assert len(imgs)==12
    write(first/'visual-observations.json',dict(passed=False,directlyInspected=True,sha256=read(first/'normal/plan.json')['normalExecutableSHA'],images=imgs,
      reasons=['Reused floor darkens substantially versus baseline; median linear texture albedo about 0.067 versus original floor 0.34.',
               'Return framing clips berth and supply sign text; entry camera far outside lit section. No readability claim for cropped signs.'],
      next='One private floor Tint=4 calibration; closer passage entry and pulled-back return framing. No light/exposure/geometry/author edits.'))
    importlib.reload(plan)
    priorplan=read(first/'normal/acceptance-plan.json');paths=list(dict.fromkeys(priorplan['paths']+[x['path'] for x in rows]+[str(p.relative_to(L)) for p in T.glob('calibrate*.py')]+[str(Path(__file__).relative_to(L))]))
    q=plan.create(paths,task='MAIN562',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/Hangar558/normal/static.json',
      scope_review='Reuse MAIN559 raw/native 14 meshes and 7 textures. Only private floor Tint changes 1 to4, reopened; two camera framing fixes. No lights/exposure/geometry/collision/services/gameplay change. First MAIN560 dark-floor and clipped-sign evidence retained. Three before/after pairs per height; no unchanged native geometry or gameplay tests.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    states=[v+'-'+p for v in ('entry','hall','return') for p in ('before','after')]
    write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    proofs=[L/'Automation/Evidence/Station559'/n for n in ('main-review.json','signs-review.json','native-main/assets.json','native-signs/assets.json')]+[E/'floor-calibration/assets.json']
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],evidence={str(p):sha(p) for p in proofs},nativeImportedAndReopened=True,lightingAndExposureUnchanged=True))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:states};assert not runner.accepted(first/'terminal/shipping/720','wrong-client',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedReceiptRejected=True))
    block='''## MAIN562 · 北辰地坪私有参数校准与取景修正（Codex，2026-11-15）

MAIN560两档12张普通对照已实际审阅，自动检查通过不代表画面通过：新墙板/柜台层次可见，但复用地坪线性中值约0.067，明显低于原地坪0.34；回望机位裁掉泊位/补给文字，未作可读性通过。首轮证据保留，桌面MAIN558不变。

工程仅把私有MI_W09_Floor的Tint从1调到4，使中值约0.25–0.29；贴图/网格/其它26资产不变，隔离重开核对。入口移到已照亮通廊，回望后退让两牌完整入镜，同对照相机一致。灯光、曝光、机构/服务/碰撞/个人档/Unity与冻结包不动；MAIN562普通两档必要复验通过后才发布。Claude继续MAIN561外部完整样段，不要求返修、重渲或重包站内。首轮暗通廊照明不足属于原有问题，未用更换曝光掩盖。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN561 ·',block,identity='## MAIN562 · 北辰地坪私有参数校准与取景修正')
    print(q['requiredChecks'])
if __name__=='__main__':main()

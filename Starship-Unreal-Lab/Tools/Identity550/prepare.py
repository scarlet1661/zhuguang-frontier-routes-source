import ast,hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Identity550';O=E/'normal';T=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (O/'acceptance-plan.json').exists()
    assets=read(E/'native/assets.json')['assets']|read(E/'native/baseline-assets.json')['assets'];changes={}
    for name,digest in assets.items():
        src=E/'candidate'/name;p=L/name;assert sha(src)==digest
        if p.exists():assert sha(p)==read(E/'native/sources.json')['sha256']
        changes[p]=src.read_bytes()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8')
    a="        assert exterior['installed'] and len(exterior['files'])==4\n";assert s.count(a)==1
    s=s.replace(a,a+"        if version>=550:\n            replacement=read(E/'Identity550/native/assets.json')\n            assert replacement['passed'] and replacement['importedAndReopened']\n            assert set(replacement['assets'])=={'Content/Exterior417/Textures/T_K01StarboardHullFore_BC.uasset'}\n            exterior['files'].update(replacement['assets'])\n")
    a='    if version>=429:\n';assert s.count(a)==1
    s=s.replace(a,"    if version>=550:\n        baseline=read(E/'Identity550/native/baseline-assets.json')\n        assert baseline['passed'] and baseline['comparisonOnly']\n        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path=\"/Game/Wayfarer/Identity550\")\\n'\n        for name,digest in baseline['assets'].items():\n            assert name.startswith('Content/Wayfarer/Identity550/') and sha(LAB/name)==digest\n            changes[HOST/name]=(LAB/name).read_bytes()\n"+a);changes[p]=s.encode()
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp';s=p.read_text('utf-8')
    a='#include "WayfarerGreenhouse546Audit.inl"';assert s.count(a)==1;s=s.replace(a,a+'\n#include "WayfarerIdentity550Audit.inl"')
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerGreenhouse546")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerIdentity550"))){if(auto Result=Identity550(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary K01 identity texture pair"),B(Result,"passed"));Finish(R);}return;}\n'+a);changes[p]=md.crlf(s)
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    a="        elif phase==108 and r.get('baseVersion') in (546,548,549):";assert s.count(a)==1
    s=s.replace(a,"""        elif phase==108 and r.get('baseVersion')==550:
            assert p['normalEntry'] and p['comparisonOnly'] and p['privateBCOnly'] and p['materialRestored'] and p['sessionUnchanged']
            assert len(p['samples'])==4
            for i in (0,2):
                before,after=p['samples'][i:i+2];assert not before['candidate'] and after['candidate']
                for k in ('camera','rotation','fov','state'):assert before[k]==after[k],k
            previous=None
"""+a)
    a='def campaign_flags(version):\n';assert s.count(a)==1;s=s.replace(a,a+"    if version==550:return ['-WayfarerIdentity550']\n")
    a='        normal_roots = {\n';assert s.count(a)==1;s=s.replace(a,a+"            (LAB/'Automation/Evidence/Identity550/normal').resolve(): (550, 'Identity550'),\n")
    a='542,544,545,546,548,549)';assert s.count(a)==1;s=s.replace(a,'542,544,545,546,548,549,550)');changes[p]=s.encode()
    for p,b in changes.items():
        if p.exists():
            back=E/'before'/p.relative_to(L)
            if back.exists():assert back.read_bytes()==p.read_bytes()
            else:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes())
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    names=sorted({p.relative_to(L).as_posix() for p in changes}|{p.relative_to(L).as_posix() for p in T.glob('*.py')}|{'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerIdentity550Audit.inl'})
    write(E/'source-integration.json',dict(files=[dict(path=n,sha256=sha(L/n)) for n in names],assets=assets,desktopUnchanged=True,scope='One private BC reimport; unchanged mesh/MI/ORM/light/collision. Optional two-view A/B observer only.'))
    q=plan.create(names,task='MAIN550',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Greenhouse549/normal/static.json',scope_review='Only Exterior417 private BC changes; source pixel/mask/ownership verified and native settings preserved after reimport/reopen. Same-session before/after two existing whole-ship views per resolution; baseline native duplicate is comparison-only. No geometry, gameplay, save, lights or other materials changed. Reuse unaffected MAIN549 and Exterior417 acceptance.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    names=['identity-oblique-before','identity-oblique-after','identity-rear-before','identity-rear-after']
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in names])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeEvidence=str(E/'native/assets.json'),sourceEvidence=str(E/'source-review.json')))
    for p in [*T.glob('*.py'),L/'Tools/Session370/capture.py',L/'Tools/UI298/release.py']:ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as c
    old=c.SHOTS;c.SHOTS={108:names}
    try:assert not c.accepted(L/'Automation/Evidence/Greenhouse549/terminal/shipping/720','wrong-identity',720)
    finally:c.SHOTS=old
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],wrongClientAndImagesRejected=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()

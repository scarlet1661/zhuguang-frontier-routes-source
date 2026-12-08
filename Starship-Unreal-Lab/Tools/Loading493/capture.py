"""Only P15 deck view. Reuse P14 native assets and unchanged ground evidence."""
import sys,importlib.util,ctypes,json
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Loading493'
def load():
    path=L/'Tools/Lift484/capture.py'
    spec=importlib.util.spec_from_file_location('loading493_runner',path);c=importlib.util.module_from_spec(spec)
    source=path.read_text('utf8')
    source=source.replace('Wayfarer-Playable-483/Windows','Wayfarer-Playable-492/Windows').replace("static['version']==483","static['version']==492").replace('version=483','version=492')
    old="edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp'}"
    assert source.count(old)==1
    source=source.replace(old,"edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp','WayfarerVesselInterior.cpp'}")
    source=source.replace("task='MAIN484'","task='MAIN493'").replace("prefix='Lift484-test-'","prefix='Loading493-test-'").replace("startswith('Lift484-test-')","startswith('Loading493-test-')")
    exec(compile(source,str(path),'exec'),c.__dict__)
    c.OUT=E/'visual-r1';c.PROBE=L/'Tools/Loading493/probe.inl';c.SHOTS={108:['lift-deck-lit']}
    c.BASE_STATIC=L/'Automation/Evidence/Interstellar492/normal/static.json'
    c.BASE_EXE_SHA='0397d624754877046e791a03e5cc998316cec4202af1ff8649017df7b52d40b8'
    previous_edit=c.edit_source
    def edit_source(name,raw):
        if name!='WayfarerVesselInterior.cpp':return previous_edit(name,raw)
        src=raw.decode('utf-8-sig');old='    for(auto V0:A(D,"lights")){';assert src.count(old)==1
        data=c.read(E/'bindings-candidate.json')['scene']['lights'][-2:]
        literal=json.dumps({'append':data},ensure_ascii=True,separators=(',',':'))
        replacement='    const auto Loading493=Parse(TEXT(R"p15('+literal+')p15"));\n    List LoadingLights=A(D,"lights");LoadingLights.Append(A(Loading493,"append"));\n    for(auto V0:LoadingLights){'
        return src.replace(old,replacement).encode('utf8')
    c.edit_source=edit_source
    base_inputs=c.inputs
    def inputs():
        v=base_inputs();p=c.read(E/'cpu.json')
        assert p['passed'] and c.sha(Path(p['sourceBinding']))==p['sourceBindingSHA256']
        assert c.sha(E/'bindings-candidate.json')==p['candidateBindingSHA256']
        v.update(p15sha256=p['sha256sums'],bindingSHA256=p['candidateBindingSHA256'],cpuSHA256=c.sha(E/'cpu.json'))
        return v
    c.inputs=inputs
    def accepted(result,digest,height):
        if not (result/'status.json').is_file():return False
        r=c.read(result/'status.json')
        assert r['passed'] and r['sha256']==digest and r['height']==height and r['phases']==[108]
        assert r['pid'] is None and r['nativeWindows']==0 and not r['osInput'] and not r['personalSaveAccessed']
        assert r['inputIdentitySha256']==c.sha(c.OUT/c.INPUT_FILE)
        report=c.read(result/'phase-108.json');p=report['presentationMetrics']
        assert report['passed'] and report['actualPackagedClient'] and not report['nativeWindow'] and not report['personalSaveAccessed']
        assert p['passed'] and p['testOnly'] and p['restored'] and not p['productionInstalled']
        samples=p['samples'];assert len(samples)==1 and samples[0]['file']=='lift-deck-lit.png' and samples[0]['candidate']
        s=samples[0];assert len(s['lights'])==12
        old=c.read(c.ROOT/f'visual/shipping/{height}/phase-108.json')['presentationMetrics']['samples'][3]
        for k in ('camera','rotation','fov','exposure'):assert old[k]==s[k],k
        for x in old['lights']:assert x==next(v for v in s['lights'] if v['id']==x['id'])
        images=c.read(result/'originals.json');assert set(images)=={'lift-deck-lit.png'}
        assert all(c.sha(result/n)==h for n,h in images.items())
        return True
    c.accepted=accepted
    return c
def build(c):
    sys.path.insert(0,str(L/'Tools/World278'));sys.path.insert(0,str(L/'Tools/Patrol334'))
    p=L/'Tools/Patrol334/flight_audit.py';s=importlib.util.spec_from_file_location('flight_audit',p);m=importlib.util.module_from_spec(s)
    code=p.read_text('utf8');old='for p,v in overrides.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)';assert code.count(old)==1
    code=code.replace(old,'''for p,v in overrides.items():
                    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
                    source=LAB/SOURCE/p.relative_to(target)
                    if p.name not in edit_names and source.is_file():
                        st=source.stat();os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))''')
    exec(compile(code,str(p),'exec'),m.__dict__);sys.modules['flight_audit']=m;c.build()
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003);c=load()
    if sys.argv[1]=='build':build(c)
    elif sys.argv[1]=='capture':print(json.dumps(c.capture(int(sys.argv[2])),ensure_ascii=False))
    elif sys.argv[1]=='gate':print(json.dumps(c.gate()[1],ensure_ascii=False))
    else:print(json.dumps(c.inputs(),ensure_ascii=False))

"""Read-only MAIN369 resource and native-frame mapping review; never writes author files."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from handoff import verify, record
from builds import write

PKG = ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main369'
SHA = '9b91f050161a67c876a73f352d8b6269dbef3b69da5389ad6fd3de76bf41e697'
OUT = LAB/'Automation/Evidence/Session371'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    entries = verify(PKG, SHA)
    assert len(entries) == 20
    inputs, refs, data = [read(PKG/n) for n in ('inputs.json','data/r9.json','data/session-states.json')]
    deps = {n: verify(PKG.with_name(n),refs[n]['sha256sums']) for n in ('staging-main363','staging-main364','staging-main366')}
    assert sha(LAB/'Docs/文案评审/玩家界面文案必读.md') == inputs['copyRules']
    originals = ROOT/refs['crew368']['originals']
    assert sha(originals) == refs['crew368']['sha256']
    native = {str(Path(r['path']).resolve()):r for r in read(originals)['images']}
    images, mapped = [], []
    for name, info in refs['images'].items():
        p = (PKG/info['ref']).resolve()
        assert sha(p)==info['sha256'],name
        if info['package']=='Crew368':
            assert p.is_relative_to(LAB/'Automation/Evidence/Crew368/shipping')
            n = native[str(p)]
            for k in ('sha256','phase','phaseReportSha256','firstScreen','alert','toast','commandMessage','flightNotice'):
                assert n[k]==info[k], (name,k)
            s = n['state']; e=s.get('engineer',{}); drive=s['ship_drive']
            expected = dict(credits=s['credits'],employed=e.get('employed',False),assist=e.get('assist'),
                            parts=e.get('parts'),budget=e.get('budget'),crewRequest=drive.get('crew_request'),fieldJob=drive.get('field_job'))
            assert info['state']==expected,(name,info['state'],expected)
            assert sha(Path(n['phaseReport']))==n['phaseReportSha256']
            mapped.append(dict(name=name,**expected,firstScreen=n['firstScreen'],alert=n['alert'],toast=n['toast']))
        else:
            dep=PKG.with_name(info['package'])
            assert p.is_relative_to(dep) and p.relative_to(dep).as_posix() in deps[info['package']]
        images.append(dict(name=name,path=str(p),sha256=info['sha256']))
    assert len(images)==100 and len(mapped)==38
    assert len(data['states'])==77
    states=data['states']
    for key in ('r-hire-first','r-send-first','r-auth-first'):
        st=states[key]
        assert st['reopenCaptured'] and '外视角' in st['src'] and set(st['on'])=={'act:enter'}
    assert states['c-going']['img']=='crew-dispatched'
    assert states['c-arrived']['img']=='c-arrived'
    assert states['c-isolate']['img']=='crew-authorization-retried'
    assert states['c-going']['next']=='c-arrived'
    assert states['c-isolate']['next']=='c-bypass'
    assert states['c-equipped']['fails']['act:dispatch']=={'checkpoint':'c-equipped-fk','commit':'c-equipped-fc'}
    for layer in ('k','c'):
        st=states['c-going-cancel-f'+layer]
        assert st['img'].startswith('crew-cancel-')
        assert states['c-arrived-cancel-f'+layer]['img']=='c-arrived'
    # No photos are produced for the new GPU queue until its real run succeeds.
    for key in ('c-bypass-wfail','c-taken-wfail'):
        assert states[key]['kind']=='text' and '未拍' in states[key]['note']
    source=PKG/'source-main369/r9_shots.js'
    js=source.read_text('utf8')
    needle='executablePath: EDGE, headless: true'
    assert js.count(needle)==1
    js=js.replace(needle,needle+", args: ['--disable-gpu','--disable-gpu-compositing']")
    needle="if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(needle)==1
    js=js.replace(needle,'// Immutable originals reused; keep every behavioral assertion.')
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'r9_shots_cpu.js').write_text(js,'utf8')
    write(OUT/'resources.json',dict(task='MAIN371',passed=True,package=str(PKG),packageSha256sums=SHA,
        files=21,images=images,nativeMapped=mapped,states=77,dependencies={n:len(v)+1 for n,v in deps.items()},
        browserScript=dict(source=str(source),sha256=sha(source),assertionsUnchanged=True,changes=['disable GPU','omit duplicate screenshots']),
        originalIndex=dict(path=str(originals),sha256=sha(originals)),
        authorWritingBuildersNotRerun=[241,313],reason='Independent identity and state mapping; avoid any frozen package writes.'))
    record(PKG,SHA)
    print(json.dumps(dict(passed=True,files=21,references=100,nativeMappings=38,states=77)))


if __name__=='__main__': main()

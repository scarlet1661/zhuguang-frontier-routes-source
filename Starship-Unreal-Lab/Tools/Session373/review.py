"""Read-only MAIN371 art acceptance; browser reports are outside the frozen package."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from handoff import verify, record
from builds import write
PKG = ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main371'
SHA = '932ef5af8d674983050949f6ab157d84523355e08064b0e2a2800248f89a93cc'
OUT = LAB/'Automation/Evidence/Session373'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    entries = verify(PKG,SHA)
    assert len(entries)==19
    inputs,refs,data=[read(PKG/n) for n in ('inputs.json','data/r11.json','data/session-states.json')]
    prior=read(LAB/'Automation/Evidence/Session371/resources.json')
    deps={n:verify(PKG.with_name(n),refs[n]['sha256sums']) for n in ('staging-main363','staging-main364','staging-main366')}
    assert sha(LAB/'Docs/文案评审/玩家界面文案必读.md')==inputs['copyRules']
    indexes={}
    for k in ('crew368','session371'):
        p=ROOT/refs[k]['originals'];assert sha(p)==refs[k]['sha256']
        indexes[k]={str(Path(x['path']).resolve()):x for x in read(p)['images']}
    images=[];new=[];old={x['name']:x for x in prior['images']}
    for name,info in refs['images'].items():
        p=(PKG/info['ref']).resolve();assert sha(p)==info['sha256'],name
        if info['package']=='Session370':
            n=indexes['session371'][str(p)]
            assert n['eligibleForFullFrameReuse'],name
            assert not (n['height']==720 and n['path'].endswith('takeover-console-after.png'))
            for k in ('sha256','phase','phaseReportSha256','firstScreen'):
                assert info[k]==n[k],(name,k)
            assert info['alert']==n['ui']['alert'] and info['toast']==n['ui']['toast']
            assert info['commandMessage']==n['message'] and info['flightNotice']==n['notice']
            s=n['state'];e=s['engineer'];d=s['ship_drive'];side=d['starboard_drive']
            expected=dict(credits=s['credits'],employed=e['employed'],assist=e['assist'],parts=e['parts'],budget=e['budget'],
                crewRequest=d.get('crew_request'),fieldJob=d.get('field_job'),patched=side.get('patched',False),capacity=round(side['capacity'],4))
            assert expected==info['state'],(name,expected,info['state'])
            assert sha(Path(n['phaseReport']))==n['phaseReportSha256']
            new.append(dict(name=name,path=str(p),state=expected,firstScreen=n['firstScreen']))
        else:
            assert any(x['sha256']==info['sha256'] and x['path']==str(p) for x in old.values()),name
        images.append(dict(name=name,path=str(p),sha256=info['sha256']))
    assert len(images)==112 and len(new)==11
    assert len({(x['path'],x['sha256']) for x in images})==111
    states=data['states']
    assert states['c-taken-wfail']['kind']=='text'
    assert states['c-bypass-wfail']['img']=='worker-completion-failed'
    for name in ('r-wdone-first','r-tdone-first'):
        assert states[name]['reopenCaptured'] and set(states[name]['on'])=={'act:enter'}
    # Frozen generators write into their package. Recheck their changed identity/state
    # mapping independently; only the browser assertion driver runs, outside the package.
    source=PKG/'source-main371/r11_shots.js';js=source.read_text('utf8')
    a='executablePath: EDGE, headless: true';assert js.count(a)==1
    js=js.replace(a,a+", args: ['--disable-gpu','--disable-gpu-compositing']")
    a="if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(a)==1;js=js.replace(a,'// Reuse existing originals; behavioral assertions unchanged.')
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'r11_shots_cpu.js').write_text(js,'utf8')
    write(OUT/'resources.json',dict(task='MAIN373',passed=True,package=str(PKG),sha256sums=SHA,
        files=20,images=images,uniqueImages=111,newNativeMappings=new,states=len(states),dependencies={n:len(v)+1 for n,v in deps.items()},
        authorWritingBuildersNotRerun=[272,332],browserSource=str(source),browserSourceSha256=sha(source),
        laterEngineeringEvidence=str(LAB/'Automation/Evidence/Session372/originals-for-claude.json')))
    record(PKG,SHA)
    print(json.dumps(dict(passed=True,files=20,references=112,uniqueImages=111,newNativeMappings=11,states=len(states))))

if __name__=='__main__':main()

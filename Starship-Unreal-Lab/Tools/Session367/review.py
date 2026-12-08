"""Read-only MAIN366 author-package review; outputs only under Session367."""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image

sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
ROOT=LAB.parent
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from handoff import verify,record
from builds import write
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main366'
SHA='f174a20339288eb09ca9859a3bdd1ea22b6bf674d52e36f71b2db393e7f8218c'
OUT=LAB/'Automation/Evidence/Session367'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    entries=verify(PKG,SHA);assert len(entries)==33
    x,d=read(PKG/'data/r6.json'),read(PKG/'data/session-states.json')
    deps={n:verify(PKG.with_name(n),x[n]['sha256sums']) for n in ('staging-main363','staging-main364')}
    assert [len(v) for v in deps.values()]==[62,36]
    idx=ROOT/x['index']['path'];assert sha(idx)==x['index']['sha256']
    index={i['path']:i for i in read(idx)['images']}
    reused,native=[],[]
    for name,m in x['images'].items():
        p=PKG/'player'/name;h=int(name.rsplit('-',1)[1][:-4])
        if 'ref' in m:
            p=(PKG/m['ref']).resolve();dep=PKG.with_name(m['package'])
            assert p.is_relative_to(dep) and p.relative_to(dep).as_posix() in deps[m['package']]
            assert sha(p)==m['sha256'];reused.append({'file':name,'path':str(p),'sha256':m['sha256'],'derived':m.get('derived',False)})
        else:
            source=(ROOT/m['native']).resolve();assert source.is_relative_to(LAB/'Automation/Evidence/ShippingAcceptance')
            assert sha(source)==sha(p)==m['sha256'] and index[str(source)]['sha256']==m['sha256']
            assert index[str(source)]['scenario']==m['scenario']
            native.append({'file':name,'path':str(p),'source':str(source),'sha256':m['sha256']})
        assert Image.open(p).size==(h*16//9,h)
    assert len(reused)==48 and len(native)==14
    edges=0
    for key,state in d['states'].items():
        targets=list(state.get('on',{}).values())+list(state.get('redirect',{}).values())+list(state.get('fails',{}).values())
        targets += [state[n] for n in ('next','reopen','esc') if n in state]
        targets += [v[1] for v in state.get('keys',{}).values()]
        for target in targets:
            assert target in d['states'],(key,target)
            assert d['money'][state['at']]['run'].startswith('派人')==d['money'][d['states'][target]['at']]['run'].startswith('派人'),(key,target)
            edges+=1
        if state.get('img'):
            for rel in d['img'][state['img']].values():
                p=(PKG/rel).resolve();assert p.is_file() and any(p.is_relative_to(q) for q in [PKG,*[PKG.with_name(n) for n in deps]])
    assert len(d['states'])==52
    for name in ('t-c-crew','t-c-crew-fail','t-c-crew-s0','t-c-crew-s1','t-c-crew-a0','t-c-crew-a1'):
        s=d['states'][name];assert s['at']=='c1' and s['kind']=='text' and '示意' in s['src']
    assert d['money']['c1']['credits']=='919 CR' and d['money']['c6']['credits']=='2456 CR' and d['money']['l1']['credits']=='2536 CR'
    for name in ('t-c-crew-s1','t-c-crew-a1'):assert '单次额度　120 CR' in d['states'][name]['cardLines']
    for n in ('r6-check.json','html-check.json','r6-shots.json'):assert read(PKG/'data'/n)['passed']
    write(OUT/'resources.json',dict(task='MAIN367',passed=True,package=str(PKG),sha256sums=SHA,files=34,
        dependencyCounts={k:len(v)+1 for k,v in deps.items()},nativeImages=native,reusedImages=reused,states=52,branchEdges=edges,
        syntheticBalanceEvidence='MAIN366/resources.json verified unchanged fixtures, no personal saves accessed',
        authorBuildChecksNotRerun=[103,195],reason='Do not execute writing builders in frozen package; use independent checks and browser tests',
        packageModified=False,gpuUsed=False))
    source=PKG/'source-main366/r6_shots.js';js=source.read_text(encoding='utf-8')
    needle='executablePath: EDGE, headless: true';assert js.count(needle)==1
    js=js.replace(needle,needle+", args: ['--disable-gpu','--disable-gpu-compositing']")
    needle="if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(needle)==1;js=js.replace(needle,'// Avoid copying immutable screenshots again.')
    (OUT/'r6_shots_cpu.js').write_text(js,encoding='utf-8')
    write(OUT/'browser-source.json',dict(path=str(source),sha256=sha(source),assertionsUnchanged=True,changes=['disable GPU','skip redundant screenshot copies']))
    record(PKG,SHA)
    print(json.dumps(dict(passed=True,files=34,referencedImages=48,nativeImages=14,states=52,branchEdges=edges)))

if __name__=='__main__':main()

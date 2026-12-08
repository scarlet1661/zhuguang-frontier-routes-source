"""Read-only MAIN363 author-package acceptance; all outputs stay outside it."""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import verify, record
from builds import write

PKG = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main363'
SHA = '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0'
OUT = LAB / 'Automation/Evidence/Session365'
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def fixture_path(relative, filename):
    p = ROOT / relative / filename
    assert p.resolve() == p and p.is_relative_to(LAB / 'Builds')
    assert p.parent.parent.parts[-2:] == ('Automation', 'Verification')
    assert re.fullmatch(r'save_package_[a-f0-9]{32}', p.parent.name)
    return p


def main():
    entries = verify(PKG, SHA)
    assert len(entries) == 62
    x, data, refs = read(PKG/'data/rr.json'), read(PKG/'data/session-states.json'), read(PKG/'inputs.json')
    native, derived, saves = [], [], {}
    for name, meta in x['images'].items():
        p = PKG / 'player' / name
        height = int(name.rsplit('-', 1)[1][:-4])
        assert Image.open(p).size == (height * 16 // 9, height)
        if 'native' in meta:
            source = (ROOT / meta['native']).resolve()
            assert source.is_relative_to(LAB/'Automation/Evidence/ShippingAcceptance')
            assert sha(source) == sha(p) == meta['sha256']
            run = x['runs'][meta['run']]
            review = read(ROOT / run['review'])
            mode = {'P':'portkit','C':'crewdrive','L':'ledger'}[meta['run']] + str(height)
            assert review[mode][source.name] == meta['sha256']
            native.append({'file':name,'source':str(source),'sha256':meta['sha256'],'run':meta['run']})
        else:
            a = Image.open(PKG/'player'/meta['from']).convert('RGB')
            b = np.array(Image.open(p).convert('RGB'))
            if height == 720:
                assert np.array_equal(np.array(a.resize((1280,720),Image.Resampling.LANCZOS)), b)
                derived.append({'file':name,'method':'exact Lanczos downsample','source':meta['from']})
            else:
                mask=np.zeros(b.shape[:2],bool)
                for x0,y0,x1,y1 in meta['changed']:mask[y0:y1,x0:x1]=True
                assert np.array_equal(np.array(a)[~mask],b[~mask])
                derived.append({'file':name,'outsideMaxDifference':0,'boxes':meta['changed']})
    assert len(native) == 41 and len(derived) == 3
    for height, groups in x['saves'].items():
        resolved={}
        for kind, source in groups.items():
            p=fixture_path(source['fixture'],'settled-mine.json' if kind=='L' else 'campaign-unreal.json')
            assert sha(p) == source['sha256']
            state=read(p)
            if 'payload' in state:state=json.loads(state['payload'])
            if 'state' in state:state=state['state']
            assert state['credits'] == source['credits']
            resolved[kind]=state
        a,b,c=resolved['P'],resolved['L'],resolved['C']
        assert b['economy']['ledger'][:len(a['economy']['ledger'])] == a['economy']['ledger']
        assert b['journal'][:len(a['journal'])] == a['journal']
        assert a['credits']==919 and b['credits']==2536 and c['credits']==839
        for s in resolved.values():
            ledger=s['economy']['ledger']
            assert sum(e['kind']=='kit_buy' for e in ledger)==1
            assert sum(e['kind']=='kit_install' for e in ledger)==1
            assert s['economy']['repair_kits']==0
        assert sum(e['kind']=='contract' for e in b['economy']['ledger'])==1
        assert sum(e.get('delta',0) for e in c['economy']['ledger'] if e['kind']=='crew_reserve')==-80
        saves[height]={'prefixLedger':True,'prefixJournal':True,'balances':{k:v['credits'] for k,v in resolved.items()},'singleKitEach':True}
    edges=0
    for key, state in data['states'].items():
        targets=list(state.get('on',{}).values())+list(state.get('redirect',{}).values())
        targets += [state[n] for n in ('next','reopen','esc') if n in state]
        targets += [v[1] for v in state.get('keys',{}).values()]
        for target in targets:
            assert target in data['states'],(key,target)
            assert data['money'][state['at']]['run'].startswith('派人') == data['money'][data['states'][target]['at']]['run'].startswith('派人'),(key,target)
            edges+=1
        if state.get('img'):
            for rel in data['img'][state['img']].values():
                assert rel in entries and (PKG/rel).is_file()
    assert not data['states']['t-crew-depart'].get('next')
    assert '未实测' in data['states']['t-crew-depart']['note']
    assert data['money']['l1']['credits']=='2536 CR'
    assert all(read(PKG/'data'/f)['passed'] for f in ('rr-check.json','html-check.json','rr-shots.json'))
    write(OUT/'resources.json',{'task':'MAIN365','passed':True,'package':str(PKG),'sha256sums':SHA,
          'files':63,'nativeImages':native,'derivedImages':derived,'syntheticSaveChecks':saves,
          'branchEdgesChecked':edges,'states':len(data['states']),
          'authorBuildTestsNotRerun':[170,116],'reason':'Builders write work/package; independent resource checks and browser rerun instead',
          'personalSaveAccessed':False,'packageModified':False,'gpuUsed':False})
    source=PKG/'source-main363/rr_shots.js'
    js=source.read_text(encoding='utf-8')
    needle='executablePath: EDGE, headless: true'
    assert js.count(needle)==1
    js=js.replace(needle,needle+", args: ['--disable-gpu', '--disable-gpu-compositing']")
    # Keep all assertions, but screenshots duplicate immutable source images and are unnecessary here.
    needle2="if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(needle2)==1
    js=js.replace(needle2,'// Exact static source frames already verified; avoid duplicate screenshots.')
    (OUT/'rr_shots_cpu.js').write_text(js,encoding='utf-8')
    write(OUT/'browser-source.json',{'path':str(source),'sha256':sha(source),'changes':['disable GPU','skip redundant screenshot copies'],'assertionsUnchanged':True})
    record(PKG,SHA)
    print(json.dumps({'passed':True,'files':63,'nativeImages':len(native),'derived':len(derived),'branchEdges':edges}))


if __name__=='__main__':main()

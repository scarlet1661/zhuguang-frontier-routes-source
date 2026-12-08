"""Read-only author resource acceptance. Never executes author builders."""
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

PKG = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main364'
SHA = '31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a'
PREV = PKG.with_name('staging-main363')
PREV_SHA = '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0'
OUT = LAB / 'Automation/Evidence/Session366'
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    entries = verify(PKG, SHA)
    previous = verify(PREV, PREV_SHA)
    assert len(entries) == 36 and len(previous) == 62
    x, data = read(PKG/'data/r4.json'), read(PKG/'data/session-states.json')
    for key in ('index', 'values', 'receipt'):
        assert sha(ROOT / x[key]['path']) == x[key]['sha256'], key
    index = {i['path']: i for i in read(ROOT/x['index']['path'])['images']}
    native, derived, reused, saves = [], [], [], {}
    for name, meta in x['images'].items():
        h = int(name.rsplit('-', 1)[1][:-4])
        p = PKG/'player'/name
        if 'ref' in meta:
            p = (PKG/meta['ref']).resolve()
            assert p.is_relative_to(PREV) and p.relative_to(PREV).as_posix() in previous
            assert sha(p) == meta['sha256']
            reused.append({'file':name,'source':str(p),'sha256':meta['sha256']})
        elif 'native' in meta:
            source = (ROOT / meta['native']).resolve()
            assert source.is_relative_to(LAB/'Automation/Evidence/ShippingAcceptance')
            assert sha(source) == sha(p) == meta['sha256']
            assert index[str(source)]['sha256'] == meta['sha256']
            assert index[str(source)]['scenario'] == meta['scenario']
            native.append({'file':name,'source':str(source),'sha256':meta['sha256'],'scenario':meta['scenario']})
        else:
            a = Image.open(PKG/'player'/meta['from']).convert('RGB')
            b = np.array(Image.open(p).convert('RGB'))
            if h == 720:
                assert np.array_equal(np.array(a.resize((1280,720),Image.Resampling.LANCZOS)),b)
                derived.append({'file':name,'method':'exact Lanczos resize','source':meta['from']})
            else:
                mask = np.zeros(b.shape[:2],bool)
                for x0,y0,x1,y1 in meta['changed']: mask[y0:y1,x0:x1] = True
                assert np.array_equal(np.array(a)[~mask],b[~mask])
                derived.append({'file':name,'outsideMaxDifference':0,'boxes':meta['changed']})
        assert Image.open(p).size == (h*16//9,h)
    assert (len(reused),len(native),len(derived)) == (30,15,3)
    for height, source in x['crewSaves'].items():
        p = ROOT/source['fixture']/'campaign-unreal.json'
        assert p.resolve() == p and p.is_relative_to(LAB/'Builds')
        assert p.parent.parent.parts[-2:] == ('Automation','Verification')
        assert re.fullmatch(r'save_package_[a-f0-9]{32}',p.parent.name)
        assert sha(p) == source['sha256']
        state = read(p)
        if 'payload' in state: state = json.loads(state['payload'])
        if 'state' in state: state = state['state']
        ledger = state['economy']['ledger']
        selected = [e for e in ledger if e['kind'] in ('kit_buy','kit_install','crew_reserve','crew_paid','contract')]
        assert state['credits'] == source['credits'] == 2456
        for kind in ('kit_buy','kit_install','crew_reserve','crew_paid','contract'):
            assert sum(e['kind']==kind for e in selected) == 1
        assert sum(e.get('delta',0) for e in selected if e['kind']=='crew_reserve') == -80
        assert sum(e.get('delta',0) for e in selected if e['kind']=='crew_paid') == 0
        assert sum(e.get('delta',0) for e in selected if e['kind']=='contract') == 1617
        assert sum(e.get('delta',0) for e in selected if e['kind']=='kit_buy') == -91
        assert state['economy']['repair_kits'] == 0
        takeover = '已接手抢修。' in json.dumps(state['journal'],ensure_ascii=False)
        assert takeover == (height=='1080')
        saves[height] = {'credits':2456,'kitBuy':91,'crewExpense':80,'crewPaidDelta':0,
                         'contract':1617,'realized':1617-91-80,'singleEach':True,
                         'playerTakeover':takeover,'source':str(p),'sourceSha256':source['sha256']}
    edges = 0
    for key, state in data['states'].items():
        targets = list(state.get('on',{}).values())+list(state.get('redirect',{}).values())+list(state.get('fails',{}).values())
        targets += [state[n] for n in ('next','reopen','esc') if n in state]
        targets += [v[1] for v in state.get('keys',{}).values()]
        for target in targets:
            assert target in data['states'],(key,target)
            assert data['money'][state['at']]['run'].startswith('派人') == data['money'][data['states'][target]['at']]['run'].startswith('派人'),(key,target)
            edges += 1
        if state.get('img'):
            for rel in data['img'][state['img']].values():
                p=(PKG/rel).resolve()
                assert p.is_relative_to(PKG) or p.is_relative_to(PREV)
                assert p.is_file()
    for start,end in [('t-unload','l-settled'),('t-crew-unload','c-ledger')]:
        assert data['states'][start]['on']['nav:账本'] == end
        assert data['states'][start]['cardActions'] == [['账本 5','nav:账本']]
    assert data['money']['l1']['credits']=='2536 CR' and data['money']['c6']['credits']=='2456 CR'
    assert len(data['states']) == 35
    assert all(read(PKG/'data'/f)['passed'] for f in ('r4-check.json','html-check.json','r4-shots.json'))
    write(OUT/'resources.json',{'task':'MAIN366','passed':True,'package':str(PKG),'sha256sums':SHA,
          'files':37,'previousFiles':63,'reusedImages':reused,'nativeImages':native,'derivedImages':derived,
          'syntheticSaveChecks':saves,'branchEdgesChecked':edges,'states':len(data['states']),
          'authorBuildTestsNotRerun':[110,135],'reason':'Builders write work/package; independent resource checks and browser rerun replace them',
          'personalSaveAccessed':False,'packageModified':False,'gpuUsed':False})
    source=PKG/'source-main364/r4_shots.js'
    js=source.read_text(encoding='utf-8')
    needle='executablePath: EDGE, headless: true'
    assert js.count(needle)==1
    js=js.replace(needle,needle+", args: ['--disable-gpu', '--disable-gpu-compositing']")
    needle2="if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(needle2)==1
    js=js.replace(needle2,'// Source images already byte-verified; no redundant screenshot copies.')
    (OUT/'r4_shots_cpu.js').write_text(js,encoding='utf-8')
    write(OUT/'browser-source.json',{'path':str(source),'sha256':sha(source),'changes':['disable GPU','skip redundant screenshots'],'assertionsUnchanged':True})
    record(PKG,SHA)
    print(json.dumps({'passed':True,'files':37,'reused':30,'native':15,'derived':3,'states':35,'branchEdges':edges}))


if __name__=='__main__': main()

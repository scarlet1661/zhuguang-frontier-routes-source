"""Read-only MAIN367 author package acceptance; never run its writing builders."""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from handoff import verify, record
from builds import write

PKG = ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main367'
SHA = '84ba378b5b41aa401ae6fd997c08ab953295bd54c2677c7b66a3b2e37b73e217'
OUT = LAB/'Automation/Evidence/Session369'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    entries = verify(PKG, SHA)
    assert len(entries) == 18
    inputs, refs, data = [read(PKG/n) for n in ('inputs.json','data/r7.json','data/session-states.json')]
    deps = {n: verify(PKG.with_name(n), refs[n]['sha256sums'])
            for n in ('staging-main363','staging-main364','staging-main366')}
    counts = {}
    images = []
    for name, info in refs['images'].items():
        dep = PKG.with_name(info['package'])
        p = (PKG/info['ref']).resolve()
        assert p.is_relative_to(dep) and p.relative_to(dep).as_posix() in deps[info['package']]
        assert sha(p) == info['sha256']
        h = int(name.rsplit('-',1)[1][:-4])
        assert Image.open(p).size == (h*16//9,h)
        counts[info['package']] = counts.get(info['package'],0)+1
        images.append(dict(name=name,path=str(p),sha256=info['sha256']))
    assert counts == inputs['frames'] and sum(counts.values()) == 62
    contract = inputs['receipt367']['contract']
    assert sha(ROOT/contract['path']) == contract['sha256']
    assert sha(LAB/'Docs/文案评审/玩家界面文案必读.md') == inputs['copyRules']
    source_contract = read(ROOT/contract['path'])
    assert all(sha(Path(s['path']))==s['sha256'] for s in source_contract['sourceSnapshot'])

    def targets(value):
        if isinstance(value, str): return [value]
        if isinstance(value, dict): return sum((targets(x) for x in value.values()), [])
        return []

    edges = 0
    for name, st in data['states'].items():
        ts = sum((targets(st.get(k,{})) for k in ('on','redirect','fails')), [])
        ts += [st[k] for k in ('next','nextFails','reopen','esc') if k in st]
        for t in ts:
            if t.startswith('last:'): t = data['lastDefault'][t[5:]]
            assert t in data['states'], (name,t)
            assert data['money'][st['at']]['run'].startswith('派人') == data['money'][data['states'][t]['at']]['run'].startswith('派人')
            edges += 1
        if st.get('img'):
            for rel in data['img'][st['img']].values():
                p = (PKG/rel).resolve()
                assert p.is_file() and any(p.is_relative_to(PKG.with_name(n)) for n in deps)
    assert 'hired' in data['states']['t-c-crew']['clears']
    assert data['states']['c-bypass-wfail']['on']=={'act:crewretry':'c-patched'}
    assert data['states']['c-taken-wfail']['on']=={'act:retry':'c-patched'}
    for n, st in data['states'].items():
        if n.endswith(('-fc','-fk')):
            assert not any('retry' in k for k in st.get('on',{})), n
    for n in ('r7-check.json','html-check.json','r7-shots.json'):
        assert read(PKG/'data'/n)['passed']
    OUT.mkdir(parents=True,exist_ok=True)
    write(OUT/'resources.json',dict(task='MAIN369',passed=True,package=str(PKG),sha256sums=SHA,
        files=len(entries)+1,dependencies={k:len(v)+1 for k,v in deps.items()},images=images,
        reusedByPackage=counts,states=len(data['states']),edges=edges,contract=contract,
        authorBuildChecksNotRerun=[84,259],reason='Writing builders excluded; independent identities and graph checks replace them.',
        sourceSnapshotUnchanged=True,packageModified=False,gpuUsed=False))
    source = PKG/'source-main367/r7_shots.js'
    js = source.read_text('utf8')
    old = 'executablePath: EDGE, headless: true'
    assert js.count(old)==1
    js = js.replace(old,old+", args: ['--disable-gpu','--disable-gpu-compositing']")
    old = "if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(old)==1
    js = js.replace(old,'// Do not duplicate immutable screenshots during behavioral checks.')
    (OUT/'r7_shots_cpu.js').write_text(js,'utf8')
    write(OUT/'browser-source.json',dict(path=str(source),sha256=sha(source),assertionsUnchanged=True,
        changes=['disable GPU','skip redundant image copies']))
    record(PKG,SHA)
    print(json.dumps(dict(passed=True,files=19,referencedImages=62,states=len(data['states']),edges=edges)))


if __name__=='__main__': main()

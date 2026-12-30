"""T0049 • compare 400 held-out faces across 16 arrival times plus four constraints.
Run after selecting the 443/444 programs. No UE client or private saves.
A fresh MSVC temp tree holds all objects, binaries and per-action logs.
"""
import os, subprocess, sys, tempfile
from pathlib import Path

VC = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC/14.44.35207'
SDK = Path(os.environ['ProgramFiles(x86)']) / 'Windows Kits/10'
V = '10.0.22621.0'


def build(rules, source, exe):
    env = {**os.environ, 'VSLANG': '1033',
           'LIB': os.pathsep.join(map(str, (VC / 'lib/x64', SDK / 'Lib' / V / 'ucrt/x64', SDK / 'Lib' / V / 'um/x64'))),
           'INCLUDE': os.pathsep.join(map(str, (VC / 'include', SDK / 'Include' / V / 'ucrt')))}
    exe = Path(exe).resolve()
    exe.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=exe.parent) as d:
        r = subprocess.run([str(VC / 'bin/Hostx64/x64/cl.exe'), '/nologo', '/utf-8', '/std:c++20', '/O2', '/W3', '/MT', '/I', str(Path(rules).resolve()), str(Path(source).resolve()), '/Fe' + str(exe), '/link', '/INCREMENTAL:NO'],
                           env=env, cwd=d, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    log = r.stdout.decode('mbcs', 'replace')
    if r.returncode or 'warning' in log:
        print(log[-3000:])
    r.check_returncode()
    return exe



import hashlib,json
def probe(p,source,old,trial):
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    with tempfile.TemporaryDirectory(dir=p) as td:
        d=Path(td)
        (d/'assay.h').write_bytes(source.encode('utf8'))
        cpp=d/'audit.cpp'
        cpp.write_bytes((b'#define PRIOR\n' if old else b'')+(p/'independent.cpp').read_bytes())
        cmd=build(d,cpp,d/'judge.exe')
        args=[str(cmd),'7021','100']
        def run():
            trial()
            data=subprocess.run(args,cwd=d,capture_output=True,check=True,timeout=150,creationflags=subprocess.CREATE_NO_WINDOW)
            trial()
            return data.stdout
        data=run()
        assert run()==data
        return data

def results(d,old):
    data={}
    origin={}
    moments={}
    one='baseline' if old else 'candidate'
    rows=(d/(one+'.txt')).read_text().splitlines()
    for v in rows:
        numbers=list(map(int,v.split()))
        assert len(numbers)==85
        lease,rock,test,port,need,grade,amount,ref=numbers[:8]
        holes=[numbers[x:x+11] for x in range(8,85,11)]
        assert all(v[5]==v[7]-v[6] for v in holes)
        key=(lease,rock)
        if key not in origin:origin[key]=holes
        assert [a[:5]for a in holes]==[a[:5]for a in origin[key]]
        if test>=16:continue
        maxby=lambda s:max(range(7),key=lambda i:s(holes[i]))
        product=maxby(lambda h:h[0]*h[1])
        pick={'echo':maxby(lambda h:h[0]),'width':maxby(lambda h:h[1]),'product':product}
        if not old:
            strong=maxby(lambda h:h[0] if h[2]>=need else -1)
            assert holes[strong][2]>=need
            # No metal readings or actual profits in the rule.
            window=(0,45,121,137)[port]+15*ref
            pick['notice']=strong if test*30+window<480 else product
        top=max(z[5] for z in holes)
        for k,l in pick.items():
            row=data.setdefault(k,dict(hits=0,income=0,best=0,decisions=0))
            row['hits']+=holes[l][5]==top
            row['income']+=holes[l][5]
            row['best']+=top
            row['decisions']+=1
    assert len(origin)==400 and all(r['decisions']==6400 for r in data.values())
    for row in data.values():
        row['percent']=round(row['hits']*100/row['decisions'],3)
        row['capture']=round(row['income']*100/row['best'],3)
    scenarios={};examples=[]
    for i in range(0,len(rows),20):
        states=[]
        for j,v in enumerate(rows[i:i+20]):
            line=list(map(int,v.split()));assert line[2]==j
            states.append([line[z] for z in range(13,85,11)])
        base=states[0]
        if len([x for x in base if x==max(base)])!=1:continue
        win=base.index(max(base))
        switches={}
        for opt,idx in {'60sec':14,'4units':16,'belt':17,'north':18,'haven':19}.items():
            u=states[idx];best=max(u)
            assert best>=u[win]
            cnt=scenarios.setdefault(opt,dict(test=0,changed=0,regret=0))
            cnt['test']+=1
            if best>u[win]:
                cnt['changed']+=1
                cnt['regret']+=best-u[win]
                switches[opt]=(u.index(best)+1,best,u[win])
        if '60sec' in switches and '4units' in switches and any(x in switches for x in ('belt','north','haven')):
            examples.append(dict(site=line[:2],buyer=line[3:8],normal=[win+1,base[win]],changed=switches))
    return {'choices':data,'reversals':scenarios,'examples':examples[:5]},origin
def compare_results(p):
    old,raw=results(p,True)
    now,nxt=results(p,False)
    assert set(raw)==set(nxt)
    assert all([row[:5] for row in raw[k]]==[row[:5]for row in nxt[k]] for k in raw)
    return {'first':7021,'count':100,'original':old,'updated':now,'seconds':[18,0,76,92],
            'same_face':True,'rerun':'two identical stdout streams per edition'}

PINS = {
    "independent.cpp": "167e7c7099794881bbf73ab33121be88c08d5f54f44d166544961ec559aee266",
    "baseline.h": "0fa882c1bb9865a633c0e76060d912d21a5b664d78af4487a2525673732818d6",
    "candidate.h": "bdd27680475c31b5ec6617ae6c5cd23f5e311c2b90882d499238ee4c75c3123d",
    "candidate.txt": "656521079a34c6791ca3a1438ad049697828e8a340e2eda130ae726cb5799980",
    "baseline.txt": "31d7b68608188a88f903d1a5773b0daa0421e7e436efe8854027158dce0c83c1"
}


def selected(version):
    source = Path(__file__).resolve().parents[3] / 'Automation/Evidence/K01FirstHaul'
    text = (source / f'crossing{version}-play/selection/WayfarerEconomy.h').read_text('utf-8-sig')
    start = '#ifndef ZG_ASSAY_1'
    assert text.count(start) == 1
    return start + text.split(start)[1].split('#endif', 1)[0] + '#endif\n'


def main():
    import shutil
    if not __debug__:
        raise RuntimeError('Enable all assertions')
    cpp = Path(__file__).with_name('assay_income444.cpp')
    assert hashlib.sha256(cpp.read_bytes().replace(b'\r\n',b'\n')).hexdigest() == PINS['independent.cpp']
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copyfile(cpp, root / 'independent.cpp')
        for old, name, n in ((True, 'baseline', 443), (False, 'candidate', 444)):
            rule = selected(n)
            assert hashlib.sha256(rule.encode()).hexdigest() == PINS[name + '.h']
            raw = probe(root, rule, old, lambda: None)
            assert len(raw.splitlines()) == 8000
            assert hashlib.sha256(raw).hexdigest() == PINS[name + '.txt']
            (root / (name + '.txt')).write_bytes(raw)
        proof = compare_results(root)
        choices = proof['updated']['choices']
        assert proof['original']['choices']['product']['capture'] > 99
        assert choices['notice']['capture'] > choices['product']['capture'] + 5
        assert all(scope['changed'] > 100 for scope in proof['updated']['reversals'].values())
        print(json.dumps(proof, ensure_ascii=False))


if __name__ == '__main__':
    main()

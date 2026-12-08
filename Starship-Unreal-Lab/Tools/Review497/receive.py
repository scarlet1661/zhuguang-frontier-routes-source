"""Read-only MAIN497 delivery identity and independent raw-node comparison."""
import sys,re,importlib.util,subprocess,shutil
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,W,ROOT,ART
E=L/'Automation/Evidence/Review497'
def main():
    h=read(W/'handoff-main497.json');reports=[]
    for key in ('main','backup'):
        row=h[key];p=ROOT/row['package'];assert sha(p/'SHA256SUMS.txt')==row['sha256sums']
        entries={}
        for line in (p/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
            m=re.fullmatch(r'([0-9a-f]{64})\s+\*?(.+)',line);assert m
            name=m[2].replace('\\','/');f=p/name
            assert '..' not in Path(name).parts and f.resolve().is_relative_to(p.resolve()) and sha(f)==m[1]
            entries[name]=m[1]
        assert {f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file()}==set(entries)|{'SHA256SUMS.txt'}
        reports.append(dict(package=str(p),sha256sums=row['sha256sums'],files=len(entries)+1,passed=True))
    p=W/'candidate-exterior-p0/source/k6_fbxio.py';s=importlib.util.spec_from_file_location('fbx497',p);raw=importlib.util.module_from_spec(s);s.loader.exec_module(raw)
    changes=[];package=W/'candidate-counter-material-p0'
    for name,row in read(package/'data/bindings.json')['pieces'].items():
        a=ROOT/row['source'];b=package/row['fbx'];assert sha(a)==row['sourceSha256'] and sha(b)==row['sha256']
        aa=dict(raw.walk(raw.read(a)['top']));bb=dict(raw.walk(raw.read(b)['top']));assert aa.keys()==bb.keys()
        d=[k for k in aa if aa[k].props!=bb[k].props]
        assert sorted(k.rsplit('/',1)[-1] for k in d)==sorted(['UV[0]','UVIndex[0]','Tangents[0]','Binormals[0]'])
        changes.append(dict(mesh=name,unchangedNodes=len(aa)-len(d),changed=d))
    E.mkdir(parents=True,exist_ok=True)
    ui=ROOT/h['backup']['package'];node=shutil.which('node');assert node
    run=subprocess.run([node,str(Path(__file__).with_name('adapter-check.js')),str(ui/'adapter.js')],capture_output=True,text=True,encoding='utf8',creationflags=subprocess.CREATE_NO_WINDOW)
    (E/'adapter-check.log').write_bytes((run.stdout+run.stderr).encode());assert run.returncode==0
    source=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';t=(source/'WayfarerInstrument225.h').read_text('utf8');r=(source/'WayfarerInterface225.cpp').read_text('utf8')
    assert 'S.Segment==TEXT("approach")&&S.Guide.Valid&&S.Guide.Kind==TEXT("berth")&&S.Eta<0' in t
    branch=r.split('if(F.State.InterstellarTransfer){',1)[1].split('}else if(F.State.StellarTransfer)',1)[0]
    assert 'R.Segment=TEXT("quantum")' in branch and 'R.Guide=' not in branch
    write(E/'cpu.json',dict(passed=True,packages=reports,rawDiff=changes,adapterIndependentChecks=True,instrumentFindings=dict(P1='Not reachable during interstellar: local berth requires approach + valid berth guide + Eta<0.',P2='Same mutually exclusive local-berth branch; live transfer uses explicit snapshot Distance=—.',sourceHashes={n:sha(source/n) for n in ('WayfarerInstrument225.h','WayfarerInterface225.cpp')}),installed=False,gpuVerified=False))
    print(dict(packages=reports,rawMeshes=len(changes),adapterPassed=True,instrumentAuthorCorrection='P1/P2 are unreachable, no production change.'))
if __name__=='__main__':main()

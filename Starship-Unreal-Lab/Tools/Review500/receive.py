"""Independent MAIN498 hashes, raw-node boundary and texture budget."""
import importlib.util,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,W,ROOT
from PIL import Image
E=L/'Automation/Evidence/Review500';P=W/'candidate-hall-material-p0'
def main():
    h=read(W/'handoff-main498.json');assert sha(P/'SHA256SUMS.txt')==h['main']['sha256sums']
    entries={}
    for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})\s+\*?(.+)',line);assert m
        n=m[2].replace('\\','/');p=P/n;assert p.resolve().is_relative_to(P.resolve()) and sha(p)==m[1];entries[n]=m[1]
    assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(entries)|{'SHA256SUMS.txt'}
    spec=importlib.util.spec_from_file_location('fbx500',W/'candidate-exterior-p0/source/k6_fbxio.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
    rows=[];b=read(P/'data/bindings.json')
    for n,r in b['pieces'].items():
        a=ROOT/r['source'];z=P/r['fbx'];assert sha(a)==r['sourceSha256'] and sha(z)==r['sha256']
        aa=dict(f.walk(f.read(a)['top']));bb=dict(f.walk(f.read(z)['top']));assert aa.keys()==bb.keys()
        changed=[k for k in aa if aa[k].props!=bb[k].props]
        assert sorted(k.rsplit('/',1)[-1] for k in changed)==sorted(['UV[0]','UVIndex[0]','Tangents[0]','Binormals[0]'])
        rows.append(dict(mesh=n,changed=changed))
    textures=[]
    for n,r in b['textures'].items():
        p=P/r['file'];assert sha(p)==r['sha256']
        with Image.open(p) as im:
            assert im.size==(1024,1024) and im.mode in ('RGB','RGBA')
            if n.endswith('ORM'):assert im.getchannel('B').getextrema()==(0,0)
            textures.append(dict(name=n,size=list(im.size),mode=im.mode))
    assert len(textures)==2 and b['newInstances']==2
    write(E/'cpu.json',dict(passed=True,sha256sums=sha(P/'SHA256SUMS.txt'),files=len(entries)+1,meshes=rows,textures=textures,
       supplyBlankDecision='Keep current private blank until real view demonstrates a problem.',signageReview='No incorrect existing text. New two-word industrial guidance is a separate authorized main task.',installed=False,gpuVerified=False))
    print(dict(passed=True,files=len(entries)+1,privateMeshes=2,newTextures=2))
if __name__=='__main__':main()

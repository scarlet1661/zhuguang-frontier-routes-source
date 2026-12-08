"""MAIN500 sign-only frozen delivery: independent raw identity and budget."""
import importlib.util,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,W,ROOT
from PIL import Image
E=L/'Automation/Evidence/Review502';P=W/'candidate-guidance-p0'
def main():
    assert sha(P/'SHA256SUMS.txt')=='8824d38a0be0b58bfb228eea9cced2553ddd111c430f7ce38f4e361dea54f732'
    entries={}
    for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})\s+\*?(.+)',line);assert m
        n=m[2].replace('\\','/');q=P/n;assert q.resolve().is_relative_to(P.resolve()) and sha(q)==m[1];entries[n]=m[1]
    assert {q.relative_to(P).as_posix() for q in P.rglob('*') if q.is_file()}==set(entries)|{'SHA256SUMS.txt'}
    spec=importlib.util.spec_from_file_location('fbx502',W/'candidate-exterior-p0/source/k6_fbxio.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
    b=read(P/'data/bindings.json');rows=[]
    for n,r in b['pieces'].items():
        a=ROOT/r['source'];z=P/r['fbx'];assert sha(a)==r['sourceSha256'] and sha(z)==r['sha256']
        aa=dict(f.walk(f.read(a)['top']));bb=dict(f.walk(f.read(z)['top']));assert aa.keys()==bb.keys()
        changed=[k for k in aa if aa[k].props!=bb[k].props]
        assert sorted(k.rsplit('/',1)[-1] for k in changed)==sorted(['UV[0]','UVIndex[0]','Tangents[0]','Binormals[0]'])
        rows.append(dict(mesh=n,changed=changed))
    r=b['texture']['T_W06I_Signs_BC'];q=P/r['file'];assert sha(q)==r['sha256']
    with Image.open(q) as im:assert im.size==(512,256) and im.mode in ('RGB','RGBA')
    assert [r['text'] for r in b['pieces'].values()]==['泊位','交易']
    write(E/'cpu.json',dict(passed=True,sha256sums=sha(P/'SHA256SUMS.txt'),files=len(entries)+1,meshes=rows,texture=[512,256],authorFlagsUnchanged=True,installed=False,gpuVerified=False))
    print('MAIN500 frozen signs: hash/raw-node/texture boundary passed.',len(entries)+1)
if __name__=='__main__':main()

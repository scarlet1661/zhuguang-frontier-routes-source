"""Apply measured visibility to the author scope, then validate new documents only."""
import ast
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L=Path(__file__).resolve().parents[2]
A=L.parent/'Starship-Interior'
N=L/'Automation/Evidence/RockC579'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md

read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref=lambda p:dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))

contract=L/'Docs/ArtContracts/ART-WORLD-13-rockc-material-main579.json'
d=read(contract)
d['main']['minimumDelivery'][-1]='one normal-size approach CPU comparison pair (two images); optional seam diagram only when needed'
d['engineeringAcceptance'][1]='Same ordinary approach pose at 720/1080; four images maximum. Early 720 failure ends captures. Existing berth view has RockC fully outside frame; no new berth captures.'
d['visibilityDecision']='Source triangle projection places RockC at x388..714/y66..303 in 1080 approach. Berth projection is fully left of frame. Target localization is CPU projection, not native object-ID picking.'
write(contract,d)
v=read(N/'views.json')
for x in v['views']:
    x['requiredCapture']=x['state'].startswith('near-')
    if not x['requiredCapture']:x['reason']='RockC fully outside image; retained only to document why no repeat is requested.'
write(N/'views.json',v)
d['views']=ref(N/'views.json');write(contract,d)
p=N/'claude-prompt.txt';text=p.read_text('utf-8')
old='主看进近，靠泊只核接缝/重复；两组 CPU 前后最多四图，沿用低成本渲染、不做长片。'
new='仅用进近机位一组 CPU 前后两图；最新源几何投影证实靠泊机位看不到 RockC，禁止为此重渲或补拍。接缝用UV检查，必要时附局部诊断图，不当正常视距收益。沿用低成本渲染、不做长片。'
assert text.count(old)==1;p.write_bytes(text.replace(old,new).encode('utf-8'))
for path in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
    raw=path.read_bytes()
    old=md.crlf('主要交付一个完整局部材质样段及最多两组CPU对照。')
    new=md.crlf('主要交付一个完整局部材质样段及进近一组CPU对照。源几何投影已证实RockC不在靠泊画面内，取消靠泊重拍；工程只拍进近两档前后共4张。14个其它环境RockC实例维持原样。')
    assert raw.count(old)==1
    md.atomic_write(path,raw.replace(old,new,1),expected=raw)
prep=read(N/'preparation.json');prep.update(contract=ref(contract),views=ref(N/'views.json'),
    captureBudget=4,berthCaptureRemoved=True)
write(N/'preparation.json',prep)

# File identities are checked only for references newly assembled into this
# dispatch. This is not a rerun of frozen author, native or gameplay acceptance.
checked={}
def refs(x):
    if isinstance(x,dict):
        if set(('path','sha256'))<=x.keys():
            f=Path(x['path'])
            assert f.is_file(),f
            if str(f) not in checked:checked[str(f)]=sha(f)
            assert checked[str(f)]==x['sha256'],f
        for y in x.values():refs(y)
    elif isinstance(x,list):
        for y in x:refs(y)
refs(read(contract));refs(read(N/'views.json'))
for f in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md',L/'Docs/美术资源与优化清单.md'):
    raw=f.read_bytes();assert raw==md.crlf(raw),f
    if f.name!='美术资源与优化清单.md':
        assert raw.count('## MAIN579 · 单块 RockC 的条带材质替换'.encode())==1
        assert raw.count('MAIN578 发布收口 N578-04：'.encode())==1
for f in Path(__file__).parent.glob('*.py'):ast.parse(f.read_text('utf-8-sig'))
write(N/'document-check.json',dict(passed=True,references=checked,canonicalSharedMarkdown=True,
    duplicateDispatch=False,newGameRun=False,scope='New contract/reference/visibility checks only'))
print('MAIN579: four ordinary captures planned; invisible berth removed; %d unique references valid.'%len(checked))

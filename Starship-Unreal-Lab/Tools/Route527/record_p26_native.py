import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Route527';W=L.parent
sys.path.insert(0,str(L/'Tools'));from Workflow import shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=L/'Docs/ArtContracts/ART-SHIP-C03-forward-liner-main527-cpu-review.json';old=p.read_bytes();r=json.loads(old)
native=E/'p26-native/assets.json';reload=E/'p26-native/reload.json';v=json.loads(reload.read_bytes());assert v['passed'] and json.loads(native.read_bytes())['protectedUnchanged']
r.update(nativeImportPending=False,nativePassed=True,nativeEvidence=[dict(path=str(p0),sha256=sha(p0)) for p0 in (native,reload)],maxCornerErrorCm=v['maxCornerErrorCm'],gpuPending=True,installed=False)
assert p.read_bytes()==old;p.write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
note='''P26原生导入及重开已过：独立Inspection527/C03ForwardLiner，156三角、两UV、单槽P22私有材质、无碰撞；逐角点最大误差0.000102cm，法线误差在UE PackedNormal量化范围内，保护资产与主绑定SHA不变。首次被封包资源锁延后、未启动UE，锁释放后只执行一次导入和重开；不算作者返修。实拍及安装仍待，拟与P27一并审完整空间，避免为两个相邻内衬重复封包。P27 source目录已出现。

'''
for q in (L/'Docs/ArtRequests.md',W/'Starship-Interior/docs/并行开发.md'):md.insert_before(q,'## MAIN526 · 驾驶区最终配光与机头内衬收口',note,identity='P26原生导入及重开已过：独立Inspection527')
q=L/'Docs/美术资源与优化清单.md';a='右前超出P24范围的小缺口已派P26，待作者候选';b='P26已通过CPU与隔离原生、GPU待验；其范围外右前缺口已派独立P27侧内衬，待候选'
raw=q.read_bytes();aa=a.encode();bb=b.encode();assert raw.count(aa)==1
md.atomic_write(q,raw.replace(aa,bb,1),expected=raw)
print('P26 native evidence registered; installed/GPU stay false. P27 creation is in progress.')

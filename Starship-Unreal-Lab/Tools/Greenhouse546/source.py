import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];G=L.parent;P=G/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1/candidate-visible-sign-weight-p0';E=L/'Automation/Evidence/Greenhouse546'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-review.json').exists()
    identity='62ea0395b21564b396ea0857fa4b9dbf6ac136a56e191abe333273750b528f96';assert sha(P/'SHA256SUMS.txt')==identity
    files=[]
    for row in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        digest,name=row.split(None,1);name=name.lstrip('* ');p=P/name
        assert p.resolve().is_relative_to(P.resolve()) and sha(p)==digest,name
        files.append(name)
    sources=read(P/'data/sources.json');pins=[]
    for row in [sources['contract']]+sources['sources']:
        p=G/row['path'];actual=sha(p);pins.append(dict(path=row['path'],expected=row['sha256'],actual=actual,matches=actual==row['sha256']))
    assert all(x['matches'] for x in pins)
    mapping=read(P/'data/state-mapping.json');build=read(P/'data/build-report.json');parts=[]
    sys.path.insert(0,str(P/'source'));import k6_fbxio as k
    for key,item in mapping['assets'].items():
        src=P/item['fbx'];assert sha(src)==item['fbxSha256']
        doc=k.read(src);objects=next(n for n in doc['top'] if n.name=='Objects');geo=next(n for n in objects.kids if n.name=='Geometry')
        v=k.value(geo.one('Vertices').props[0]).reshape(-1,3);ix=k.value(geo.one('PolygonVertexIndex').props[0]);assert len(ix)==3*item['triangles'] and int((ix<0).sum())==item['triangles']
        rawBounds=[v.min(0).tolist(),v.max(0).tolist()]
        parts.append(dict(state=key,source=str(src),sourceSHA=sha(src),triangles=item['triangles'],name=src.stem,asset='/Game/Wayfarer/Greenhouse546/'+src.stem,rawBoundsMetres=rawBounds,expectedWorldBoundsCm=build['meshes'][key]['boundsWorldCm']))
    review=dict(passed=True,package=str(P),packageSHA=identity,files=len(files)+1,sources=pins,triangles=sum(x['triangles'] for x in parts),directlyInspectedCPUBoard=True,sourceAccepted=True,nativeVerified=False,gpuVerified=False,installed=False,notes=['Same variable font wght600, no outline dilation; old mounted-pose gate reused.','CPU board readable; counters in 配/复 at oblique 720 remain a native visual risk, no forced700 iteration.','Font/fill independent FreeType evidence reused, not claimed rerun.'],authorRework=False)
    write(E/'source-review.json',review);write(E/'inputs.json',dict(parts=parts,mapping=mapping,package=str(P),packageSHA=identity,material=mapping['assembly']['material']))
    block='''## MAIN546 · 温室加粗字形源验收与原生接入（Codex，2026-11-15）

Claude MAIN543 candidate-visible-sign-weight-p0 62ea0395已交：33文件/32哈希与契约来源匹配，四件2088面；CPU总表直接审阅，加粗后标题/三态清楚。1.45px最差笔画仍属约1.5px，配/复小字怀留普通720斜视确认；不要求700或重做挂点/展开遮挡。FreeType/填充证据按已交只读复用，未冒称引擎通过。

本轮四件隔离导入到/Game/Wayfarer/Greenhouse546，复用MI_label_wpart_02322、无新材质/贴图/碰撞/投影。核导入轴向、法线/绕序、局部尺寸与槽位，重开后再接现有economy.frontier.phase只读显示；首次加载/状态变化更新，缺失或未知隐藏，真实经济规则/存档不变。普通两档只核现有三个正常站位的可读性与船站遮挡，状态切换用真实经济函数驱动，不造替代规则。

桌面MAIN545已发布：麦穗五表面局部改善，颜色编码由工程纠正，不需作者重包。个人档/Unity/冻结包保持，无OS输入窗口。占用Tools/Greenhouse546、Greenhouse546证据及后续World/SurfaceArt定向接线。原量子背景观察仍未判缺陷，不凭截图名称改生产渲染。
'''
    for p in (L/'Docs/ArtRequests.md',G/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN545 · 麦穗贴图线性颜色编码纠正',block,identity='## MAIN546 · 温室加粗字形源验收与原生接入')
    print('Source accepted:',len(files)+1,'files,',len(pins),'source pins,',review['triangles'],'triangles.')
if __name__=='__main__':main()

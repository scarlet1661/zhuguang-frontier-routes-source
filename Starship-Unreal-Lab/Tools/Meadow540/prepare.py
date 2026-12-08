"""Extract only five reviewed FBX nodes, without re-exporting their data."""
import hashlib,json,sys
from pathlib import Path
from collections import Counter
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior'
P=A/'artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1'
E=L/'Automation/Evidence/Meadow540'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
sys.path.insert(0,str(P/'candidate-wall-skins-p0/source'));import k6_fbxio as K
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'inputs.json').exists(),'Reuse existing preparation'
    block='''## MAIN540 · 麦穗现装货运核心与墙皮原生接入（Codex，2026-11-15）

MAIN539 已完成两档普通航线/相机验收并更新桌面。继续长期第五阶段：复用 MAIN531 FreightCore 与 MAIN533 四块静态墙皮的源范围审阅，不重跑作者 CPU 渲染。只提取五个既有 FBX 节点，在隔离 Release382Assets 下导入、绑定两私有实例和共用两贴图、重开核对原生几何/槽/UV与法线；不全批导入百件，不覆盖共享源件。原生通过后再准备当前 C03 普通机位对照，收益通过才正式安装。保持灯光/曝光/几何/碰撞/航路/存档。

Claude MAIN538 光带软边与内墙可见挂点继续，未见冻结交付，不重复派工。工程占用 Tools/Meadow540 与 Meadow540 证据目录，隔离目录 /Game/Wayfarer/Meadow540。个人档不访问、Unity与冻结包保持，无OS窗口/输入；桌面539不变。
'''
    for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
        md.insert_before(p,'## MAIN539 · 雪鸮默认外视整船取景',block,identity='## MAIN540 · 麦穗现装货运核心与墙皮原生接入')
    names=['wpart_01464','wpart_01475','wpart_01480','wpart_01481','wpart_01483'];rows=[]
    for name in names:
        pkg=P/('candidate-current-surfaces-p0' if name==names[0] else 'candidate-wall-skins-p0')
        batch='batch_009' if name.endswith('1483') else 'batch_008';source=pkg/'fbx'/(batch+'.fbx')
        sums={n.lstrip('* '):s for s,n in (line.split(None,1) for line in (pkg/'SHA256SUMS.txt').read_text().splitlines())}
        assert sha(source)==sums['fbx/'+batch+'.fbx']
        doc=K.read(source);objs=next(n for n in doc['top'] if n.name=='Objects');cons=next(n for n in doc['top'] if n.name=='Connections')
        model=next(n for n in objs.kids if n.name=='Model' and K.value(n.props[1]).split(b'\0')[0].decode()==name)
        mid=K.value(model.props[0]);keep={mid};edges=[(n,[K.value(p) for p in n.props]) for n in cons.kids]
        keep.update(v[1] for _,v in edges if v[2]==mid)
        selected=[n for n in objs.kids if K.value(n.props[0]) in keep]
        assert Counter(n.name for n in selected)=={'Model':1,'Geometry':1,'Material':1}
        original=[(n.name,list(n.props),[(p,tuple(x.props)) for p,x in K.walk(n.kids)]) for n in selected]
        objs.kids=selected;cons.kids=[n for n,v in edges if v[1] in keep and (v[2] in keep or v[2]==0)]
        defs=next(n for n in doc['top'] if n.name=='Definitions');counts=Counter(n.name for n in selected);counts['GlobalSettings']=1
        defs.one('Count').props=[K.scalar('I',sum(counts.values()))]
        for node in defs.find('ObjectType'):node.one('Count').props=[K.scalar('I',counts[K.value(node.props[0]).decode()])]
        out=E/'input-fbx'/(name+'.fbx');out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(K.write_bytes(doc))
        reread=next(n for n in K.read(out)['top'] if n.name=='Objects')
        assert original==[(n.name,list(n.props),[(p,tuple(x.props)) for p,x in K.walk(n.kids)]) for n in reread.kids]
        geo=next(n for n in selected if n.name=='Geometry');pi=K.value(geo.one('PolygonVertexIndex').props[0]);faces=int((pi<0).sum())
        assert len(pi)==faces*3
        old='/Game/Wayfarer/Runtime/World/Meshes/'+batch+'_'+name;oldfile=L/('Content/'+old.removeprefix('/Game/')+'.uasset')
        rows.append(dict(id=name,source=str(source),sourceSHA=sha(source),extracted=str(out),extractedSHA=sha(out),objectPropertiesUnchanged=True,
            baseline=old,baselineSHA=sha(oldfile),candidate='/Game/Wayfarer/Meadow540/Meshes/SM_W07_'+name,triangles=faces,
            material='MI_W07_Meadow_FreightCore' if name==names[0] else 'MI_W07_Meadow_WallSkins'))
    textures=[]
    for param,suffix in [('BaseColor','BC'),('ORM','ORM')]:
        p=P/'candidate-current-surfaces-p0/textures'/('T_W07_FreightCore_'+suffix+'.png')
        textures.append(dict(param=param,path=str(p),sha256=sha(p),name=p.stem))
    write(E/'inputs.json',dict(task='MAIN540',parts=rows,textures=textures,sourceReviews=['Docs/ArtContracts/ART-WORLD-07-main533-source-review.json'],
        parent='/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior',installed=False,gpuVerified=False))
    print('Five nodes extracted with identical object properties; no artist data rewritten.')
if __name__=='__main__':main()

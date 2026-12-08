"""Only the new thin fixture / stair UV delta, plus a bounded next author stage."""
import sys,importlib.util
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior';P=A/'artifacts/gameplay-art/ART-SHIP-C03-playable-v1';E=L/'Automation/Evidence/Cabin483'
sys.path.insert(0,str(L/'Tools'));sys.path.insert(0,str(L/'Tools/Workflow'))
from Session370.capture import read,write,sha
from Workflow.handoff import verify
from Workflow import shared_markdown as md
packages={'candidate-p12-airlock-thin':'739808270d7446cd5de1fff8228a72b61068a8d4547eac2b70824b07af4fb491','candidate-p13-boarding-material':'bed28847b8f4559f076a49619e247b4b689f7d5f81a46900a32875f19a34d386'}
counts={n:len(verify(P/n,d))+1 for n,d in packages.items()}
s=importlib.util.spec_from_file_location('raw483',P/'candidate-p13-boarding-material/source/k6_fbxio.py');f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
rows=[]
for name in ('SM_C03_AirlockStair','SM_C03_AirlockStair_Lower'):
 old=P/'staging-p0/fbx'/f'{name}.fbx';new=P/'candidate-p13-boarding-material/fbx'/f'{name}.fbx'
 a,b=f.read(old),f.read(new);na,nb=dict(f.walk(a['top'])),dict(f.walk(b['top']))
 assert list(na)==list(nb) and a['version']==b['version'] and a['footId']==b['footId']
 changes=[]
 for path in na:
  x,y=na[path],nb[path];assert x.name==y.name and x.sentinel==y.sentinel
  if x.props!=y.props:
   assert path.endswith(('/LayerElementUV[0]/UV[0]','/LayerElementUV[0]/UVIndex[0]'));changes.append(path)
 assert len(changes)==2;rows.append(dict(mesh=name,oldSHA256=sha(old),newSHA256=sha(new),onlyUV0=True))
r=read(P/'candidate-p12-airlock-thin/data/instances.json')['instances'][0]
m=np.array(r['rotationMatrixColumnsXYZ']).T;q=np.array(r['quaternionXYZW']);x,y,z,w=q
qm=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
assert np.max(np.abs(m.T@m-np.eye(3)))<2e-6 and np.max(np.abs(m-qm))<3e-6
assert r['p11Light']['positionUECm']==[160,352,279.18] and r['p11Light']['directionUE']==[0,0,-1]
err=float(np.linalg.norm(m.T@(np.array(r['p11Light']['positionUECm'])-r['locationUECm'])-r['relativeToP11Light']['lightInFixtureLocalCm']));assert err<.002
write(E/'cpu.json',dict(passed=True,packages=packages,fileCounts=counts,rawFBX=rows,thinTransformErrorCm=err,sourceLightUnchanged=True,installed=False))
sources=[]
for pack,names in [('candidate-p2-lift-support-r1',['SM_C03_CargoLift_Carriage']),('staging-p0',['SM_C03_CargoLift_Platform']),('candidate-p1-mechanisms',['SM_C03_CargoLift_RampFore','SM_C03_CargoLift_RampAft','SM_C03_CargoLift_RampGround'])]:
 for n in names:
  p=P/pack/'fbx'/f'{n}.fbx';assert p.is_file();sources.append(dict(mesh=n,path=str(p),sha256=sha(p)))
contract=dict(task='MAIN483',sources=sources,output='candidate-p14-lift-material',editableSource='source-p14-lift-material',
 goal='At normal loading distance distinguish carrier structure, load-bearing surface and edge strips, matching P7/P8/P13 palette.',
 allowed=['UVMap UV/UVIndex only','one <=1024 BC/ORM atlas','<=3 private MI'],
 protected=['geometry','normals','UV1','slots/order','mechanisms','collision','eight support pieces','all frozen packages'],
 forbid=['text','emissive strips','fake seams','broad bright wear','long clips'],
 maximumAttempts=2,renderBudget='One normal loading before/after pair; stop without installing if no visible benefit.',
 backup='Same package: deck-aligned, extended and ground poses visible surfaces/seams; exact binding/rollback/memory.',
 cleanup='Only reproducible trial duplicates; retain sources/frozen packages/unique evidence/Unity/saves.')
cp=L/'Docs/ArtContracts/ART-SHIP-C03-lift-material-main483.json';assert not cp.exists();write(cp,contract)
block='''## MAIN483 · 气闸薄灯、登船材质增量验收与货梯材质派工（Codex，2026-11-12）

MAIN482作者薄灯73980827、登船材质bed28847已收到。只读SHA、两件FBX仅UV0变化、薄灯矩阵/四元数/相对灯位独立核对通过；P11灯位不移动。原生及实拍待验，不将CPU图作为通过。MAIN481/482九灯与P7-r1已经两档隔离实拍通过，P8在七盏局部灯强度×4后两档材质可辨；未改曝光。准备将新增验收合并到一次普通客户端发布，桌面仍MAIN480，未冒称已更新。

给Claude（已先发聊天完整提示词）：主任务仅货梯五件UV0与一套≤1024 BC/ORM、最多三种私有MI；滑架取p2-support-r1，平台取p0，三坡边取p1。沿P7/P8/P13色板区分承载面、包边、滑架，几何/机构/碰撞/八件支承不动，不添文字/发光/假缝。正常装卸视距前后两图，最多两次，无收益停止。备用同包三态可见面/接缝、绑定/回退/显存表。源与SHA见ART-SHIP-C03-lift-material-main483.json。P12薄灯/P13保持冻结，待明确问题再另目录修。

'''
for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):md.insert_before(p,'## MAIN482 · P12灯具与P7掉漆增量验收',block,identity='## MAIN483 · 气闸薄灯')
print(dict(passed=True,counts=counts,thinTransformErrorCm=err,contract=str(cp)))

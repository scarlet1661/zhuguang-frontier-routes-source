"""One engineering source correction: remove global albedo/roughness sine bands.

Frozen author files are inputs only. No new geometry, normals or render settings.
"""
import ast,os,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
from diagnose import L,E,A,read,write,sha,ref
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve

P=A/'ART-WORLD-14-belt-environment-v1/candidate-surface-p2'
O=E/'rock-band-fix';O.mkdir(exist_ok=True)
src=P/'source/s6_texture.py';s=src.read_text('utf8')
assert sha(src)==read(E/'rock-normal-probe-r2/review.json')['source']['sha256']
old1='TONE + ltone + 0.08 * (band - 0.5)'
new1='TONE + 0.0 * ltone + 0.0 * (band - 0.5)'
old2='- 0.03 * (band - 0.5), 0.70, 0.93)'
new2='- 0.0 * (band - 0.5), 0.70, 0.93)'
assert s.count(old1)==s.count(old2)==1
edited=s.replace(old1,new1).replace(old2,new2);ast.parse(edited)
output=O/'textures';assert not output.exists()
script=O/'s6_engineering_band_fix.py';assert not script.exists();script.write_bytes(edited.encode())
with reserve('texture',timeout=60), (O/'generate.log').open('wb') as log:
    r=subprocess.run([sys.executable,'-X','utf8','-B',str(script),str(output),str(P.parent/'candidate-surface-p1/textures')],
        cwd=L,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS,
        env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))
assert r.returncode==0
assert sha(src)==read(E/'rock-normal-probe-r2/review.json')['source']['sha256']
assert sha(output/'T_W14_RockFace_N.png')==sha(P/'textures/T_W14_RockFace_N.png')
oldbc=np.asarray(Image.open(P/'textures/T_W14_RockFace_BC.png'),dtype=np.float64)/255
newbc=np.asarray(Image.open(output/'T_W14_RockFace_BC.png'),dtype=np.float64)/255
linear=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
means=[linear(x).mean((0,1)).tolist() for x in (oldbc,newbc)]
assert max(abs(a-b) for a,b in zip(*means))<.001
oo=np.asarray(Image.open(P/'textures/T_W14_RockFace_ORM.png'));nn=np.asarray(Image.open(output/'T_W14_RockFace_ORM.png'))
assert np.array_equal(oo[:,:,0],nn[:,:,0]) and np.array_equal(oo[:,:,2],nn[:,:,2])
assert np.max(np.abs(oo[:,:,1].astype(int)-nn[:,:,1].astype(int)))<=4
# Source-generated maps only. The existing authored normal is reused, not imported again.
write(O/'source-review.json',dict(passed=True,source=ref(src),editedSource=ref(script),
    changes=[dict(before=old1,after=new1),dict(before=old2,after=new2)],
    albedoMeanLinearBeforeAfter=means,normalByteIdentical=True,aoAndMetallicByteIdentical=True,
    roughnessMaxByteChange=int(np.max(np.abs(oo[:,:,1].astype(int)-nn[:,:,1].astype(int)))),
    textures={n:ref(output/n) for n in ('T_W14_RockFace_BC.png','T_W14_RockFace_ORM.png')},
    basis=ref(E/'rock-normal-probe-r2/review.json'),
    geometryChanged=False,authorPackagesChanged=False,installed=False,gpuVerified=False,
    limit='One engineering correction of identified global sine bands. If no ordinary-view gain, stop; do not cycle other coefficients.'))
print('Generated one bounded source correction; Normal/AO/metallic unchanged, albedo mean preserved.')

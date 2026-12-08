"""Double-sided distances on re-opened Unreal triangles, never proxy links or AABBs."""
from collections import defaultdict
import ctypes
from itertools import combinations
import math
from pathlib import Path
import subprocess
import numpy as np
from common import OUT,PACKAGE,data,read,write,sha
from plan import MECH,PROBE,arm,pose

def native_function():
    out=OUT/"distance-tool";out.mkdir(parents=True,exist_ok=True)
    src=Path(__file__).with_name("triangle_distance.cpp")
    dll=out/("distance_"+sha(src)[:12]+".dll")
    if not dll.exists():
        vc=Path("C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/Common7/Tools/VsDevCmd.bat")
        # Compile in a task-owned directory, using a relative source name even on non-ASCII workspace paths.
        (out/"distance.cpp").write_bytes(src.read_bytes())
        assert vc.is_file(),vc
        (out/"build.cmd").write_text(f'@echo off\ncall "{vc}" -arch=x64 -host_arch=x64 >nul\nif errorlevel 1 exit /b 1\ncl /nologo /std:c++17 /O2 /EHsc /LD distance.cpp /link /OUT:{dll.name}\n',encoding="ascii")
        subprocess.run(["cmd.exe","/d","/c","build.cmd"],cwd=out,check=True)
    fun=ctypes.CDLL(str(dll)).nearest
    dense=np.ctypeslib.ndpointer(dtype=np.float64,ndim=3,flags="C_CONTIGUOUS")
    ip=ctypes.POINTER(ctypes.c_int)
    fun.argtypes=[dense,ctypes.c_int,dense,ctypes.c_int,ip,ip];fun.restype=ctypes.c_double
    def distance(a,b):
        i,j=ctypes.c_int(),ctypes.c_int()
        d=fun(a,len(a),b,len(b),ctypes.byref(i),ctypes.byref(j))
        return d,i.value,j.value
    # Independent skew, parallel and intersecting triangles, in cm.
    a=np.array([[[0,0,0],[3,0,0],[0,3,0]]],float)
    assert abs(distance(a,a+[0,0,2])[0]-2)<1e-9
    assert distance(a,np.array([[[1,1,-1],[1,1,1],[2,1,0]]],float))[0]==0
    return distance

def transform(tri,m):
    return np.ascontiguousarray(tri@m[:3,:3].T+m[:3,3])

def ray(tris,start,direction):
    e=tris[:,1]-tris[:,0];f=tris[:,2]-tris[:,0];d=np.asarray(direction)
    h=np.cross(d,f);det=np.einsum("ij,ij->i",e,h)
    valid=np.abs(det)>1e-8
    q0=start-tris[:,0];q=np.cross(q0,e)
    inv=np.divide(1,det,out=np.zeros(len(det)),where=valid)
    u=np.einsum("ij,ij->i",q0,h)*inv;v=(q@d)*inv;t=np.einsum("ij,ij->i",f,q)*inv
    ok=valid&(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)&(t>=0)
    return np.unique(t[ok].round(4))

def source_parts(tris):
    d=np.load(PACKAGE/"data/pieces.npz")
    bypart=defaultdict(list);pointpieces=defaultdict(lambda:defaultdict(set))
    i=0
    for name,piece,n in zip(d["part"],d["piece"],d["n"]):
        p=d["pts"][i:i+n];i+=n;bypart[name].append(p)
        if name in PROBE["movingParts"]:
            for v in p:pointpieces[name][tuple(np.round(v,2))].add(str(piece))
    # Independent check of import axes, scale, pivot and handedness over all submitted parts.
    errs={}
    for name,mesh in tris.items():
        source=np.unique(np.concatenate(bypart[name]),axis=0)
        target=np.unique(mesh.reshape(-1,3),axis=0)
        def directed(a,b):
            return max(np.sqrt(((g[:,None]-b[None,:])**2).sum(axis=-1).min(axis=1)).max() for g in np.array_split(a,max(1,len(a)//100)))
        errs[name]=max(directed(source,target),directed(target,source))
    labels={}
    for name in PROBE["movingParts"]:
        labels[name]=[]
        for t in tris[name]:
            s=[pointpieces[name].get(tuple(np.round(v,2)),set()) for v in t]
            u=set.intersection(*s)
            labels[name].append("/".join(sorted(u)) if u else "triangle "+str(len(labels[name])))
    return errs,labels

def run():
    raw=read(OUT/"native-geometry.json")
    tris={k:np.ascontiguousarray(np.array(r["points"])[np.array(r["indices"]).reshape(-1,3)]) for k,r in raw.items()}
    errs,labels=source_parts(tris)
    alltri=np.concatenate(list(tris.values()))
    nose=ray(tris["SM_TL26_Hull_Crew"],np.array([1400,-270,85]),[-1,0,0])
    top=ray(alltri,np.array([300,330,520]),[0,0,-1])
    profile=tris["SM_TL26_Hull_Sample"].reshape(-1,3)
    # Axis y=330 is a virtual centre: read the symmetric pressure-hull end section.
    ring=profile[np.abs(profile[:,0]-650)<.03,1]
    axis=dict(nose=[round(1400-float(nose.min()),3),-270,85],sampleAxis=[300,round(float((ring.min()+ring.max())/2),3),105],
              sampleAxisSectionX=650,sampleSectionSideY=[float(ring.min()),float(ring.max())],roofTop=[300,330,round(520-float(top.min()),3)])
    ramp=pose("boarding_ramp",1)
    foot=min((float(transform(tris[k],m)[:,:,2].min()),k) for k,m in ramp.items())
    ground=data("layout")["groundZ"]
    result=dict(source="reopened Unreal LOD0 section triangles",witnesses=axis,vertexSetMaxErrorCm=errs,
                ramp=dict(part=foot[1],bottomZ=foot[0],groundZ=ground,clearanceCm=foot[0]-ground))
    write(OUT/"geometry-progress.json",result)
    distance=native_function()
    moving=PROBE["movingParts"];coverName=MECH["port_cover"]["movingParts"][0]
    cover=transform(tris[coverName],pose("port_cover",1)[coverName])
    ranges=[];checked=set()
    for left,right in zip(PROBE["sequence"],PROBE["sequence"][1:]):
        if tuple(sorted((left,right))) in checked:continue
        checked.add(tuple(sorted((left,right))))
        start=np.array(PROBE["poses"][left]["angles"]);end=np.array(PROBE["poses"][right]["angles"])
        delivery={left,right}=={"approach","deliver"}
        steps=max(1,math.ceil(abs(end-start).max()/(.075 if delivery else .5)))
        stats={}
        for index,t in enumerate(np.linspace(0,1,steps+1)):
            matrices=arm(start+(end-start)*t)
            geo={k:transform(tris[k],m) for k,m in matrices.items()}
            pairs=list(combinations(moving,2))
            if delivery:
                geo[coverName]=cover;pairs.extend((k,coverName) for k in moving)
            for a,b in pairs:
                key=a.removeprefix("SM_TL26_")+" / "+b.removeprefix("SM_TL26_")
                d,i,j=distance(geo[a],geo[b])
                r=stats.setdefault(key,dict(minCm=1e20,contactSamples=0))
                if d<.00001:r["contactSamples"]+=1
                if d<r["minCm"]:
                    r.update(minCm=d,t=float(t),indices=[i,j],surfaces=[labels[a][i],labels[b][j] if b in labels else "outer cover"])
        # Hausdorff travel of any arm point from the nearest sampled pose.
        # 550 cm bounds all radial distances from the slew axis; remaining joints use absolute pitches.
        da=np.radians(abs(end-start))/(2*steps)
        travel=float(np.dot(da,[550,205,197,65]))
        ranges.append(dict(start=left,end=right,samples=steps+1,maxPointTravelCm=travel,pairs=stats))
        print(left,right,steps+1,flush=True)
    result["armSweep"]=ranges
    result["delivery"]=min((dict(pair=k,**v,continuousLowerBoundCm=max(0,v["minCm"]-r["maxPointTravelCm"])) for r in ranges if {r["start"],r["end"]}=={"deliver","approach"} for k,v in r["pairs"].items() if "PortCover" in k),key=lambda v:v["minCm"])
    write(OUT/"geometry.json",result)

if __name__=="__main__":run()

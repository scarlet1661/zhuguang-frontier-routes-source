"""Derive the pressed member from its original native copy. Artwork has a
second UV, named slots and a material graph: a re-export loses those."""
from project59 import HOST, REL, HERE, require, put, load, digest, json
import numpy as np

STEP='FirstHaulFrame'
FILE='Wayfarer/Meshes/batch_013_part_02460.uasset'
OLD='196fee48a96bed621f6654af94ccac9deae9a9c48f64f2fbc2a544c84ca1d26a'
SURVEY='fbb67813f95d2bcc71198a5d399e2f428ebedc9743a2aa3c9d67299867b9028b'
LINER='Wayfarer/Meshes/batch_010_part_01838.uasset'
ORIGINAL='522b9d7db87c6ffe3c41083fda90b8af29346e2640012bf809091e4866639468'
STRIP='ea6f269083d477b7fdebd438ef503b61e95bda6f9067e27f262f078eb40d7e32'
CORNERS=HOST/'Author/frame-cut.json'
REPORT=REL/'window-5.9.json'

def plugin(project):
    # Editor-only. Neither the plugin nor its code is in the player target.
    dest=HOST/'Plugins'/STEP
    desc=dict(FileVersion=3,Version=1,VersionName='1',EnabledByDefault=False,CanContainContent=False,
              Modules=[dict(Name=STEP,Type='Editor',LoadingPhase='Default',TargetAllowList=['Editor'])])
    entry=dest/(STEP+'.uplugin')
    put(entry,json.dumps(desc,indent=2)+'\n')
    project['Plugins'].append(dict(Name=STEP,Enabled=True,TargetAllowList=['Editor']))
    inputs=[entry]
    for ext in ('.Build.cs','.h','.cpp'):
        file=STEP+ext
        p=dest/'Source'/STEP/file
        put(p,(HERE/'editor_frame'/file).read_bytes())
        inputs.append(p)
    return {str(p.relative_to(HOST).as_posix()):digest(p)for p in inputs}

def trace(original,cut,hardware):
    """Only absent triangles are removed; keep all survivor corner attributes."""
    import rib_loft as r
    name=original.name
    require(name==cut.name==STEP_NAME and r.catalog()[name]['sha256']==SURVEY,'blank changed')
    require(len(original.idx)==1931 and original.slots==cut.slots==['mat_0239','mat_0237'],'uncertified post')
    require(np.array_equal(original.p,cut.p) and np.array_equal(original.pivot,cut.pivot),'moving a post')
    retained=np.zeros(len(original.idx),bool)
    i=0
    for j,t in enumerate(original.idx):
        if i<len(cut.idx) and np.array_equal(t,cut.idx[i]):
            retained[j]=True
            i+=1
    require(i==len(cut.idx) and (original.mat[~retained]==0).all(),'wrong material or cut')
    require(np.array_equal(original.n[retained],cut.n) and np.array_equal(original.mat[retained],cut.mat),'surface change')
    removed=original.xyz[~retained]
    require(len(removed)==142 and np.count_nonzero(removed.mean(1)[:,1]>0)==71,'wrong cap seats')
    # Positions in the existing asset are relative to its pivot, in cm.
    pts=np.vstack((removed,cut.xyz)).reshape(-1,3)-original.pivot
    from liner_seat import seat,LOWER
    from cladding import still
    originals=still()
    lining,measure=seat(originals)
    adjusted=next(o for o in hardware if o.name==LOWER)
    require(r.catalog()[LOWER]['sha256']==STRIP and len(adjusted.idx)==2547 and adjusted.slots==['mat_0202'],'liner')
    require(np.array_equal(adjusted.p,next(o for o in lining if o.name==LOWER).p) and
            len(measure['moves'])==21 and len(measure['trim'])==12 and measure['triangles']==28 and min(measure['minAfter'])>.045,'liner layout')
    data=json.dumps(dict(removed=len(removed),corners=pts.round(6).tolist(),source=SURVEY,liner=measure),
                    separators=(',',':'),allow_nan=False).encode()
    return data

STEP_NAME=FILE.split('/')[-1].split('.')[0]


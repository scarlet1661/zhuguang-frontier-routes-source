"""The second optical slide uses the approved pillow-view composition and a resident linear mask."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import shutil
import sys

import numpy as np
from PIL import Image
import berth_optics_client as base

game = base.game
root = base.OUT
out = root/"projection-focus"
parent = base.PRIVATE+"M_K01_BerthOptics"
slide = base.PRIVATE+"T_K01_BerthStarSlide"
span = (145.,120.)


def draw_slide():
    chart = game.read(root/"optics.json")
    cam = chart["camera"]
    def point(key):
        return np.asarray([float(n) for n in re.findall(r"[XYZ]=(-?[\d.]+)",cam[key])])
    def unit(v):
        return v/np.linalg.norm(v)
    eye = point("cameraLocal")
    f = unit(point("targetLocal")-eye)
    r = unit(np.cross((0,0,1),f))
    up = unit(np.cross(f,r))
    focal = 640/np.tan(np.radians(cam["fov"])/2)
    v,u = (np.indices((1024,1024),dtype="float32")+.5)/1024.-.5
    world = (np.array(chart["centre"])-eye+u[:,:,None]*span[0]*np.array(chart["axisU"])
             +v[:,:,None]*span[1]*np.array(chart["axisV"]))
    x = 640+focal*(world@r)/(world@f)
    y = 360-focal*(world@up)/(world@f)
    points = [(558,77,.65),(609,105,1.3),(707,87,.72),(794,122,1.1),
              (496,134,1.55),(455,207,.68),(673,171,.9),(834,181,.70),
              (769,237,1.1),(630,261,.72),(533,266,.80),(715,279,.75),
              (493,305,.75),(616,324,.92),(752,318,.70),(645,350,.60)]
    stars = np.zeros_like(x)
    for px,py,size in points:
        dist = (x-px)**2+(y-py)**2
        stars = np.maximum(stars,.94*np.exp(-dist/(2*size**2))+.08*np.exp(-dist/(2*(size*2.1)**2)))
    def arc(ax,ay,bx,by,cy):
        t = np.clip((x-ax)/(bx-ax),0,1)
        sy = (1-t)**2*ay+2*t*(1-t)*cy+t*t*by
        slope = 2*((1-t)*(cy-ay)+t*(by-cy))/(bx-ax)
        return np.hypot(x-(ax+t*(bx-ax)),(y-sy)/np.sqrt(1+slope*slope))
    dist = np.minimum(arc(496,134,630,261,243),arc(630,261,769,237,231))
    rr = np.hypot(x-630,y-261)
    arcs = (.81*np.exp(-.5*(dist/.63)**2)+.035*np.exp(-.5*(dist/1.57)**2))*np.clip((rr-5.5)/1.5,0,1)
    ring = .95*np.exp(-.5*((rr-5.)/.65)**2)
    rgb = np.uint8(np.rint(np.clip(np.dstack((arcs,stars,ring)),0,1)*255))
    assert max(rgb[0].max(),rgb[-1].max(),rgb[:,0].max(),rgb[:,-1].max())==0
    out.mkdir(exist_ok=True)
    tex = out/"T_K01_BerthStarSlide.png"
    Image.fromarray(rgb).save(tex)
    game.write(out/"plate.json",dict(span=span,previous=chart["span"],reference=cam,
               stars=points,ring=[630,261,5],sha256=game.digest(tex)))


def stage():
    draw_slide()
    script = Path(__file__).with_name("berth_star_focus_native.py")
    inputs = {p.name:game.digest(p) for p in [out/"plate.json",script]}
    if (out/"bundle/files.json").is_file():
        assert game.read(out/"inputs.json")==inputs
        return
    base.observe_stop_request()
    game.guard.idle(game.host)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/"authorization.json",0)
    base.exterior.OUT=out
    existing = base.exterior.dependencies({"ceiling":game.read(root/"optics.json")["asset"]})
    original = game.read(root/"native-ready.json")
    with ExitStack() as stack:
        stack.enter_context(base.exterior.stage(existing))
        for asset in (parent,slide):
            rel = base.exterior.relative(asset)
            dst = game.host/rel
            assert not dst.exists() and not (base.LAB/rel).exists()
            assert game.digest(root/"native"/rel)==original[rel.as_posix()]
            dst.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(root/"native"/rel,dst)
            stack.callback(dst.unlink,missing_ok=True)
        for phase in ("import","reopen"):
            env = dict(os.environ,WF_DECK_LAB=str(base.LAB),WF_OPTIC_FOCUS=str(out),WF_DECK_PHASE=phase,
                       WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
            idx=1
            while (out/f"slide-{phase}-{idx}.log").exists(): idx+=1
            with base.reserve("texture"):
                game.run_tool([str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                               "-script="+str(script),*game.guard.FLAGS],game.host,f"slide-{phase}-{idx}",out,env)
        assert game.read(out/"import.json")==game.read(out/"reopen.json")
        saved = {}
        for asset in (parent,slide):
            rel=base.exterior.relative(asset)
            target=out/"native"/rel
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(game.host/rel,target)
            saved[rel.as_posix()]=game.digest(target)
        game.write(out/"native-ready.json",saved)
        game.write(out/"inputs.json",inputs)
        game.write(out/"asset.json",dict(asset=parent,cookSinglePackageNoRefs=True))
        game.bundle(out,Path(parent[6:]),"K01BerthStarFocusCook",assets_only=True,extra_assets=[slide],
                    container_name="zzzzzzzzzzzzzzzzzzzzzzzzzK01BerthFocus_787_P")


def photos(height):
    final=out/"final"
    mounted=final/"mounted"
    mounted.mkdir(parents=True,exist_ok=True)
    rows={}
    for src in (base.mount(),out/"bundle"):
        for n,sha in game.read(src/"files.json").items():
            # Unreal assigns pak priority from the number preceding _P; both original
            # cook labels ended in 787. Keep the exact cooked bytes, give the revision priority.
            dest=n.replace("_787_P.","_788_P.") if src==out/"bundle" else n
            assert dest not in rows and game.digest(src/n)==sha
            if not (mounted/dest).is_file():
                os.link(src/n,mounted/dest)
            assert game.digest(mounted/dest)==sha
            rows[dest]=sha
    game.write(mounted/"files.json",rows)
    base.photos(height, upper_only=True, output=final, overlay=mounted, previous=out)
    pair=game.read(final/f"photos-ceiling-{height}.json")
    img=[np.asarray(Image.open(Path(pair[key]["dir"])/"pillow-up.png").convert("RGB"),dtype=np.int16) for key in ("before","after")]
    delta=np.max(np.abs(img[1]-img[0]),axis=2)
    points=game.read(out/"plate.json")["stars"]
    s=height/720.
    peaks=[int(delta[round((y-6)*s):round((y+6)*s)+1,round((x-6)*s):round((x+6)*s)+1].max()) for x,y,_ in points]
    assert sum(k>8 for k in peaks)>=14,("in-game star slide",height,peaks)
    if height==720:
        base.photos(height, output=final, overlay=mounted, previous=out)


if __name__=="__main__":
    if sys.argv[1]=="stage":
        stage()
    else:
        for height in sys.argv[1:]:
            photos(int(height))

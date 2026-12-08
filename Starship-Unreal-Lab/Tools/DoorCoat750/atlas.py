"""Map the approved C-03 enamel to the physical closing edges of the other door leaves."""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/DoorCoat750"
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1"
FRONT = LAB / "Automation/Evidence/DoorPaint749"
PRIVATE = "/Game/Wayfarer/DoorCoat750/"
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
import model


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def asset_file(name):
    return LAB / "Content" / (name.removeprefix("/Game/") + ".uasset")


def material_reference(name, prefix):
    paths = set(re.findall(rb"/Game/[A-Za-z0-9_/-]+", asset_file(name).read_bytes()))
    matches = [p.decode() for p in paths if p.rsplit(b"/",1)[-1].startswith(prefix.encode()) and p.decode()!=name]
    assert len(matches)==1, (name, matches)
    return matches[0]


def make_tile(width, height, kind, index, brush):
    # Centimetres along the leaf. v=1 is the mating edge on every part.
    v,u = (np.indices((312,312),dtype=float)+.5)/312
    x,y=u*width,(1-v)*height
    im=brush.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if index%2 else brush
    source=np.asarray(im.resize((312,312),Image.Resampling.LANCZOS),float)
    smoothed=np.asarray(im.resize((312,312),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(7)),float)
    lum=np.array([.2126,.7152,.0722])
    broad=smoothed@lum
    grain=.65*(broad-np.median(broad))+1.25*((source-smoothed)@lum)
    def rub(f, offset, span, depth, tilt):
        dx=x-f*width
        return np.exp(-(dx/span)**2-((y-offset-tilt*dx)/depth)**2)
    if kind=="cargo":
        marks=[(.19,9,13,3.1,.03),(.74,8,11,3.0,-.04),(.46,4,23,1.7,.015)]
    elif kind=="boarding":
        marks=[(.18,5.5,7.2,2.2,-.04),(.80,5.0,7.0,2.2,.035),(.57,2.8,12,1.1,0)]
    elif kind=="slider":
        marks=[(.23,3.2,11,1.7,.012),(.68,4.1,15,2.0,-.02),(.86,2.6,4.8,1.0,.05)]
    else:
        # Sparse galvanic contact and polished seating patches at the meeting seam.
        marks=[(.21+.013*(index%3),3.4,8,1.5,.025),(.72-.018*(index%3),3.0,11,1.3,-.018)]
    polish=np.maximum.reduce([rub(*mark) for mark in marks])
    edge_scan=np.asarray(im.crop((0,round(im.height*.935),im.width,im.height)).resize((312,36)),float)
    chip=np.clip(((edge_scan[:,:,0]-edge_scan[:,:,2])-np.median(source[:,:,0]-source[:,:,2])+3)/13,0,1)
    pattern=chip[(np.floor(y/0.72).astype(int)+index*3)%36,(np.floor(x/0.62).astype(int)+index*23)%312]
    nick=np.clip((polish*(.75+.65*pattern)-.56)*2.1,0,1)
    colour=np.stack((np.clip(.5+grain/34,0,1),polish,nick),axis=-1)
    return np.rint(colour*255).astype(np.uint8),int(np.count_nonzero(polish>.32))


def build():
    scene_file=LAB/"Content/Vessels/C03/bindings.json"
    scene=json.loads(scene_file.read_bytes())["scene"]
    meshes={r["id"]:r["path"].split(".")[0] for r in scene["meshes"]}
    jparts={p["id"]:p for mechanism in scene["jointMechanisms"] for p in mechanism["parts"]}
    entries=[("CargoDoor_Aft","candidate-p7-exterior-material","cargo"),("AirlockStair","candidate-p13-boarding-material","boarding"),
             ("AirlockInnerDoor","staging-p0","slider")]
    entries.extend((n.removeprefix("SM_C03_"),"candidate-p1-mechanisms-r1" if "_Nose_" in n else "candidate-p1-mechanisms","bay")
                   for n in sorted(jparts) if "_Door" in n)
    assert len(entries)==9
    enamel=FRONT/"source/Enamel-ImageGen.png"
    assert digest(enamel)==json.loads((FRONT/"finish/paint.json").read_bytes())["generatedSourceSHA256"]
    brush=Image.open(enamel).convert("RGB")
    atlas=np.full((1024,1024,3),[128,0,0],dtype=np.uint8)
    output=[]
    for i,(short,folder,kind) in enumerate(entries):
        name="SM_C03_"+short
        file=ART/folder/"fbx"/(name+".fbx")
        graph=model.source.batch_models(file)[name]
        faces=np.asarray(model.read_surface(graph,1,np.zeros(3)).faces)
        points=faces[:,:,:3]
        lo,hi=points.min((0,1)),points.max((0,1))
        # Frozen C-03 author FBXs contain ship centimetres already.
        assert np.all(hi-lo<380) and 50<max(hi-lo)<300,(name,lo,hi)
        centre=(lo+hi)/2
        if kind=="cargo":
            along,close,face=(1,0,0),(0,0,-1),(0,-1,0)
        elif kind=="boarding":
            along,close,face=(1,0,0),(0,0,1),(0,1,0)
        elif kind=="slider":
            slide=next(m for m in scene["mechanisms"] if m["id"]=="airlock_inner_door")["slideUECm"]
            assert slide==[-114.,0,0]
            along,close,face=(0,0,1),(1,0,0),(0,1,0)
        else:
            joint=jparts[name]
            assert np.allclose(joint["keys"][-1]["matrix"],np.eye(4))
            # The pivot is on the outside of each pair. The free edge faces the other leaf.
            side=1 if joint["pivot"][1]<centre[1] else -1
            along,close,face=(1 if i%2 else -1,0,0),(0,side,0),(0,0,-1)
        along,close=np.array(along,float),np.array(close,float)
        uv=np.stack((points@along,points@close),axis=-1)
        minima=uv.min((0,1)); width,height=uv.max((0,1))-minima
        origin=along*minima[0]+close*minima[1]
        normals=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
        facing=normals@face/np.maximum(np.linalg.norm(normals,axis=1),1.e-8)
        assert (facing>.7).any() and (facing<-.7).any(),name
        if kind=="boarding":
            classes=json.loads((ART/folder/"data/surfaces.json").read_bytes())["parts"][name]["faces"]
            ids=np.repeat([x["class"] for x in classes],graph["sizes"]-2)
            assert len(ids)==len(faces) and np.all(facing[ids=="outer"]>.7) and np.all(facing[ids=="tread"]<0)
        current=meshes[name]
        original=material_reference(current,"MI_")
        parent=material_reference(original,"M_")
        sx,sy=i%3*336,i//3*336
        tile,polished=make_tile(float(width),float(height),kind,i,brush)
        atlas[sy:sy+336,sx:sx+336]=np.pad(tile,((12,12),(12,12),(0,0)),mode="edge")
        output.append(dict(name=name,kind=kind,mesh=current,meshSHA256=digest(asset_file(current)),original=original,parent=parent,
            instance=PRIVATE+"MI_"+short,source=str(file),sourceSHA256=digest(file),
            origin=origin.tolist(),axisU=(along/width).tolist(),axisV=(close/height).tolist(),facing=list(face),
            atlas=[(sx+12.5)/1024,(sy+12.5)/1024,311/1024],bounds=[lo.tolist(),hi.tolist()],
            coatedFaces=int((facing>.7).sum()),oppositeFaces=int((facing<-.7).sum()),wearTexels=polished))
    dst=OUT/"T_C03_DoorCoat_Masks.png"
    OUT.mkdir(parents=True,exist_ok=True)
    Image.fromarray(atlas).save(dst)
    save_json(OUT/"coats.json",dict(doors=output,bindingsSHA256=digest(scene_file),sourceEnamel=str(enamel),sourceSHA256=digest(enamel),
        atlasSHA256=digest(dst),frontBundle=str(FRONT/"finish/bundle/files.json"),channels=["enamel pigment","contact burnish","primer and bare-metal nicks"]))
    print([(e["name"],e["coatedFaces"]) for e in output])


if __name__=="__main__":
    build()

"""Unique cotton UV panel on the approved sculpt. Retain its complete 3-D shape.

The photographed second pass calibrates the response of the cabin light.
Medium-frequency fold details guide bounded tangent normals. Base colour is
generated from yarn alone; the review picture is never projected at runtime.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

BED = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy"
FIT = BED/"turned-back-b/pillow-b-fit"
OUT = FIT.parent/"pillow-b-finish"


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)


def unwrap_and_measure():
    import bpy
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from pillow_b_fit import luminance, project, sample, soften, smooth
    from model import MIRROR, PILLOW

    geo = json.loads((FIT/"geometry.json").read_bytes())
    source = FIT/"K01-Bunk-Pillow-B.blend"
    assert sha256(source.read_bytes()).hexdigest()==geo["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    OUT.mkdir(exist_ok=True)
    short,long = geo["foldSculpt"]["chart"]
    ob = bpy.data.objects[PILLOW]
    points = np.array([p.co[:] for p in ob.data.vertices[:short*long]]).reshape(long,short,3)*MIRROR
    normals = np.array([p.normal[:] for p in ob.data.vertices[:short*long]]).reshape(long,short,3)*MIRROR
    u,v = np.meshgrid(np.linspace(0,1,225),np.linspace(0,1,337))
    xyz = sample(points,u*(short-1),v*(long-1))
    n = unit(sample(normals,u*(short-1),v*(long-1)))
    assert n[len(v)//2,len(v[0])//2,2]>.82
    du = np.gradient(xyz,axis=1)
    tangent = unit(du-n*(du*n).sum(axis=2,keepdims=True))
    bitangent = unit(np.cross(n,tangent))
    assert np.median((bitangent*np.gradient(xyz,axis=0)).sum(axis=2))>0
    proof = FIT/"shipping/1080/blanket-fold.png"
    ref = BED/"pillow-options-r1/B-slept-in.png"
    assert sha256(proof.read_bytes()).hexdigest()==json.loads((proof.parent/"captures.json").read_bytes())["images"][proof.name]
    px,py = project(xyz)
    target = luminance(ref)
    wanted = sample(target,(px-220)*target.shape[1]/896,(py-262)*target.shape[0]/504)
    observed = sample(luminance(proof),px,py)
    view = unit(np.array((215.,-99.,150.))-xyz)
    facing = (n*view).sum(axis=2)
    edge = np.minimum(np.minimum(u,1.-u)*48.9,np.minimum(v,1.-v)*79.6)
    mask = (edge>4.)&(facing>.40)
    matrix = np.concatenate((np.ones((*u.shape,1)),n),axis=2)[mask]
    y = observed[mask]
    weights = np.ones_like(y)
    for _ in range(4):
        c = np.linalg.lstsq(matrix*weights[:,None],y*weights,rcond=None)[0]
        weights = np.minimum(1.,4.5/np.maximum(.01,abs(y-matrix@c)))
    r = np.corrcoef(y,matrix@c)[0,1]
    assert r>.65,r
    light = c[1:]
    g = light-n*(n@light)[:,:,None]
    # Without a lighting response or with an uncertain outline, the normal
    # map falls back to ordinary yarn. No contribution from sky, walls or bed.
    valid = smooth((facing-.12)/.32)*smooth((edge-.43)/1.15)
    valid *= smooth((wanted-65.)/35.)
    residual = wanted-observed
    def weighted_blur(width):
        return soften(residual*valid,width)/np.maximum(.035,soften(valid,width))
    delta = weighted_blur(1.65)-.60*weighted_blur(29.)-.40*np.median(residual[mask])
    sensitivity = np.linalg.norm(g,axis=2)
    theta = np.clip(1.18*delta/np.maximum(sensitivity,22.),-.52,.50)*valid
    direction = unit(g)
    px_normal = (direction*tangent).sum(axis=2)*np.tan(theta)
    py_normal = (direction*bitangent).sum(axis=2)*np.tan(theta)
    np.savez_compressed(OUT/"sewn-panel.npz",x=px_normal.astype("f4"),y=py_normal.astype("f4"))

    # UV0 is the panel; the second authored UV set and every vertex and normal
    # stay unchanged. The fabric below the sewn edge uses an uncreased strip.
    for name,row in geo["assets"].items():
        mesh = bpy.data.objects[name].data
        uv = mesh.uv_layers[0]
        vertex_uv = []
        for j,p in enumerate(mesh.vertices):
            if name==PILLOW and j<short*long:
                tx,ty = .05+.90*(j%short)/(short-1),.04+.90*(j//short)/(long-1)
            else:
                x,y,_ = np.array(p.co)*MIRROR
                tx,ty = (x-98)/67,.957+.037*np.clip((y+285.)/91.,0,1)
            vertex_uv.append((tx,1-ty))
        for loop in mesh.loops:
            uv.data[loop.index].uv = vertex_uv[loop.vertex_index]
    scene = OUT/"K01-Bunk-Pillow-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    pivot = np.array(geo["assets"][PILLOW]["pivot"])
    witnesses = [dict(localCm=(points[j,i]-pivot).tolist(),
                      uv=[.05+.90*i/(short-1),.04+.90*j/(long-1)])
                 for i,j in ((15,89),(51,15),(60,78))]
    geo.update(sourceBlendSha256=sha256(source.read_bytes()).hexdigest(),
               blendSha256=sha256(scene.read_bytes()).hexdigest(),
               fibrePanel=dict(sourcePhotoSha256=sha256(proof.read_bytes()).hexdigest(),
                   conceptSha256=sha256(ref.read_bytes()).hexdigest(),lightFitCorrelation=round(float(r),4),
                   normalTiltDegrees=[round(float(np.rad2deg(theta.min())),2),round(float(np.rad2deg(theta.max())),2)],
                   greyModelSource=str(source),geometryUnchanged=True,uvWitnesses=witnesses))
    (OUT/"geometry.json").write_text(json.dumps(geo,indent=2),encoding="utf8")
    fbx = OUT/"fbx"
    fbx.mkdir(exist_ok=True)
    for name,row in geo["assets"].items():
        obj = bpy.data.objects[name]
        pivot = np.asarray(row["pivot"])*MIRROR
        for p in obj.data.vertices:
            p.co = (np.array(p.co)-pivot)/100.
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(filepath=str(fbx/(Path(row["asset"]).name+".fbx")),use_selection=True,
                                 object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("B cotton panel",geo["fibrePanel"],flush=True)


def textures():
    from PIL import Image

    w,h = 1024,2048
    rand = np.random.default_rng(776)
    with np.load(OUT/"sewn-panel.npz") as field:
        def stretch(key):
            image = Image.fromarray(field[key])
            arr = np.zeros((h,w),dtype=np.float32)
            x1,x2,y1,y2 = round(.05*w),round(.95*w),round(.04*h),round(.94*h)
            arr[y1:y2,x1:x2] = np.asarray(image.resize((x2-x1,y2-y1),Image.Resampling.BICUBIC))
            return arr
        nx,ny = stretch("x"),stretch("y")
    specs = np.empty((h,w,3),dtype=np.uint8)
    normals = np.empty_like(specs)
    # Slightly irregular individual yarns. Use a unique panel and give the
    # weave mips; near the wall there is no second, repeating plaid pattern.
    warp_tone = rand.normal(size=480)
    weft_tone = rand.normal(size=678)
    u = ((np.arange(w)+.5)/w-.05)/.90
    tau = 2*np.pi
    for row in range(0,h,128):
        v = (((np.arange(row,row+128)+.5)/h-.04)/.90)[:,None]
        wx = 442*u+.16*np.sin(tau*(3*u+4.2*v))+.16*np.sin(tau*(8*v-3*u))
        wy = 620*v+.18*np.sin(tau*(5.4*u-7*v))+.07*np.cos(tau*(12*u+5*v))
        warp,weft = np.cos(tau*wx),np.cos(tau*wy)
        over = .5+.5*np.tanh(2.*np.cos(np.pi*wx)*np.cos(np.pi*wy))
        yarn = warp*over+(1-over)*weft
        slub = warp_tone[np.floor(wx+.5).astype(int)%len(warp_tone)]*over
        slub += weft_tone[np.floor(wy+.5).astype(int)%len(weft_tone)]*(1-over)
        noise = rand.normal(size=yarn.shape)
        # Only dyed fibres and the real double fabric at the sewn edge affect
        # base colour. Room lighting and concept luminance are absent here.
        edge = np.minimum(np.minimum(u,1-u)*48.9,np.minimum(v,1-v)*79.6)
        join = 3.7*np.exp(-((edge-.38)/.18)**2)
        dye = 7.8*yarn+2.1*slub+1.65*noise-join
        specs[row:row+128] = np.uint8(np.clip(np.rint(np.array((139.,136.,132.))+dye[:,:,None]),0,255))
        tx = nx[row:row+128]+.072*np.sin(tau*wx)*over
        ty = ny[row:row+128]+.072*np.sin(tau*wy)*(1-over)
        vec = unit(np.stack((tx,ty,np.ones_like(tx)),axis=2))
        normals[row:row+128] = np.uint8(np.rint((vec*.5+.5)*255))
    folder = OUT/"textures"
    folder.mkdir(exist_ok=True)
    Image.fromarray(specs).save(folder/"T_K01_PillowCotton_BC.png")
    Image.fromarray(normals).save(folder/"T_K01_PillowCotton_N.png")


if __name__=="__main__":
    if "--background" in sys.argv or "bpy" in sys.modules:
        unwrap_and_measure()
    else:
        textures()

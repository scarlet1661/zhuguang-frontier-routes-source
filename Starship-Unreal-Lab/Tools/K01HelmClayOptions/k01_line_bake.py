"""Bake the actual native footwell and left/right heel coatings for the private client."""
import bpy, hashlib, json, sys
from pathlib import Path
import numpy as np

dest=Path(sys.argv[sys.argv.index("--")+1]).resolve()
dest.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=1
scene.render.bake.use_selected_to_active=False
scene.render.bake.margin=1
scene.render.bake.normal_space="TANGENT"
scene.render.bake.normal_g="NEG_Y"

def sha(p):
    with p.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()

def save_map(key,source,domain,sz):
    x0,x1,y0,y1,z=domain
    me=bpy.data.meshes.new(key)
    me.from_pydata([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[],[(0,1,2,3)])
    me.update();uv=me.uv_layers.new(name="Ship planar")
    for i,xy in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=xy
    ob=bpy.data.objects.new(key,me);scene.collection.objects.link(ob)
    mat=bpy.data.materials[source].copy()
    me.materials.append(mat)
    tree=mat.node_tree
    p=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    output=next(n for n in tree.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
    emission=tree.nodes.new("ShaderNodeEmission")
    chan=tree.nodes.new("ShaderNodeCombineColor");chan.mode="RGB"
    chan.inputs[0].default_value=1
    for i,name in ((1,"Roughness"),(2,"Metallic")):
        prop=p.inputs[name]
        if prop.is_linked:tree.links.new(prop.links[0].from_socket,chan.inputs[i])
        else:chan.inputs[i].default_value=prop.default_value
    tex=tree.nodes.new("ShaderNodeTexImage")
    bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
    files={}
    for name,type_name,is_data in (("BaseColor","EMIT",False),("ORM","EMIT",True),("NormalDX","NORMAL",True)):
        im=bpy.data.images.new(key+"_"+name,sz,sz,alpha=False,is_data=is_data)
        if is_data:im.colorspace_settings.name="Non-Color"
        tex.image=im;tree.nodes.active=tex
        if name=="BaseColor":
            base=p.inputs["Base Color"]
            if base.is_linked:tree.links.new(base.links[0].from_socket,emission.inputs[0])
            else:emission.inputs[0].default_value=base.default_value
        if name=="ORM":tree.links.new(chan.outputs[0],emission.inputs[0])
        tree.links.new((p if name=="NormalDX" else emission).outputs[0],output.inputs["Surface"])
        bpy.ops.object.bake(type=type_name)
        im.filepath_raw=str(dest/(im.name+".png"))
        im.file_format="PNG";im.save()
        file=Path(im.filepath_raw)
        check=bpy.data.images.load(str(file),check_existing=False)
        if is_data:check.colorspace_settings.name="Non-Color"
        if list(check.size)!=[sz,sz]:raise ValueError("Incomplete texture "+key+name)
        px=np.empty(sz*sz*4,np.float32);check.pixels.foreach_get(px)
        colors=px.reshape(sz,sz,4)[::7,::7,:3]
        if name=="ORM" and (colors[:,:,0].min()<.98 or colors[:,:,1].max()-colors[:,:,1].min()<.035):
            raise ValueError("Invalid packed surface response "+key)
        if name=="NormalDX" and (colors[:,:,2].mean()<.57 or np.ptp(colors[:,:,0])<.012):
            raise ValueError("Invalid tangent normal "+key)
        files[name]={"file":file.name,"sha256":sha(file),"dimensions":[sz,sz]}
        bpy.data.images.remove(check);tex.image=None;bpy.data.images.remove(im)
    bpy.data.objects.remove(ob,do_unlink=True)
    return {"material":source,"domainHullCm":[x0,x1,y0,y1,z],"maps":files}

inputs=[("T_K01_Footwell","Pedal well | bonded charcoal phenolic grit",(773,845,-49,49,37.4),2048)]
for s,name in ((1,"Port"),(-1,"Starboard")):
    inputs.append(("T_K01_Heel"+name,"K01 pedals | worn heel slide "+str(s),(780.8,813.2,s*25-17,s*25+17,38.1),1024))
manifest={"sourceSHA256":sha(Path(bpy.data.filepath)),
          "mapping":"Ship hull coordinates in cm, unaffected by vessel movement. U=(X-Xmin)/(Xmax-Xmin); V from image top=(Ymax-Y)/(Ymax-Ymin). Sample BaseColor as sRGB. ORM and DirectX tangent normals are linear. Use true native geometry for the pressed heel channels.",
          "materials":[save_map(*args) for args in inputs]}
(dest/"footwell-surfaces.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")
bindings_path=dest.parent/"material-bindings.json"
bindings=json.loads(bindings_path.read_text(encoding="utf8"))
for row in manifest["materials"]:
    bindings[row["material"]]["bakedSurface"]={"manifest":"textures/footwell-surfaces.json",
                                                "maps":row["maps"],"domainHullCm":row["domainHullCm"]}
bindings_path.write_text(json.dumps(bindings,indent=2,ensure_ascii=False),encoding="utf8")

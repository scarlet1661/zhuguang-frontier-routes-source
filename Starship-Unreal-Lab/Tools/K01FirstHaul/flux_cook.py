"""Bake a single instanced station finish. The extra sheet is a private
light map of the current pier only; albedo and exposure stay independent."""
import sys,shutil
from kiln import HERE,OUT,digest,issue,load
from dock_finish import printwork

def inputs(base):
    folder=OUT/('illumination-'+base)
    paths=('flux_cook.py','yard_tiles.h','absorption.inl','quay_windows.inl','plating_editor.py','quay_cook.py','kiln.py','dock_finish.py')
    if base.startswith('crossing') and int(base[8:])>=107:paths+=('collector.inl',)
    material={k:digest(HERE/k) for k in paths}
    data=load(folder/'map.json')
    assert data['sha256']==digest(folder/'T_Shade.png')
    return {**material,'chart':digest(folder/'map.json'),'texture':data['sha256']}

def setup(host,base):
    import quay_cook
    setup=quay_cook.setup(host)
    shutil.copyfile(OUT/('illumination-'+base)/'T_Shade.png',host/'T_Shade.png')
    text=setup.read_text('utf8')
    def apply(needle,value):
        nonlocal text
        assert text.count(needle)==1,needle
        text=text.replace(needle,value)
    apply('sheet=texture(','''exposure=texture("T_Shade",U.TextureCompressionSettings.TC_EDITOR_ICON)
exposure.set_editor_property("mip_gen_settings",U.TextureMipGenSettings.TMGS_NO_MIPMAPS)
exposure.set_editor_property("filter",U.TextureFilter.TF_BILINEAR)
exposure.set_editor_property("address_x",U.TextureAddress.TA_CLAMP)
exposure.set_editor_property("address_y",U.TextureAddress.TA_CLAMP)
assert lib.save_loaded_asset(exposure,False)
sheet=texture(''')
    apply('used=params','''ink=node(U.MaterialExpressionTextureObject,-1460,845,
    texture=exposure,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
tile=node(U.MaterialExpressionVertexColor,-1173,835)
transfer=node(U.MaterialExpressionCustom,-991,820,code=(root/'exposure.hlsl').read_text(encoding='utf8'),
    output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,
    inputs=[inc(k) for k in ('PlateAddress','Digits','Field','Dim','Limits')])
link(tile,transfer,'PlateAddress')
link(tile,transfer,'Digits','A')
link(ink,transfer,'Field')
link(pt,transfer,'Dim')
link(extent,transfer,'Limits')
params['Pool']=transfer
used=params''')
    apply('return float4(result,clamp(finish,.21,.94));','''
  // The dark contact has a short profile. Do not dirty bare sky metal.
  float relief=smoothstep(.055,.985,Pool.r);
  float contact=lerp(.246,1.,relief);
  float oxide=1.-relief;
  result*=contact;
  result+=result*oxide*float3(.087,.026,-.015);
  return float4(result,clamp(finish+oxide*.098,.21,.94));''')
    apply("'LampColour','ReturnLight'", "'LampColour','ReturnLight','Pool'")
    apply("(returnLight,'ReturnLight')", "(returnLight,'ReturnLight'),(transfer,'Pool')")
    (host/'exposure.hlsl').write_bytes((HERE/'absorption.inl').read_bytes())
    glass=host/'pane.hlsl'
    emission=glass.read_text('utf8').replace('return glow+addition;',"""
float3 spot=Pool.g*Pool.g*float3(3.75,1.97,.73)+Pool.b*Pool.b*float3(.87,1.86,2.44);
return glow+addition*lerp(.35,1.,Pool.r)+Finish.rgb*spot;""")
    if base.startswith('crossing') and int(base[8:])>=107:
        emission=(HERE/'collector.inl').read_text('utf8')+'\n'+emission
    glass.write_text(emission,'utf8')
    setup.write_text(text,'utf8')
    return setup

def run(base):
    issue('diffuse-'+base,988,'FirstHaulPlating','FIRST_HAUL_PLATING',lambda:inputs(base),lambda p:setup(p,base),
          ('T_Rolled','T_Peel','M_Structural','T_Shade'),
          dict(asset='/Game/FirstHaulPlating/M_Structural',sheetUV=3,chartBase=base))
if __name__=='__main__':run(sys.argv[1])

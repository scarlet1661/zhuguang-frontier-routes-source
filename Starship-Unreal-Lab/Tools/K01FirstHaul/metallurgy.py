"""Cook the registered station survey, with a resolved frame and a high bank."""
import sys
from kiln import HERE,OUT,digest,issue,load
import flux_cook

def inputs(base):
    extra=('indirect.inl','laminate.inl','hems.inl','metallurgy.py','quay_bank.py')
    return {**flux_cook.inputs(base),**{k:digest(HERE/k) for k in extra}}

def setup(host,base):
    script=flux_cook.setup(host,base)
    text=script.read_text('utf8')
    def change(a,b):
        nonlocal text
        if text.count(a)!=1:raise ValueError(a)
        text=text.replace(a,b)
    change('exposure.set_editor_property("mip_gen_settings"','''exposure.set_editor_property("compression_no_alpha",False)
exposure.set_editor_property("mip_gen_settings"''')
    change("output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,\n    inputs=[inc(k) for k in ('PlateAddress'",
           "output_type=U.CustomMaterialOutputType.CMOT_FLOAT4,\n    inputs=[inc(k) for k in ('PlateAddress'")
    i=text.index('  // The dark contact')
    end=text.index('return float4(result,clamp(',i)
    end=text.index(';',end)+1
    text=text[:i]+(HERE/'laminate.inl').read_text('utf8')+text[end:]
    change("assert me.connect_material_property(normal,'RGB',U.MaterialProperty.MP_NORMAL)",'''hems=node(U.MaterialExpressionCustom,-272,555,code=(root/'hems.hlsl').read_text(encoding='utf8'),
    output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,
    inputs=[inc(k) for k in ('CentreCm','LimitsCm','Grain')])
link(normal,hems,'Grain','RGB')
link(pt,hems,'CentreCm')
link(extent,hems,'LimitsCm')
wire(hems,U.MaterialProperty.MP_NORMAL)''')
    (host/'hems.hlsl').write_bytes((HERE/'hems.inl').read_bytes())
    (host/'exposure.hlsl').write_bytes((HERE/'indirect.inl').read_bytes())
    glass=host/'pane.hlsl'
    g=glass.read_text('utf8')
    i=g.index('float3 spot=Pool')
    g=g[:i]+"""float3 spot=Pool.g*Pool.g*float3(4.27,2.17,.64)+Pool.b*Pool.b*float3(.93,2.22,2.84);
float above=Pool.a*Pool.a;
// Ray-traced solar bounce, low directional fill from the opposite side.
float3 daylight=Finish.rgb*above*float3(.63,.54,.411);
return glow+addition*lerp(.29,.93,Pool.r)+Finish.rgb*spot+daylight;"""
    glass.write_text(g,'utf8')
    script.write_text(text,'utf8')
    return script

def run(base):
    issue('diffuse-'+base,988,'FirstHaulPlating','FIRST_HAUL_PLATING',lambda:inputs(base),lambda p:setup(p,base),
          ('T_Rolled','T_Peel','M_Structural','T_Shade'),
          dict(asset='/Game/FirstHaulPlating/M_Structural',sheetUV=3,chartBase=base))
if __name__=='__main__':run(sys.argv[1])

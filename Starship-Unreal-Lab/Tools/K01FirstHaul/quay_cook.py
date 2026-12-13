"""Plated structures with two-colour bounce and parallax behind selected panes."""
from kiln import HERE, digest, issue
from dock_finish import printwork

def inputs():
    return {k:digest(HERE/k) for k in ('quay_cook.py','quay_windows.inl','kiln.py','plating_editor.py','dock_finish.py')}

def setup(host):
    (host/'IsolatedPlating').write_text('988')
    printwork(host)
    base=(HERE/'plating_editor.py').read_text('utf8')
    mark='wire(glow,U.MaterialProperty.MP_EMISSIVE_COLOR)'
    assert base.count(mark)==1
    new="""
returnLight=node(U.MaterialExpressionTextureCoordinate,-1170,1131,coordinate_index=3)
glass=node(U.MaterialExpressionCustom,-515,942,code=(root/'pane.hlsl').read_text(encoding='utf8'),
    output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,
    inputs=[inc(k) for k in ('CentreCm','LimitsCm','Finish','LampColour','ReturnLight')])
for src,n in ((pt,'CentreCm'),(extent,'LimitsCm'),(coat,'Finish'),(glow,'LampColour'),(returnLight,'ReturnLight')):
    link(src,glass,n)
wire(glass,U.MaterialProperty.MP_EMISSIVE_COLOR)
"""
    (host/'pane.hlsl').write_bytes((HERE/'quay_windows.inl').read_bytes())
    script=host/'make_quay.py'
    script.write_text(base.replace(mark,new),'utf8')
    return script
if __name__=='__main__':
    issue('quay',988,'FirstHaulPlating','FIRST_HAUL_PLATING',inputs,setup,
          ('T_Rolled','T_Peel','M_Structural'),dict(asset='/Game/FirstHaulPlating/M_Structural',sheetUV=3))

"""K01 single freight room and moving cargo colour response, privately cooked."""
from pathlib import Path
import json,subprocess,sys,shutil
from kiln import HERE,OUT,digest,issue
from deck_fabrics import atlas
from dock_press import dies,report
R=OUT/'dockroom104'
ASSETS=('T_Dockwork','T_DockORM','T_Indicator','T_Issue','T_IssueORM','T_Lacquer','M_Issue','M_Dockwork','SM_FreightRoom','SM_HatchBar')
def inputs():
    return {n:digest(HERE/n)for n in ('dockwork_cook.py','deck_fabrics.py','dock_press.py','freight_finish.py','freight_editor.py')}
def form():
    R.mkdir(exist_ok=True)
    r=R/'pattern.json'
    h={n:v for n,v in inputs().items()if n not in ('dockwork_cook.py','freight_editor.py')}
    if r.exists():
        proof=json.loads(r.read_text('utf8'))
        if proof['source']==h and all(digest(R/n)==v for n,v in proof['exports'].items()):return proof
    assert not (R/'receipt.json').exists()
    exe=Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe')
    subprocess.run([str(exe),'-B',str(HERE.parent/'blender_budget.py'),'--background','--factory-startup','--disable-autoexec',
                    '--python-exit-code','1','--python',str(HERE/'dock_press.py'),'--',str(R)],
                  check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    atlas(R)
    data=dict(source=h,models={n:report(d)for n,d in dies().items()},exports={n+ext:digest(R/(n+ext)) for n in ASSETS if not n.startswith("M_")for ext in (['.png']if n.startswith('T_')else ['.fbx'])})
    r.write_text(json.dumps(data,indent=2),'utf8')
    return data

def setup(host):
    data=form();script=host/'dockwork.py';(host/'IsolatedDeck').write_text('981')
    for n in data['exports']:shutil.copyfile(R/n,host/n)
    # Share the known cm FBX settings with the press. Each die has its own
    # audited bounds. Both material networks must validate before import.
    text=(HERE/'freight_editor.py').read_text('utf8')
    start=text[:text.index("mat=tools.create_asset")].replace('FIRST_HAUL_PRESS','FIRST_HAUL_DECK').replace('IsolatedPressure','IsolatedDeck').replace('983','981').replace('FirstHaulPress','FirstHaulDeck')
    tail=text[text.index("    opts=U.FbxImportUI()"):].replace("[-25.,-half,0.,25.,half,top]","limits")
    mats="""
def node(kind,x,y,**opts):
    v=me.create_material_expression(mat,kind,x,y)
    for key,value in opts.items():v.set_editor_property(key,value)
    return v
def inputs(a,o,b,t):
    assert me.connect_material_expressions(a,o,b,t)
def prop(a,k,port):
    assert me.connect_material_property(a,k,port)
def vector(param,y,default):
    return node(U.MaterialExpressionVectorParameter,-990,y,parameter_name=param,default_value=U.LinearColor(*default))
def join(kind,x,y,left,right,first='',second=''):
    n=node(kind,x,y)
    inputs(left,first,n,'A');inputs(right,second,n,'B')
    return n
for freight in (True,False):
    mat=tools.create_asset('M_Issue' if freight else 'M_Dockwork',folder,U.Material,U.MaterialFactoryNew())
    assert mat
    mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_DEFAULT_LIT)
    colour=node(U.MaterialExpressionTextureSample,-950,-820,texture=sheet('T_Issue' if freight else 'T_Dockwork'),sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR)
    surface=node(U.MaterialExpressionTextureSample,-510,230,texture=sheet('T_IssueORM' if freight else 'T_DockORM',True),sampler_type=U.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mask=node(U.MaterialExpressionTextureSample,-1410,-410,texture=sheet('T_Lacquer' if freight else 'T_Indicator',True),sampler_type=U.MaterialSamplerType.SAMPLERTYPE_MASKS)
    for key,slot in [('R',U.MaterialProperty.MP_AMBIENT_OCCLUSION),('G',U.MaterialProperty.MP_ROUGHNESS),('B',U.MaterialProperty.MP_METALLIC)]:
        prop(surface,key,slot)
    if freight:
        p=node(U.MaterialExpressionConstant3Vector,-1030,-700,constant=U.LinearColor(1.,1.,1.,1.))
        for i,(field,ch)in enumerate([('Mould','R'),('Cuff','G')]):
            tone=vector(field,-392+255*i,(1.,1.,1.,1.))
            p=join(U.MaterialExpressionLinearInterpolate,-705+180*i,-542+125*i,p,tone)
            inputs(mask,ch,p,'Alpha')
        base=join(U.MaterialExpressionMultiply,-295,-411,colour,p,'RGB')
        prop(base,'',U.MaterialProperty.MP_BASE_COLOR)
    else:
        prop(colour,'RGB',U.MaterialProperty.MP_BASE_COLOR)
        glow=vector('Pilot',-112,(0.,0.,0.,1.))
        panel=join(U.MaterialExpressionMultiply,-470,-130,mask,glow,'B')
        prop(panel,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
    me.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
"""
    targets={k:v['bounds']for k,v in data['models'].items()}
    body=start+mats+'\nfor name,limits in '+repr(targets)+'.items():\n'+tail
    compile(body,str(script),'exec')
    script.write_text(body,'utf8')
    return script

if __name__=='__main__':
    data=form()
    if '--form' not in sys.argv:
        issue('dockroom104',981,'FirstHaulDeck','FIRST_HAUL_DECK',inputs,setup,ASSETS,data)

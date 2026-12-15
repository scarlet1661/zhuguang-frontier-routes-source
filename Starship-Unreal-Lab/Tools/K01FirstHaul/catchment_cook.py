"""Terrain and produce surface pass. Same sources for the player & reviewer."""
from kiln import HERE,digest,issue
import crop_press
FILES=('catchment_cook.py','crop_press.py','catchment_editor.py','floodplain.py','ValleyAir.hlsl')
ASSETS=('M_Farmland','M_Quarry','M_MineApron','M_RiverApron','M_Produce',
        'T_Alluvium','T_Escarpment','T_Shiji','T_Qinghe','T_Lamina','T_Rib','M_Convective','T_Banks','T_Vapour')
def inputs():return {key:digest(HERE/key)for key in FILES}
def name():
    import hashlib
    return 'tillage-'+hashlib.sha256(''.join(inputs().values()).encode()).hexdigest()[:12]
def setup(host):
    (host/'Surveying').write_text('973')
    for key,data in crop_press.surfaces().items():(host/(key+'.png')).write_bytes(data)
    (host/'ValleyAir.hlsl').write_bytes((HERE/'ValleyAir.hlsl').read_bytes())
    code=host/'catchment_editor.py'
    code.write_bytes((HERE/'catchment_editor.py').read_bytes())
    return code
def bake():
    py=HERE/'catchment_editor.py'
    compile(py.read_bytes(),str(py),'exec')
    issue(name(),973,'FirstHaulCatchments','FIRST_HAUL_PLANTS',inputs,setup,ASSETS,dict(assets=ASSETS))
if __name__=='__main__':bake()

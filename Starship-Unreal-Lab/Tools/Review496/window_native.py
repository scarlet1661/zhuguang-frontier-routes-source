"""Only the new MAIN496 window shell; reuse the completed MAIN495 imports."""
from pathlib import Path
exec((Path(__file__).parent/'assets.py').read_text('utf8').split("binding=read(")[0])
P=W/'candidate-window-p1';name='SM_W06_Industrial_TerminalWindow'
slots={'MI_W04_GreyStructure':'/Game/Industrial495/Materials/MI_W06_Industrial_Hull',
       'MI_W04_GreyDark':'/Game/Industrial495/Materials/MI_W06_Industrial_Frame',
       'MI_W04_GreyGlass':'/Game/World428/Materials/MI_W04_GreyGlass'}
mesh=import_mesh(P/'fbx'/f'{name}.fbx','/Game/Industrial495/Placed',name,slots,True)
old=load('/Game/Station434/Meshes/SM_W04_Hub_Terminal')
newg=geometry(mesh);oldg=geometry(old)
assert newg[0]==oldg[0]==312 and newg[2]==oldg[2]
assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(old,0)==1
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,triangles=312,geometryNormalsSlotsUnchanged=True,
    uvChannels=1,complexAsSimple=True,installed=False,gpuVerified=False)).encode())

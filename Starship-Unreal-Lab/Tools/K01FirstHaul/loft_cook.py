"""Same UVs, masks and tangent-space relief as the station workstand."""
from kiln import HERE,digest,issue
import alloy,sys
from millwork import LINES,index,printwork
def inputs(base):
    return {**alloy.inputs(base),**{k:digest(HERE/k) for k in ('loft_cook.py','millwork.py','loft_editor.py','dock_finish.py')}}
def setup(host,base):
    script=alloy.setup(host,base)
    printwork(host)
    data={k:(index(k),*v) for k,v in LINES.items()}
    s=script.read_text('utf8')
    assert s.count("(root/'plating.ok')")==1
    end=s.index("(root/'plating.ok')")
    s=s[:end]+"\nstock="+repr(data)+"\n"+(HERE/'loft_editor.py').read_text('utf8')+"\n(root/'plating.ok').write_text('M_Structural')\n"
    script.write_text(s,encoding='utf8')
    return script
def run(base):
    assets=['T_Rolled','T_Peel','M_Structural','T_Shade']
    assets+=['M_Way'+s for s in LINES]
    assets+=['T_Way'+s+q for s in sorted(set(map(index,LINES))) for q in ('Mask','Relief')]
    issue('diffuse-'+base,988,'FirstHaulPlating','FIRST_HAUL_PLATING',lambda:inputs(base),lambda p:setup(p,base),
          tuple(assets),dict(asset='/Game/FirstHaulPlating/M_Structural',sheetUV=3,chartBase=base,finishes=assets[4:]))
if __name__=='__main__':run(sys.argv[1])

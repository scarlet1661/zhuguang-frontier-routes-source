"""Independent 1024-wide geometric preview at the normal-client grazing camera."""
import json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from diagnose import setup
def main():
    ray=setup()
    shades={'K01_SocketMatte':.31,'K01_CastSlate':.31,'K01_Graphite':.24,
            'K01_LipShade':.24,'K01_Ivory':.85,'K01_SageFrame':.60,'K01_Sage':.61,
            'K01_SkirtMetal':.58,'K01_NozzleSilver':.70,'K01_HeatLip':.33,'K01_Plenum':.12}
    img=np.full((576,1024,3),38,dtype=np.uint8)
    sun=np.array([-.32,.44,.84])
    for y in range(576):
        for x in range(1024):
            hit=ray((x+.5)*1920/1024,(y+.5)*1080/576,1)
            if not hit:continue
            (key,mat,idx),_,n=hit
            s=shades.get(mat,.55)
            c=s*255*(.45+.48*max(np.asarray(n)@sun,0.)+
                     .16*max(np.asarray(n)@[-.6,-.2,.4],0.))
            img[y,x]=np.uint8(min(c,255))
    (HERE/'grazing-r2.ppm').write_bytes(b'P6\n1024 576\n255\n'+img.tobytes())
    requested={'upperSocket':[([819,229],1661),([903,216],1660),([927,265],1661),
                              ([914,285],1662),([960,281],1662)],'greenShoulder':[([1096,194],4508)]}
    receipt={}
    for section,pts in requested.items():
        checks=[]
        for (x,y),expect in pts:
            hit=ray(x,y,1)[0]
            assert hit[2]==expect
            checks.append(dict(x=x,y=y,surface=hit))
        receipt[section]=checks
    for x,y in [(870,688),(882,692),(865,700),(879,702),(886,702),(890,702),(897,704),(894,707),(971,700)]:
        hit=ray(x,y,1)[0]
        assert hit[:2]==('part_02484','K01_Graphite')
        receipt.setdefault('shoeCap',[]).append(dict(x=x,y=y,surface=hit))
    (HERE/'close-model.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
if __name__=='__main__': main()

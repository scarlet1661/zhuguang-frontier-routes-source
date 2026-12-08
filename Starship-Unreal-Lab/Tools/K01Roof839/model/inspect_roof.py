"""Locate the two stock roof features within the legacy aft-hull camera query."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
sys.path.insert(0,str(TOOLS/'K01Cowl834'))
import roof_probe as probe
from K01Nozzle832.model import build as io


def source_view(extra=None):
    folders=[TOOLS/n/'model/manifest.json' for n in ('K01Cowl835','K01Service838')]
    if extra:folders.append(extra)
    return probe.assembly(folders)


if __name__=='__main__':
    scene=source_view()
    eye=probe.measure.Camera('boarding')
    for y in (425,435,445,455,465,475):
        for x in (810,842,880,925,985,1020,1085,1140,1195,1240,1260):
            hits=probe.trace(scene,eye,x,y)
            if hits:
                h=hits[0]
                print(x,y,h['part'],h['slot'],h['tri'],h['point'])
    stock=io.stern.STOCK
    skin=io.stern.Roof(io.source.batch_models(stock,{'part_02484'})['part_02484'],io.ORIGINS['part_02484'])
    for x in [-410,-275,-140,-80,0,90,200,350,490,555,620,680]:
        print('Z',x,[(y,round(skin.hit(x,y),1) if skin.hit(x,y) else None)
                          for y in [84,104,140,170,190,215,250,280,300,320,340]])

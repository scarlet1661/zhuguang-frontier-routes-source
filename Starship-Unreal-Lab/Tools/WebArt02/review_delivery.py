"""Review-only texture minification sensitivity. Does not modify author assets.
Uniform 2x/4x filtering is a diagnostic, not Unreal's per-pixel mip selection.
"""
from pathlib import Path
import importlib.util
import json
import sys
import numpy as np
from PIL import Image, ImageDraw

LAB=Path(__file__).resolve().parents[2]
ROOT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WEB-02-maintenance-materials-v1'
INPUT=ROOT/'brief-v1'
DELIVERY=ROOT/'received-v1/WEB-ART-02-delivery'
OUT=LAB/'Automation/Evidence/WebArt02/review-v1'

def main():
    spec=importlib.util.spec_from_file_location('viewer',INPUT/'tools/preview.py')
    viewer=importlib.util.module_from_spec(spec);spec.loader.exec_module(viewer)
    original=viewer.materials
    def filtered(factor):
        def load(inp,tex):
            mats=original(inp,tex)
            for mat in mats.values():
                for name,arr in list(mat.get('maps',{}).items()):
                    h,w,_=arr.shape
                    if name=='BC':arr=viewer.linear(arr)
                    arr=arr.reshape(h//factor,factor,w//factor,factor,3).mean(axis=(1,3))
                    if name=='BC':arr=viewer.srgb(arr)
                    mat['maps'][name]=arr
            return mats
        return load
    for factor in [2,4]:
        viewer.materials=filtered(factor)
        sys.argv=['preview','--input',str(INPUT),'--textures',str(DELIVERY/'textures'),'--output',str(OUT/f'filtered-{factor}x-cpu.png')]
        viewer.main()
    baseline=Image.open(DELIVERY/'previews/baseline.png').convert('RGB')
    candidate=Image.open(DELIVERY/'previews/candidate.png').convert('RGB')
    regions={'kit_large':[20,42,580,472],'kit_small':[20,510,180,633],'drawer_large':[590,42,1150,472]}
    stats=[]
    for label,img in [('delivered',candidate),('filtered2',Image.open(OUT/'filtered-2x-cpu.png')),('filtered4',Image.open(OUT/'filtered-4x-cpu.png'))]:
        values={}
        for region,box in regions.items():
            a=np.asarray(baseline.crop(box),dtype=float);b=np.asarray(img.crop(box),dtype=float)
            values[region]={'meanAbsChannelDifference':float(abs(a-b).mean()),'p95MaxChannelDifference':float(np.percentile(abs(a-b).max(axis=2),95))}
        stats.append({'view':label,'differenceFromBaseline':values})
    board=Image.new('RGB',(1160,533),(23,28,32));d=ImageDraw.Draw(board)
    d.text((20,12),'BASELINE (constant materials)',fill='white');d.text((590,12),'DELIVERY (shell + rubber only)',fill='white')
    board.paste(baseline.crop(regions['kit_large']),(20,42));board.paste(candidate.crop(regions['kit_large']),(590,42))
    d.text((20,490),'Same mesh, camera and lighting. CPU preview only; no Unreal / GPU acceptance.',fill=(190,198,205))
    board.save(OUT/'whole-object-comparison.png')
    small=Image.new('RGB',(830,230),(23,28,32));d=ImageDraw.Draw(small)
    for i,(label,img) in enumerate([('BASELINE',baseline),('DELIVERED',candidate),('2x FILTER',Image.open(OUT/'filtered-2x-cpu.png')),('4x FILTER',Image.open(OUT/'filtered-4x-cpu.png'))]):
        x=15+i*205;d.text((x,14),label,fill='white');small.paste(img.crop(regions['kit_small']),(x,45))
    d.text((15,190),'160px CPU view. Uniform filtering sensitivity, NOT actual game mip selection.',fill=(190,198,205))
    small.save(OUT/'small-view-filtering.png')
    (OUT/'filtering-diagnostic.json').write_text(json.dumps({'method':'Uniform area-average source-map filtering, BC averaged in linear light; fixed CPU viewer. Not Unreal mip/BC5/TAA or a quality score.','results':stats},indent=2),encoding='utf-8')
    print(json.dumps(stats))

if __name__=='__main__':main()

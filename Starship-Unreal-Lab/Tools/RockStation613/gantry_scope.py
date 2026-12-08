"""Locate both load-bearing gantry legs on the unmodified released photographs."""
import numpy as np
from PIL import Image,ImageFilter
from crew_link_view import released_site,game,released,source_file,render,unpack


def scope():
    out=game.lab/'Automation/Evidence/Gantry618'
    out.mkdir(exist_ok=True,parents=True)
    rows,scene=released_site()
    row=next(r for r in rows if r['id']=='belt_mine/000')
    tri=scene['000']
    source=source_file(row)
    mesh=unpack(source)
    # Contract metre coordinates from the original station design. Require the
    # complete triangle to lie inside its own leg; exclude rails and main beam.
    masks=[]
    for x in (-42.5,42.5):
        lo=np.array([x-1.5,68,-2.15])-.001
        hi=np.array([x+1.5,82,34])+.001
        masks.append(((tri>=lo)&(tri<=hi)).all(axis=(1,2)) & (mesh['slots']==mesh['names'].index('MI_W04_GreyStructure')))
    assert masks[0].sum()==masks[1].sum()==28 and not (masks[0]&masks[1]).any()
    ids=np.where(masks[0]|masks[1])[0]
    report=dict(source=str(source),sha256=game.digest(source),id=row['id'],units='site metres',
                legTriangles=[np.where(mask)[0].tolist() for mask in masks],views={})
    captures=released/'terminal/shipping/720'
    for cam in game.read(captures/'phase-108.json')['presentationMetrics']['samples']:
        if cam['file']=='approach-far.png':continue
        _,owner=render(scene,cam,face_ids_for='000')
        parts=np.isin(owner-1,ids)
        # HUD overlays are absent from the site raster. Omit their strips when
        # evaluating equipment ownership; berth ship does not overlap either leg.
        parts[:58]=False
        parts[608:]=False
        mask=Image.fromarray(np.uint8(parts)*255)
        original=captures/cam['file']
        image=Image.open(original).convert('RGB')
        edge=np.asarray(mask.filter(ImageFilter.MaxFilter(3)))!=np.asarray(mask.filter(ImageFilter.MinFilter(3)))
        image.paste('#47dcdb',(0,0,*image.size),Image.fromarray(edge))
        image.save(out/(original.stem+'-legs.jpg'),quality=94)
        report['views'][original.stem]=dict(camera=cam['siteCameraCm'],image=str(original),sha256=game.digest(original),
            visibleGeometryPixels=int(parts.sum()),box=mask.getbbox())
    game.write(out/'scope.json',report)
    print(report['legTriangles'],report['views'])


if __name__=='__main__':scope()

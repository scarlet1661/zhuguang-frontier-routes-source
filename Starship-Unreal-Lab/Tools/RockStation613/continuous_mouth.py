"""One reversible, station-space clay section, measured against the released mine."""
import json
from pathlib import Path

import numpy as np
from north_drift import DATA, EV, LAB, WORLD11, source_file, triangles, ue_basis, xyz
from views import equipment

work = EV / 'Mouth620/bench'
mother = EV / 'RockStation613/author-p0/launch-channel/SM_W14_MotherRock.fbx'
released = EV / 'Gantry618/terminal/shipping/720'


def read(path):
    return json.loads(path.read_bytes())


def section():
    # Looking down the positive-Y bank. The inner bench lands on the 25 m
    # back step of the original north cut. At the portal that profile folds
    # into a rock brow with a visible underside and a recessed lower face.
    # x, toe y/z, lower wall y/z, shelf y/z, undercut y/z, nose y/z, crest y/z.
    stations = [
        (-238, (153,-9),(155,7),(165,9),(166,19),(179,21),(176,49)),
        (-217, (117,-9),(120,6),(140,8),(141,19),(159,21),(157,49)),
        (-197, (100,-9),(103,7),(126,9),(129,18),(145,21),(148,50)),
        (-180, (102,-9),(104,7),(125,10),(127,19),(144,22),(145,51)),
        (-169, (116,-9),(119,9),(143,12),(145,24),(161,26),(162,52)),
        (-143, (117,-9),(120,9),(140,12),(141,24),(159,27),(160,54)),
        (-123, (128,-9),(130,8),(143,10),(143,22),(157,25),(158,52)),
        (-103, (142,-7),(143,8),(153,10),(154,22),(161,25),(165,54)),
        (-88,  (142,25),(142,46),(157,47),(159,55),(152,58),(166,67)),
        (-53,  (152,25),(152,45),(164,46),(164,57),(157,60),(168,72)),
        (-23,  (148,25),(148,48),(162,49),(166,58),(159,62),(171,74)),
        (15,   (149,25),(149,43),(161,44),(163,56),(156,61),(174,72)),
        (48,   (158,21),(157,40),(170,42),(170,58),(157,65),(167,81)),
        (95,   (171,17),(155,38),(162,43),(160,65),(140,71),(151,89)),
        (150,  (173,22),(160,44),(165,50),(159,72),(132,78),(147,95)),
        (181,  (177,28),(158,45),(166,53),(161,74),(136,79),(140,99)),
        (198,  (174,30),(155,48),(161,54),(155,72),(108,82),(119,106)),
        (225,  (166,29),(146,51),(157,57),(151,70),(91,79),(101,111)),
        (249,  (162,31),(143,48),(155,57),(150,73),(97,80),(112,107)),
        (266,  (168,38),(160,57),(166,60),(163,76),(120,86),(135,104)),
        (284,  (179,52),(174,62),(177,66),(171,80),(153,87),(165,104)),
        (292,  (180,63),(179,71),(181,75),(180,87),(179,92),(184,100)),
    ]
    # Displace the break lines along X, so the upper block has a diagonal
    # terminal fracture. The level quarry toe stays on the original bench.
    faces = []
    vertices = []
    regions = []
    for x,*profile in stations:
        skew = np.interp(x,[-125,-50,40,145,195,240,266,303],[0,1,3,-3,4,12,9,0])
        back = np.interp(x,[265,284,292],[214,201,192])
        profile += [(back,profile[-1][1]+2),(back,profile[0][1])]
        vertices.extend((x+skew*f,y,z) for (y,z),f in zip(profile,[0,.12,.2,.35,1,.8,.6,0]))
    for i in range(len(stations)-1):
        for j in range(8):
            a = 8*i+j
            b = 8*i+(j+1)%8
            faces.extend(((a,b,b+8),(a,b+8,a+8)))
            x=stations[i][0]
            family = 'quarry' if (x<-88 and j<=4) or (x<55 and j<=2) else 'brow' if x>=181 and j in (3,4,5) else 'bank'
            regions.extend((family,family))
    # The two end caps are inside the original hillside. Triangulate concave
    # sections using Blender's tessellator on export.
    faces.extend([tuple(range(7,-1,-1)),tuple(range(len(vertices)-8,len(vertices)))])
    regions.extend(['bank','bank'])
    return vertices,faces,regions


def prepare():
    work.mkdir(exist_ok=True,parents=True)
    scene = {}
    paths = {}
    for row in read(DATA)['pieces']:
        if row['site']!='belt_mine':
            continue
        tag = row['id'].removeprefix('belt_mine/')
        if tag.endswith('rock00'):
            path = mother
        elif tag in ('006','007'):
            path = mother.parent.parent/'rock-joint'/('Visual-'+row['asset'].split('/')[-1]+'.json')
            scene[tag] = np.asarray(read(path))/100
        elif tag=='000':
            path = WORLD11/'candidate-gantry-legs-p0/fbx/SM_W04_Mine_LoaderGantry.fbx'
        else:
            path = source_file(row)
        if tag not in scene:
            scene[tag] = triangles(row,path)
        paths[tag] = str(path.relative_to(LAB.parent))
    scene['berth'] = next(t for n,t,_ in equipment() if n=='berth')
    env = read(LAB/'Content/World428/Data/environment571.json')
    for row in env['instances']:
        if row['layer']!='middle':
            continue
        src = LAB.parent/env['assets'][row['mesh']]['source']
        scene['belt_'+row['id']] = triangles(row,src)
    np.savez_compressed(work/'site.npz',**scene)
    seats = EV/'RockStation614/snowowl/720'
    cameras = {}
    shots = [(released,r) for r in read(released/'phase-108.json')['presentationMetrics']['samples']
             if r['file'] in ('approach-far.png','berth-wide.png')]
    shots.append((seats,next(r for r in read(seats/'captures.json')['samples'] if r['file']=='mouth.png')))
    for folder,row in shots:
        basis = ue_basis(xyz(row['rotation'])) @ ue_basis(xyz(row['siteRoot'].split('|')[1])).T
        cameras[Path(row['file']).stem] = dict(eye=(xyz(row['siteCameraCm'])/100).tolist(),
            basis=basis.tolist(),fov=row['fov'],photo=str((folder/row['file']).relative_to(LAB)))
    verts,faces,regions = section()
    (work/'blockout.json').write_text(json.dumps(dict(units='site-local UE metres',vertices=verts,faces=faces,
        regions=regions,cameras=cameras,sources=paths),indent=1),'utf8')


if __name__=='__main__':
    prepare()

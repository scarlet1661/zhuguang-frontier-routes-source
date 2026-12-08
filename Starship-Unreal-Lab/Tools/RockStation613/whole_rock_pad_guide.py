"""Export both installed bearing faces in station metres for the whole-rock sculpt."""
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from shoulder_transit import art, evidence, lab, scene


def read(path):
    return json.loads(path.read_bytes())


def work_decks(rock,assembly,out):
    """Probe actual deck slabs on a one-metre grid; use solid parity at both elevations."""
    board=Image.new('RGB',(1200,700),'#182129')
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    draw.text((30,20),'南北作业甲板与母岩   /   现装几何俯视',font=font,fill='white')
    def plan(x,y):
        return (345+2.04*x,350-2.04*y)
    draw.rectangle([plan(-70,60),plan(70,-60)],outline='#c9d4dc',width=2)
    for sy in (53,-53):
        draw.rectangle([plan(-64.5,sy+5.5),plan(64.5,sy-5.5)],fill='#50898d')
    draw.text(plan(-43,5),'中央泊位',font=font,fill='white')
    deck_info=[]
    obj=['# Fixed work-deck slabs in site metres: site X, site Y, Z up.']
    next_index=1
    for i,key in enumerate(('009','008')):
        row,=[r for r in assembly if r['id']=='belt_mine/'+key]
        box=np.array(row['boundsUeCm'])/100
        with np.load(evidence/'Mouth620/bench/site.npz') as cache:
            slab=cache[key]
        assert len(slab)==12 and np.allclose([slab.min(axis=(0,1)),slab.max(axis=(0,1))],box)
        assert np.all(np.isclose(slab,box[0])|np.isclose(slab,box[1]))
        verts,indices=np.unique(slab.reshape(-1,3),axis=0,return_inverse=True)
        obj.extend(['o Deck'+key,*(f'v {x:.8f} {y:.8f} {z:.8f}' for x,y,z in verts)])
        obj.extend('f '+' '.join(str(j+next_index) for j in tri) for tri in indices.reshape(-1,3))
        next_index+=len(verts)
        (xmin,ymin,bottom),(xmax,ymax,top)=box
        yy,xx=np.mgrid[0:int(ymax-ymin),0:int(xmax-xmin)]
        # Off-centre sample avoids shared axis-aligned edges.
        gx,gy=xmin+xx+.381,ymax-yy-.537
        xy=box[:,:2]
        nearby=rock[np.all(rock[:,:,:2].max(1)>=xy[0],axis=1)&np.all(rock[:,:,:2].min(1)<=xy[1],axis=1)]
        levels=np.full((len(nearby),*gx.shape),np.nan,dtype=np.float32)
        for j,(a,b,c) in enumerate(nearby):
            ab,ac=b-a,c-a
            det=ab[0]*ac[1]-ab[1]*ac[0]
            if abs(det)<1e-10:
                continue
            dx,dy=gx-a[0],gy-a[1]
            u,v=(dx*ac[1]-dy*ac[0])/det,(ab[0]*dy-ab[1]*dx)/det
            inside=(u>=0)&(v>=0)&(u+v<=1)
            levels[j,inside]=a[2]+u[inside]*ab[2]+v[inside]*ac[2]
        # A closed two-sided mesh has an even number of crossings along a full column.
        assert ((np.isfinite(levels).sum(axis=0)%2)==0).all()
        top_inside=((levels>top).sum(axis=0)%2)==1
        bottom_inside=((levels>bottom).sum(axis=0)%2)==1
        slab_hit=bottom_inside|np.any((levels>=bottom)&(levels<=top),axis=0)
        bed=np.max(np.where(levels<=bottom,levels,-np.inf),axis=0)
        gap=bottom-bed
        open_gap=~slab_hit&~top_inside&np.isfinite(gap)
        counts=dict(samples=int(gx.size),rockAtWalkSurface=int(top_inside.sum()),
                    rockThroughSlabOnly=int((slab_hit&~top_inside).sum()),
                    airUnderSlabWithRockBelow=int(open_gap.sum()),
                    noLowerRock=int((~top_inside&~slab_hit&~open_gap).sum()))
        assert sum(list(counts.values())[1:])==counts['samples']
        rgb=np.full((*gx.shape,3),[65,74,82],dtype=np.uint8)
        rgb[open_gap]=[122,165,178]
        rgb[slab_hit]=[233,176,96]
        rgb[top_inside]=[192,111,94]
        caption='北侧 009' if key=='009' else '南侧 008'
        origin=tuple(round(t) for t in plan(xmin,ymax))
        board.paste(Image.fromarray(rgb).resize(tuple(round(t*2.04) for t in (gx.shape[1],gx.shape[0])),Image.Resampling.NEAREST),origin)
        draw.text((origin[0]+12,origin[1]+12),caption,font=font,fill='#262c30')
        stats=np.percentile(gap[open_gap],[0,50,100]).tolist() if open_gap.any() else []
        in_plate=np.isfinite(levels)&(levels>=bottom)&(levels<=top)
        contact_height=np.max(np.where(in_plate,levels,-np.inf),axis=0)
        valid=(~top_inside)&np.isfinite(contact_height)
        embed=np.percentile(contact_height[valid]-bottom,[0,50,100]).tolist() if valid.any() else []
        deck_info.append(dict(id=row['id'],boundsM=box.tolist(),counts=counts,verticalAirGapMinMedianMaxM=stats,
                              bedAboveSlabBottomMinMedianMaxM=embed))
        if embed:
            draw.text((695,75+i*235),caption+f'　岩面嵌入板底约 {embed[1]*100:.0f} cm',font=font,fill='white')
            draw.text((695,111+i*235),f'板面   Z {top:.2f} m\n岩面   Z {bottom+embed[1]:.2f} m（中位）\n板底   Z {bottom:.2f} m',font=font,fill='#c9d4dc',spacing=9)
    draw.text((32,648),'黄＝岩入板厚　青＝泊位下两条支座　白框＝中央泊位。作业甲板每平方米取一点，未计其它承托件。',font=font,fill='white')
    deck_path=out/'work-deck-slabs-site-metres.obj'
    deck_path.write_text('\n'.join(obj)+'\n','ascii')
    written=deck_path.read_text('ascii').splitlines()
    assert sum(s.startswith('v ') for s in written)==16 and sum(s.startswith('f ') for s in written)==24
    board.save(out/'work-decks.png')
    return deck_info


def main():
    out=evidence/'DriftCut719/whole-motherrock/berth-bearings'
    out.mkdir(parents=True,exist_ok=True)
    assembly=read(lab/'Content/World428/Data/assembly.json')['pieces']
    rockrow,=[r for r in assembly if r['id']=='belt_mine/foundation574/rock00']
    source=read(evidence/'Bench706/north-wall710-review.json')['basis']['foundation574/rock00']
    assert rockrow['visualAsset']==source['asset']
    rock=scene.loadfbx(source['file'],source['sha256'])
    archive=art/'ART-WORLD-14-belt-environment-v1/candidate-pad-supports-p0-r1'
    hashes={line.split(maxsplit=1)[1]:line.split()[0] for line in (archive/'SHA256SUMS.txt').read_text('utf8').splitlines()}
    obj=['# Engineering reference only. Station metres: site X, site Y, Z up. Origin at station root.',
         '# Undersides only. Do not install or attach to the mother rock.']
    next_index=1
    rows=[]
    board=Image.new('RGB',(1200,620),'#182129')
    draw=ImageDraw.Draw(board)
    face='C:/Windows/Fonts/msyh.ttc'
    def text(x,y,value,size=20):
        draw.text((x,y),value,fill='#ecf0ef',font=ImageFont.truetype(face,size))
    text(33,20,'砾环母岩重塑参考   /   泊位南北两条基座的真实底面',28)
    text(33,70,'俯视，沿站点 X 从 −64.5 m 到 +64.5 m。每条宽 11 m，颜色表示现装岩面在底台上覆盖多深。',18)
    for side,sy in [('N',53.),('S',-53.)]:
        row,=[r for r in assembly if r['id']=='belt_mine/pad577/base'+side]
        rel='fbx/'+row['asset'].split('/')[-1]+'.fbx'
        assert 'visualAsset' not in row and row['scale']==1 and np.array_equal([row[k+'AxisUe'] for k in 'xyz'],np.eye(3))
        tris=scene.loadfbx(archive/rel,hashes[rel])+np.array(row['locationUeCm'])/100
        # Only the stone-contact underside of the lowest plinth. The higher
        # flanges and partitions also have downward faces and are excluded.
        bottom=tris[tris[:,:,2].max(1)<-5.2]
        nz=np.cross(bottom[:,1]-bottom[:,0],bottom[:,2]-bottom[:,0])[:,2]
        assert np.all(nz>0) and abs(nz.sum()/2-129*11)<1e-5
        verts,indices=np.unique(bottom.reshape(-1,3),axis=0,return_inverse=True)
        lo,hi=verts.min(axis=0),verts.max(axis=0)
        assert np.allclose(lo[:2],[-64.5,sy-5.5]) and np.allclose(hi[:2],[64.5,sy+5.5])
        local=rock[np.all(rock[:,:,:2].max(axis=1)>=lo[:2],axis=1)&np.all(rock[:,:,:2].min(axis=1)<=hi[:2],axis=1)]
        # Separate the actual floor from the mantle underside and the overhead
        # roof. Verify the gap around that sheet rather than assuming a datum.
        floor=local[(local[:,:,2].min(1)<20)&(local[:,:,2].max(1)>-40)]
        bed_low,bed_high=float(floor[:,:,2].min()),float(floor[:,:,2].max())
        assert bed_high-bed_low<.00002
        limits=[bed_low-hi[2],bed_high-lo[2]]
        obj.extend(['o PadBase'+side+'_bearing',*(f'v {x:.8f} {y:.8f} {z:.8f}' for x,y,z in verts)])
        obj.extend('f '+' '.join(str(i+next_index) for i in tri) for tri in indices.reshape(-1,3))
        next_index+=len(verts)
        rows.append(dict(id=row['id'],file=rel,sha256=hashes[rel],undersideTriangles=len(bottom),
                         boundsM=[lo.tolist(),hi.tolist()],footprintM2=float(nz.sum()/2),
                         stockBedZBoundM=[bed_low,bed_high],stockEmbedSignedBoundM=limits,
                         shallowestVertex=verts[verts[:,2].argmax()].tolist()))
        top=158 if side=='N' else 355
        text(40,top-42,('北侧' if side=='N' else '南侧')+f'   Y {sy-5.5:g} 至 {sy+5.5:g} m')
        # One height per 0.125 m cell, with identical horizontal/vertical scales.
        iy,ix=np.indices((88,1032))
        gx,gy=lo[0]+(ix+.5)/8,hi[1]-(iy+.5)/8
        heights=np.full(gx.shape,np.nan)
        for a,b,c in bottom:
            use=(gx>=min(a[0],b[0],c[0]))&(gx<=max(a[0],b[0],c[0]))&(gy>=min(a[1],b[1],c[1]))&(gy<=max(a[1],b[1],c[1]))
            y,x=np.where(use)
            ab,ac=b-a,c-a
            det=ab[0]*ac[1]-ab[1]*ac[0]
            dx,dy=gx[y,x]-a[0],gy[y,x]-a[1]
            u,v=(dx*ac[1]-dy*ac[0])/det,(ab[0]*dy-ab[1]*dx)/det
            inside=(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)
            heights[y[inside],x[inside]]=a[2]+u[inside]*ab[2]+v[inside]*ac[2]
        assert np.isfinite(heights).all()
        cover=np.clip(((bed_low+bed_high)/2-heights)/.6,0,1)
        colours=np.array([239,174,99])*(1-cover[:,:,None])+np.array([50,130,135])*cover[:,:,None]
        board.paste(Image.fromarray(colours.astype('uint8')),(81,top))
        text(81,top+96,f'浅端约 {limits[0]*100:.1f} cm     深端约 {limits[1]*100:.1f} cm',18)
    obj_path=out/'berth-bearing-faces-site-metres.obj'
    obj_path.write_text('\n'.join(obj)+'\n',encoding='ascii')
    # Round trip the delivered reference, including both parts and the indexing.
    lines=obj_path.read_text('ascii').splitlines()
    v=np.array([list(map(float,s.split()[1:])) for s in lines if s.startswith('v ')])
    f=np.array([list(map(int,s.split()[1:])) for s in lines if s.startswith('f ')])-1
    assert len(f)==sum(r['undersideTriangles'] for r in rows) and f.min()==0 and f.max()==len(v)-1
    for part,group in zip(rows,np.split(v[f],[rows[0]['undersideTriangles']])):
        assert np.allclose([group.min(axis=(0,1)),group.max(axis=(0,1))],part['boundsM'])
    text(39,531,'橙色处先露底。重塑时让新岩面接住这两条底面，同时保留甲板上方的活动空间。',20)
    text(39,572,'本图只描述中央泊位支座；作业甲板、设备锚脚与航路净空另行核对。',17)
    board.save(out/'bearing-map.png')
    decks=work_decks(rock,assembly,out)
    (out/'guide.json').write_text(json.dumps(dict(frame='Station metres, original site axes, Z up',rock=source,workDecks=decks,
        guideSHA=hashlib.sha256(obj_path.read_bytes()).hexdigest(),supports=rows,
        method='All lower plinth triangles in frozen supports at installed transforms. Vertical penetration bounded using adjacent floor triangle Z extrema. Negative means a gap.'),indent=2),encoding='utf8')
    print([(r['id'],r['stockEmbedSignedBoundM'],r['shallowestVertex']) for r in rows])
    print(decks)


if __name__=='__main__':
    main()

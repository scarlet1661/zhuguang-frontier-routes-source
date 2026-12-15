"""Render surveyed original FBX and the new production quays, in the common simulation frame."""
from terrain_survey import *
from lookout import SITE,HERE,SLOTS,tag,File,pbr,write,js,package
from orbit_verify import compile_dump,cut,extent
from surface_layout import palette,steel
import io,struct,base64
unit=lambda n:(HERE/n).read_text('utf8')

def build():
    src=(E.parent/'crossing165-fixture/selection/WayfarerHangarSigns.cpp').read_text('utf-8-sig')
    code=src[src.index('struct OrbitPier{'):src.index('// Farwatch. A transfer arc')]
    dat=steel(unit)
    assert dat in src
    code+=dat+unit('lookout_dump.inl').split('static void build()')[0]+"""
int main(){
    if(fopen_s(&rows,"scan.bin","wb")!=0)return 1;
    for(bool mine:{false,true}){
        int boxes=0;bool good=true;
        Lowlands::solid(mine,[&](V3 c,V3 h){
            ++boxes;
            good=good&&h.X>0.&&h.Y>0.&&h.Z>0.&&c.Z-h.Z>=Lowlands::grade-.01;
        });
        if(!good||boxes<20)return 2;
    }
    {Metal m;Lowlands shop(m);shop.build(false);wire("farm",m);}
    {Metal m;Lowlands shop(m);shop.build(true);wire("mineral",m);}
    {Metal m;Catchment::landscape(m,false);wire("alluvial",m);}
    {Metal m;Catchment::landscape(m,true);wire("valley",m);}
    {Metal m;Lowlands shop(m);shop.fence(false);wire("cerealGate",m);}
    {Metal m;Lowlands shop(m);shop.fence(true);wire("transferGate",m);}
    number(0);return fclose(rows);
}"""
    buf=io.BytesIO(compile_dump(code,seconds=87))
    def u():return struct.unpack('<I',buf.read(4))[0]
    nodes=[]
    while n:=u():
        name=buf.read(n).decode()
        items=[];tris=[]
        for k in range(9):
            nv,ni=u(),u()
            v=np.frombuffer(buf.read(32*nv),'<f4').reshape(-1,8)
            ids=np.frombuffer(buf.read(4*ni),'<u4')
            if not ni:continue
            assert ni%3==0 and ids.max()<nv
            world=v[:,[2,0,1]].astype(float);world[:,0]*=-1
            tris.append(world[ids].reshape(-1,3,3))
            items.append((k,v,ids))
        soup=np.concatenate(tris)
        if name in ('alluvial','valley'):
            from floodplain import AX,grid
            assert len(items)==1 and items[0][0]==0 and len(soup)==2*(len(AX)-1)**2
            g=grid(name=='valley')
            assert np.max(abs(world[:,2].reshape(g.shape)*100-g))<.002
            assert (world[:,0].reshape(g.shape)==AX[None,:]).all()
            assert (world[:,1].reshape(g.shape)==AX[:,None]).all()
            _,v,ids=items[0]
            from floodplain import grid_uv
            assert np.max(abs(v[:,6]-grid_uv(world[:,0])))<.000001
            assert np.max(abs(v[:,7]-grid_uv(world[:,1])))<.000001
            assert len(v)==len(AX)**2 and (v[:,4]>.05).all()
            assert np.all(np.cross(soup[:,1]-soup[:,0],soup[:,2]-soup[:,0])[:,2]<0)
            assert not cut(soup,(-321,-19,92),(25,19,143)).any()
            assert not cut(soup,(-70,-60,-1.998),(70,60,151)).any()
            nodes.append(items)
            continue
        if name.endswith('Gate'):
            assert not cut(soup,(-69.55,-59.55,-1.681),(69.55,59.55,6.)).any()
            assert abs(soup[:,:,2].max()-(2.78-1.655))<.1
            nodes.append(items);continue
        check=((-315,-17,-2.),(70,17,137))
        assert not cut(soup,*check).any()
        bad=cut(soup,(-70.25,-60.25,-1.644),(70.25,60.25,120.0));assert not bad.any(),extent(soup[bad])
        area=np.linalg.norm(np.cross(soup[:,1]-soup[:,0],soup[:,2]-soup[:,0]),axis=1)
        assert area.min()>=1e-7,(name,soup[area<1e-7][:1])
        print(name,len(soup),extent(soup),'degenerate',int((area<1e-7).sum()))
        assert not (area<1e-7).any()
        nodes.append(items)
    assert len(nodes)==6 and not buf.read()
    return nodes

def fbxs(city,mine):
    imp=json.loads((LAB/'SourceData/SurfacePorts162/import-plan.json').read_bytes())['ports'][int(mine)]
    path=LAB/'SourceData/SurfacePorts162'/imp['prefix']
    book=imp['materials']
    # Atlas-independent base material values. Textures do not apply to the site study.
    extra={'Concrete':(.253,.251,.228),'PaintWhite':(.64,.65,.61),'PaintYellow':(.724,.459,.067),
           'PaintBlack':(.028,.032,.027),'PaintTeal':(.077,.348,.267),'LampAmber':(.839,.504,.089)}
    ids={}
    for i,row in enumerate(imp['pieces']):
        file=path/row['fbx']
        assert hashlib.sha256(file.read_bytes()).hexdigest()==row['sha256']
        parts=[]
        root,_=parse(str(file))
        count=0
        for geo in pick(root,'Objects').elems:
            if geo.id!=b'Geometry' or geo.props[-1]!=b'Mesh':continue
            tri=np.array(pick(geo,'PolygonVertexIndex').props[0]).astype(int)
            end=np.flatnonzero(tri<0)
            start=np.r_[0,end[:-1]+1]
            assert end[-1]==len(tri)-1 and ((end-start)>=2).all()
            original=np.array(pick(geo,'Vertices').props[0]).reshape(-1,3)
            original[:,1]*=-1
            actual=bounds(original);desired=np.asarray(row["boundsMinLocal_ue_cm"]+row["boundsMaxLocal_ue_cm"])/100.
            assert np.allclose(actual,desired,atol=.001), (row["name"],actual,desired)
            if i==5:original+=[5.2,12.,-1.655]
            layers=pick(geo,'LayerElementMaterial')
            mi=np.array(pick(layers,'Materials').props[0])
            if len(mi)==1:mi=np.repeat(mi,len(end))
            assert len(mi)==len(end)
            tri[end]=~tri[end]
            sets=pick(geo,'LayerElementNormal')
            normal=np.array(pick(sets,'Normals').props[0]).reshape(-1,3)
            if pick(sets,'ReferenceInformationType').props[0]==b'IndexToDirect':
                normal=normal[np.array(pick(sets,'NormalsIndex').props[0])]
            if pick(sets,'MappingInformationType').props[0] in (b'ByVertice',b'ByVertex'):normal=normal[tri]
            normal=normal[:,[1,2,0]];normal[:,0::2]*=-1
            pos=original[tri][:,[1,2,0]];pos[:,2]*=-1
            assert len(normal)==len(pos)
            lens=end-start-1
            a=np.repeat(start,lens)
            b=a+1+np.arange(len(a))-np.repeat(np.cumsum(lens)-lens,lens)
            fan=np.stack((a,b,b+1),axis=1)
            n=np.cross(pos[b]-pos[a],pos[b+1]-pos[a])
            keep=np.linalg.norm(n,axis=1)>1e-10
            rev=(n*normal[a]).sum(1)<0
            fan[rev]=fan[rev,::-1]
            slot=np.repeat(mi,lens);count+=len(fan)
            for k in np.unique(slot):
                spec=row['slots'][k]
                if spec not in ids:
                    s=book.get(spec,{})
                    pigment=s.get('baseColorLinear') or extra.get(spec.split('_')[-1],(.31,.32,.287))
                    ids[spec]=len(city.g['materials'])
                    city.g['materials'].append(pbr(spec,pigment[:3],s.get('roughness',.61),s.get('metallic',.098)))
                idx=fan[(slot==k)&keep]
                if not len(idx):continue
                use,remap=np.unique(idx.ravel(),return_inverse=True)
                attrs=np.c_[pos[use],normal[use]]
                if i==0:attrs=np.c_[attrs,-pos[use,2]/141.+.5,pos[use,0]/121.+.5]
                parts.append((ids[spec],attrs,remap.ravel()))
        assert count==row['triangles'],(row['name'],count,row['triangles'])
        city.attach(row['name'],mesh=city.mesh(row['name'],parts))

def airframe():
    """Preview the actual optical integrator. UE supplies real sun & atmosphere."""
    import floodplain
    program=unit('ValleyAir.hlsl')
    # The full screen background has no second face, and gets the oriented
    # eye rather than the intersection of a rendered surrogate box.
    cull='||abs(length(here-eye)-(enter>0.?enter:leave))>.5*span'
    assert cull in program
    for a,b in [(cull,''),('Parameters.SvPosition.xy','gl_FragCoord.xy'),('float3','vec3'),('float2','vec2'),('[loop]',''),('lerp(','mix('),
            ('saturate(','sat('),('Texture2DSampleLevel(Vapour,VapourSampler,','textureLod(Vapour,'),('frac(','fract('),('Texture2DSampleLevel(Banks,BanksSampler,','textureLod(Banks,')]:
        program=program.replace(a,b)
    sky=dict(program=program,vapour="data:image/png;base64,"+base64.b64encode(floodplain.vapour()).decode("ascii"),banks='data:image/png;base64,'+base64.b64encode(floodplain.airfield()).decode('ascii'))
    write(SITE/'valley-air.js','window.valley='+js(sky)+';')
    write(SITE/'地面港.html',unit('lowlands.html'))

def export():
    assets=[]
    import floodplain
    nodes=build()
    for mine,new in enumerate(nodes[:2]):
        stats,_,_=scope(mine)
        city=File([pbr(n,m[:3],*m[3:],(8.31,5.78,2.91) if n=='Lamp' else (0,0,0))for n,m in zip(SLOTS,palette(mine))])
        fbxs(city,mine)
        city.attach('works',mesh=city.mesh('works',new))
        city.attach('perimeter',mesh=city.mesh('perimeter',nodes[mine+4]))
        tile=floodplain.plates(mine)
        bid=city.add('bufferViews',dict(buffer=0,byteOffset=len(city.buf),byteLength=len(tile)))
        city.buf.extend(tile);city.buf.extend(b'\0'*(-len(city.buf)%4))
        city.g.update(images=[dict(bufferView=bid,mimeType='image/png')],textures=[dict(source=0,sampler=0)],
            samplers=[dict(wrapS=33071,wrapT=33071,magFilter=9729,minFilter=9987)])
        import crop_press
        pavement=crop_press.concrete(mine)
        b=city.add('bufferViews',dict(buffer=0,byteOffset=len(city.buf),byteLength=len(pavement)))
        city.buf.extend(pavement);city.buf.extend(b'\0'*(-len(city.buf)%4))
        city.add('images',dict(bufferView=b,mimeType='image/png'))
        city.add('textures',dict(source=1,sampler=0))
        pad=next(mesh for mesh in city.g['meshes']if mesh['name'].endswith('_Floor'))
        wear=pbr('wheels',[1.,1.,1.],.78,0.)
        wear['pbrMetallicRoughness']['baseColorTexture']=dict(index=1,texCoord=0)
        assert len(pad['primitives'])==1
        pad['primitives'][0]['material']=city.add('materials',wear)
        mat=pbr(('cultivated','rockface')[mine],[1.,1.,1.],.88,0.)
        mat['pbrMetallicRoughness']['baseColorTexture']=dict(index=0,texCoord=0)
        (_,points,ids),=nodes[mine+2]
        city.attach('district',mesh=city.mesh('district',[(city.add('materials',mat),points,ids)]))
        packet=package(('svalley','sstone')[mine],city.bytes())
        assets.append(dict(packet=packet,plan=stats,faces=city.tris))
    print([s['faces']for s in assets])
    write(SITE/'surface-frame.js','window.surface='+js(assets)+';')
    airframe()
if __name__=='__main__':export()

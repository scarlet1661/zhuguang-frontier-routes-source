"""Rebuild the original game mount in an empty 5.9 host using editor assets only.
No old package, dll, engine config, saved game or shader cache is mounted.
"""
from project59 import *
from package_map59 import before,PIN,BASE,LAMPS,OLD
from isolate import ZONES,INT,ROOT
from collections import Counter

AUTHOR=HOST/'Author'
GAME=HOST/'Content'
RAW=AUTHOR/'RawData'/APP/'Content'
INDEX=REL/'old-index.json'
OLDMETA='e9b7a7889d79bdf823a4484c60f88022af4ebdbbc3d3f63e7dd7b6d2b3c0f5f3'
BASE_MAP='Wayfarer/Maps/WayfarerPlay.umap'
EDIT='508aace00ff00d2909a789e15c046f2b0238c63081cbcf2fdb3bfcdbf6fc6c0c'
CULTIVARS=('World261','World276','World279')

def sig(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()

def mounted(rescan=False):
    # Cache an audited snapshot of the reference. The final comparison reads
    # actual container bytes afresh, including the historical conflict.
    if rescan or not INDEX.exists():
        rows,active=before()
        store(INDEX,dict(items=rows,active=active))
    require(len(load(INDEX)['active'])==8100,'unexpected old object count')
    return load(INDEX)['active']

def choose(active):
    file=HERE/'legacy59.tsv'
    require(hashlib.sha256(file.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==PIN,'5.8 import choices changed')
    old={}
    for line in file.read_text('utf-8').splitlines():
        name,owner,sha,where,why=line.split('\t')
        src=LAB/where
        require(src.resolve().is_relative_to(LAB)and name not in old and src.is_file(),'bad archived source '+where)
        require(owner==active[name][1],('wrong layer',owner,name))
        old[name]=(src,sha,why)
    require(len(old)==679,'old layer table')
    for name,(_,label) in active.items():
        if name in old:
            f,h,why=old[name]
        elif name.startswith('K01HelmNative/'):
            f=OUT.parent/'K01HelmIntegration/native-r34/host/Content'/name
            h=None;why='r34'
        elif name==BASE_MAP:
            require(label==LAMPS,'lighting patch missing')
            f,h,why=LAB/'Content'/name,EDIT,'map-before-light'
        elif label==BASE[:-5] and not name.startswith(CULTIVARS):
            f=LAB/'Content'/name
            h=None;why='base'
        else:continue
        require(name.endswith(('.uasset','.umap')) and f.is_file(),('missing source',name))
        with f.open('rb')as jf:head=jf.read(2096)
        require(head[:24].hex()=='c1832a9ef7ffffff600300000a020000fa03000000000000'
              and b'/Game/'+name.rsplit('.',1)[0].encode()+b'\0' in head,
              ('not a named editor package',f))
        require(not any(f.with_suffix(s).exists() for s in ('.uexp','.ubulk','.uptnl')),('split input',f))
        yield name,f,h,why

def base_data():
    result={f.relative_to(RAW).as_posix():digest(f)for f in RAW.rglob('*')if f.is_file()}
    if not result:
        archive=ROOT/APP/'Content/Paks/WayfarerCandidate-Windows.pak'
        require(digest(archive)==load(OLD)['hashes'][archive.relative_to(ROOT).as_posix()],'5.8 data pack drift')
        cli=discover()[0]['pak']
        dest=AUTHOR/'RawData'
        dest.mkdir(exist_ok=True,parents=True)
        for i,pattern in enumerate(['*.json','*Barlow-OFL.txt','*BarlowSemiCondensed-SemiBold.ttf','*title-hangar.png']):
            run('ufs-'+str(i),[cli,archive,'-Extract',dest,'-Filter='+pattern,'-unattended','-notraceserver','-nosplash','-UTF8Output'])
        result={f.relative_to(RAW).as_posix():digest(f)for f in RAW.rglob('*')if f.is_file()}
    require(len(result)==11 and sig(result)==OLDMETA,'incomplete or changed original paired data')
    return result

# Non-asset overrides are outside IoStore. The old verified application used
# these eight archives. A suffix like Data/assembly.json is *not* a package
# identity: first prepend that archive's actual mount root.
DATA_LAYERS={
    'C00Notch713_P':('World428/Data/environment571.json','7e31f4cda0731ac7ce55c392b95b7ba9fb7aa19f3ccddd374819262783dbcf5a'),
    'RockCluster714_2_P':('World428/Data/environment571.json','6dc47e0ee6b0d0e480b955fe89c6de836db65216ac5960a3b39cc22df922e5ea'),
    'OreBin715_3_P':('World428/Data/assembly.json','4072fbc2999c640831f3199d87c1f93b73a0454b9bb4970866d65f92643724ef'),
    'IndustrialCounter716_4_P':('Industrial495/Data/assembly.json','1a29561b42856cfddaf0764902548a5f002a0b8b79d36359123f583eaa99ad6e'),
    'IndustrialDoorFrame717_5_P':('Industrial495/Data/assembly.json','4cd38acae8204392fe086c1985642ede1961eaebeac7f54b0779bd68bf96c57f'),
    'WholeMotherRock_7_P':('World428/Data/assembly.json','f5d7b665f7b80daa94b9e82a86e1b62dcec01abceb2882248a176a4651fec004'),
    'CoolingService_9_P':('Vessels/C03/bindings.json','52efd5d5e4493157e1eed6aad0187ff61c9c6171c57330454eeae7781c0eebb1'),
    'zzzIndustrialSample740_31_P':('Industrial495/Data/assembly.json','a5bb639fd8b1cfcfaa9f6878bc7f59b2e608ed9c518950258a684a7f30a79cc7')
}
PATCHED=AUTHOR/'EffectiveData'
def winners():
    from package_map59 import layer
    rows={}
    for name,(key,h) in DATA_LAYERS.items():
        rank=layer(name+'.utoc')
        q=rows.setdefault(key,{})
        require(rank not in q,'ambiguous data layers')
        q[rank]=(name,h)
    return {k:q[max(q)]for k,q in rows.items()}

def data_files():
    result=base_data()
    for key,(name,h) in winners().items():
        require(key in result and h!=result[key],key)
        result[key]=h
    return result

def sync_data():
    from tempfile import TemporaryDirectory
    from package_map59 import records
    old=base_data()
    active=data_files()
    expected=winners()
    require(len(active)==11 and len(expected)==4,'incomplete data overlay')
    inputs=dict()
    for f,rank,hashes in records():
        if f.stem in DATA_LAYERS:
            require(f.stem not in inputs,'ambiguous legacy archive')
            inputs[f.stem]=(f.with_suffix('.pak'),hashes['.pak'])
    require(set(inputs)==set(DATA_LAYERS),'legacy archive set changed')
    cli=discover()[0]['pak']
    for key,(name,h) in expected.items():
        src=PATCHED/key
        if src.is_file() and digest(src)==h:continue
        pak,sha=inputs[name]
        require(digest(pak)==sha,name)
        with TemporaryDirectory(prefix='read-layer-',dir=HOST)as tmp:
            dest=Path(tmp)
            cmd=[cli,pak,'-List','-unattended','-notraceserver','-nosplash','-UTF8Output']
            o=subprocess.run(cmd,cwd=HOST,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             creationflags=subprocess.CREATE_NO_WINDOW,timeout=45,check=True)
            listing=o.stdout.decode('utf-8','replace')
            mount,=re.findall(r'with mount point "\.\./\.\./\.\./WayfarerCandidate/Content/([^"]*)"',listing)
            require(key.startswith(mount)and '..' not in key,'unexpected archive root')
            suffix=key[len(mount):]
            require(listing.count('"'+suffix+'" offset:')==1,('legacy file not unique',key))
            run('data-'+name,[cli,pak,'-Extract',dest,'-Filter=*.json','-unattended','-notraceserver','-nosplash','-UTF8Output'])
            transfer(dest/suffix,src,h)
    for key,h in active.items():
        dst=GAME/key
        if dst.is_file():require(digest(dst)in (old[key],h),('unexpected in-development data',key))
    # No partial placement if extraction failed. The raw archive remains
    # untouched and verification always uses the mounted winners.
    for key,h in active.items():
        transfer((PATCHED if key in expected else RAW)/key,GAME/key,h)
    env=load(GAME/'World428/Data/environment571.json')
    ids={q['id']:q['visualAsset'] for q in env['instances'] if q.get('visualAsset')}
    require(ids=={i:'/Game/Inspection713ClusterUV/Meshes/SM_'+i for i in ['C00','C01','C02','C08','C09','C10']},'rock layout drift')
    store(REL/'effective-data.json',dict(winners=expected,active=active,base=old,visuals=ids))
    return active

def refresh_data():
    private()
    meta=load(REL/'base-assets.json')
    require(meta['ufs']in (base_data(),data_files()),'base data changed')
    meta['ufs']=sync_data()
    store(REL/'base-assets.json',meta)
    print('checked effective UFS',len(meta['ufs']),'including',len(winners()),'overrides')

def transfer(src,dst,expected=None):
    require(src.resolve()!=dst.resolve() and not src.is_symlink(),'need independent source')
    b=src.read_bytes()
    sha=hashlib.sha256(b).hexdigest()
    if expected:require(sha==expected,('wrong input',src))
    put(dst,b)
    require(digest(dst)==sha,'copy verification failed for '+str(dst))
    return sha

def interior():
    root=AUTHOR/'Zones'
    info={}
    tiny=('8a0401f02bb6a9fdba2d23a9309b26e2594e9f4a41ae395dac3b9b2aa0d61787',
          '9c9f517f1cec9adb94c233c437731371c819aa19cd93a16175de4bf0a94e6b05',
          'a8cef0e0470822ee8e051cd939034f0b411dc2c1fe91da7a3108395395f25e11')
    for tag,i,source_id in zip(ZONES,(1029,1032,1030),tiny,strict=True):
        base=OUT.parent/f'K01Interior{i}'/tag
        spec=load(base/'spec.json')
        freeze=INT/tag
        dst=root/tag
        require(len(spec['modules'])==load(freeze/'cooked.json')['modules'],'bad zone size')
        table={}
        for name in ('K01-helm.glb','spec.json','degenerate-source.json'):
            h=load(freeze/'cooked.json')['glb'] if name.endswith('.glb')else source_id if name=='degenerate-source.json' else digest(freeze/name)
            table[name]=transfer(base/name,dst/name,h)
        # Duplicated map files were retired after H86. The reference is
        # immutable, verified against the exact material channel digest.
        for f in base.glob('T_*.png'):table[f.name]=transfer(f,dst/f.name)
        if (base/'cook-map-copies.json').exists():
            q=load(base/'cook-map-copies.json')
            for name,sha in q['files'].items():
                require(name not in table and Path(name).name==name,'ambiguous coating')
                ref=INT/q['reference']/name
                require(ref.stat().st_size==sha['bytes'],'archived texture length')
                table[name]=transfer(ref,dst/name,sha['sha256'])
        require(len(table)==(69 if i==1032 else 3),('texture bank',tag,len(table)))
        info[tag]=table
    put(root/'zones.json',json.dumps(ZONES))
    return info

def skies():
    plan=OUT.parent/'World261-20261031/runtime-20261031-133818-9aa674b2/world261-plan.json'
    require(digest(plan)=='cdd23d78e8fa0f7701fafd65ea33095b1ce46dc56d635a3f218636f9e39dff41','world 261 plan drift')
    specs=[]
    for q in load(plan)['textures']:
        if not q['wrapU']:continue
        f=Path(q['source'])
        require(f.resolve().is_relative_to(LAB.parent/'Starship-Interior')and f.name==q['name']+'.png','sky source')
        transfer(f,AUTHOR/'Sky'/f.name,q['sha256'])
        specs.append({k:v for k,v in q.items() if k not in ['source']})
    require(len(specs)==6,'missing spherical sky maps')
    put(AUTHOR/'Sky/textures.json',json.dumps(specs))
    src=LAB/'Tools/World276'
    base='/Game/World261/R9aa674b2/Textures/T_W01_'
    names=dict(Agri='agri_world_albedo',Moon='mining_moon_albedo',Giant='warm_giant_albedo',Clouds='agri_world_clouds',Night='agri_world_night')
    put(HOST/'world276-marker.json',json.dumps(dict(task='MAIN276',upgrade=TRACK)))
    put(HOST/'SourceData/world276-plan.json',json.dumps(dict(textures={k:base+v for k,v in names.items()})))
    transfer(src/'Reference.hlsl',HOST/'SourceData/Reference276.hlsl')
    transfer(LAB/'Tools/World279/Stars.hlsl',HOST/'Input279/Stars.hlsl')
    return {i['name']:i['sha256']for i in specs}

def lamp():
    base=OUT.parent/'K01BeddingStudy'
    initial=base/'berth-reading-lamp-c/reference-fit/light/placement.json'
    end=base/'berth-reading-zone-b/left/r2/light/placement.json'
    require(digest(initial)=='a74e8ca2ff6e4c171ff1ad3dc31e1e41e74c8a36c6892ca2d4839845d1d69d53' and
            digest(end)=='094925601c30f01044a6e62a34ead5cc4ca165487b6c5182bf4002d43dc1ff22','map settings not approved')
    old=load(initial);v=load(end)
    require(old['locationUEcm']==v['baselineUEcm'] and v['actor']==old['actor'],'disjoint light history')
    put(AUTHOR/'lamp.json',json.dumps(dict(old=old['baselineUEcm'],target=v)))

def stage():
    private()
    active=mounted()
    zones=interior()
    raw=sync_data()
    restored=(REL/'map-5.9.json')
    table={}
    for name,source,expected,how in choose(active):
        f=GAME/name
        import native_sill as frame
        if name==frame.FILE and frame.REPORT.is_file():
            r=load(frame.REPORT)
            require(digest(f)==r['native'] and r['original']==digest(source)==expected==frame.OLD,'invalid window source or native crop')
            h=expected
        elif name==frame.LINER and frame.REPORT.is_file():
            r=load(frame.REPORT)
            require(digest(f)==r['liner'] and r['backing']==digest(source)==expected==frame.ORIGINAL,'changed lining')
            h=expected
        elif name==BASE_MAP and restored.is_file():
            require(digest(f)==load(restored)['map'],'editor map modified after conversion')
            h=digest(source)
            require(h==EDIT,'map source drift')
        else:h=transfer(source,f,expected)
        table[name]=dict(source=source.relative_to(LAB).as_posix(),sha=h,proof=how)
    require(len(table)==7413,'missing engine-neutral originals')
    lamp()
    infos=dict(native=table,ufs=raw,sky=skies(),interior=zones)
    store(REL/'base-assets.json',infos)
    print('verified',len(table),'editor sources,',len(raw),'UFS,',len(infos['sky']),'sky maps,',
          sum(len(q) for q in infos['interior'].values()),'interior inputs',sig(infos))

if __name__=='__main__':
    if sys.argv[1:]==['--refresh-data']:refresh_data()
    else:stage()

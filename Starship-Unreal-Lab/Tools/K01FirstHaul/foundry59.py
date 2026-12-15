"""Prepare the station, vessels and first-haul shaders for the new native cook.
The former package gets a vote on names and geometry, never on serialization."""
from heritage59 import *
from types import SimpleNamespace
from importlib import import_module
import station_contacts as pier

LOTS=AUTHOR/'Lots'
CONTACTS=AUTHOR/'Contacts/K01Native'
C_PRJ=CONTACTS/'K01Native.uproject'
SOURCE=REL/'recipes.json'
SHOPS={
   979:('Locks','locks','locks-current'),978:('Doorway','coaming','pocket-formed'),
   977:('Access','boarding_press','boarding-current'),976:('Skirt','valance','valance-current'),
   975:('Recess','staircast','recess-current'),974:('Bench','bench_press','wall-fitted')}
PAINT={
   973:('catchment_cook','Catchments','PLANTS'),980:('pallet_cook','Rails','RAILS'),
   981:('dockwork_cook','Deck','DECK'),982:('coat_cook','Coat','COAT'),
   983:('freight_cook','Press','PRESS'),985:('apron_cook','Apron','APRON'),
   986:('issued_type','Print','PRINT'),988:('loft_cook','Plating','PLATING'),
   992:('foil_cook','Sky','SKY'),993:('lcd_cook','Glass','GLASS')}
PLATES={989:('Sill','sill','T_Sill'),994:('Slip','slip','T_DeckClear'),995:('Gate','threshold','T_GateSigns')}
STOCK=set(PAINT)|set(PLATES)|set(SHOPS)|{972,987,990,991}
assert STOCK==set(range(972,996))-{984}

def contacts():
    require(digest(pier.REFERENCE)==pier.SIGNATURE,'collision source')
    for p in [CONTACTS,CONTACTS/'Config',CONTACTS/'Source',CONTACTS/'Source/K01Native',CONTACTS/'SourceData']:
        require(p.resolve()==p,'redirected collision host')
    proj=dict(FileVersion=3,EngineAssociation=TRACK,Plugins=[dict(Name=x,Enabled=False)for x in('TcpMessaging','UdpMessaging')])
    put(C_PRJ,json.dumps(proj))
    put(CONTACTS/'Config/DefaultGame.ini','[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World271/Contacts")\n')
    pier.sources(SimpleNamespace(host=CONTACTS,project=C_PRJ))
    return {str(p.relative_to(CONTACTS)):digest(p)for p in (C_PRJ, CONTACTS/'SourceData/p1.json', *sorted((CONTACTS/'Source').rglob('*'))) if p.is_file()}

def station(dst):
    require(digest(pier.ART/'SHA256SUMS.txt')==pier.PACKAGE,'station package')
    frozen=load(OUT.with_name('World269-20261031')/'package-before.json')
    require(all(digest(pier.ART/k)==h for k,h in frozen.items()),'station source')
    plan=load(pier.ART/'data/assembly.json')
    require(len(plan['units'])==38,'missing module')
    store(dst/'world269-marker.json',dict(task='MAIN269',purpose='FirstHaul'))
    folder=dst/'Input'
    store(folder/'plan.json',plan)
    for q in [pier.ART/'data/materials.json',*(pier.ART/'textures').glob('*.png')]:
        put(folder/q.name,q.read_bytes())
    for unit in plan['units']:
        for layer in unit['lods']:
            p=pier.ART/layer['fbx']
            require(digest(p)==layer['fbxSha256'],p.name)
            put(folder/p.name,p.read_bytes())
    for step in ('native','materials'):
        script='World269-'+step+'.py'
        put(dst/script,(LAB/'Tools'/script).read_bytes())

def ocean(p,version):
    import marine
    from PIL import Image
    field=marine.make()
    Image.new('RGB',(4,4),(32,38,41)).save(p/'T_Shelf.png')
    Image.new('L',(4,4),0).save(p/'T_Frost.png')
    put(p/'T_Advection.png',field.read_bytes())
    shader=(LAB/'Tools/World276/Reference.hlsl').read_text('utf8')
    shader=shader[:shader.index('if(selected==0){')]+(HERE/'daybreak.inl').read_text('utf8')
    script=(HERE/'ocean_editor.py').read_text('utf8')
    if iteration(version)>=173:
        import limb_light,foil_cook
        field=(LOTS/'992/field.hlsl').read_text('utf8')
        require(field==foil_cook.shader(),'regenerate 992 before binding orbital sky')
        shader=limb_light.orbit(shader,field)
        script=limb_light.editor(script)
    put(p/'Reference.hlsl',shader)
    put(p/'ocean_editor.py',script)
    return 'FirstHaulOcean','FH_ORBIT_AIR',p/'ocean_editor.py'

def recipe(num,dst,version):
    if num in SHOPS:
        name,module,key=SHOPS[num]
        old=load(OUT/load(OUT/(key+'.json'))['key']/'receipt.json')
        if num==974 and iteration(version)>=170:
            from workstand import packet
            data,plan,rec=packet()
            require(rec['parent']==old['glb'] and rec['source']==digest(HERE/'workstand.py'),'wrong workshop')
            require(rec['glb']==hashlib.sha256(data).hexdigest() and rec['assets']==plan,'missing workshop geometry')
            require(not rec['checks']['intersections'] and not rec['checks']['loose'],'workshop contact')
            store(REL/'bench-source.json',rec)
        else:
            data,plan,*_=import_module(module).packet()
            require(hashlib.sha256(data).hexdigest()==old['glb'] and json.loads(json.dumps(plan))==old['assets'],('source drift',key))
        put(dst/'wharf.glb',data);store(dst/'wharf.json',plan)
        code=dst/'assembly.py'
        put(code,(HERE/'locks_import.py').read_text('utf8').replace('/Game/FirstHaulLocks','/Game/FirstHaul'+name))
        return 'FirstHaul'+name,'FIRST_HAUL_LOCKS',code
    if num in PAINT:
        module,name,env=PAINT[num]
        params=[]
        if num==988:
            from irradiance import field
            params=[field(version)]
        if num==992:params=[dict(motion='local-refraction',origin='K01')]
        if num==993:put(dst/'Config/DefaultEngine.ini',(HOST/'Config/DefaultEngine.ini').read_bytes())
        code=import_module(module).setup(dst,*params)
        return 'FirstHaul'+name,'FIRST_HAUL_'+env,code
    if num in PLATES:
        name,mod,tex=PLATES[num]
        edit=import_module(mod+'_cook')
        (edit.make_print if num==994 else edit.printwork)(dst/(tex+'.png'))
        put(dst/('Isolated'+name),str(num))
        if num==989:put(dst/'SM_SillOuter.fbx',(OUT/'sill/SM_SillOuter.fbx').read_bytes())
        code=dst/(mod+'_editor.py')
        put(code,(HERE/code.name).read_bytes())
        return 'FirstHaul'+name,'FIRST_HAUL_'+name.upper(),code
    if num==987:return ocean(dst,version)
    if num==972:
        import kestrel_cook
        kestrel_cook.source_catalog()
        return 'FirstHaulKestrel','FIRST_HAUL_LOCKS',dst/'keelprints.py'
    if num==991:
        station(dst)
        return 'World269Ready','WAYFARER_WORLD269_FIXED',dst/'World269-native.py'
    if num==990:return 'World271','',None
    raise KeyError(num)

def source(dst):
    return {p.relative_to(dst).as_posix():digest(p) for p in sorted(dst.rglob('*'))
        if p.is_file() and p.name!='sections.json' and p.parts[-2]!='Config'}

def prepare_lots(version,only=()):
    private()
    base=mounted()
    prev=load(SOURCE) if SOURCE.is_file() else {}
    papers=prev.get('lots',{})if prev.get('version')==version else {}
    if only and prev.get('version')!=version:
        # The source frame is unchanged for 171/172. Carry a recipe only if
        # its actual editable inputs still match. Authoring then checks the
        # current compiler, section map and native signatures independently.
        require(set(only)<=STOCK and set(map(int,prev.get('lots',{})))==STOCK,'no complete predecessor')
        require(iteration(version)>iteration(prev['version']),'older edition')
        require(load(REL/'native.json')['recipes']==sig(prev['lots']),'unvalidated predecessor')
        for key,row in prev['lots'].items():
            if int(key) in only:continue
            require(source(LOTS/key)==row['inputs'],('unlisted author change',key))
            papers[key]=row
    for num in sorted(STOCK,key=lambda n:(n==987,n)):
        if only and num not in only:continue
        print('author',num,flush=True)
        dst=LOTS/str(num)
        require(dst.resolve()==dst,'redirected layer')
        dst.mkdir(parents=True,exist_ok=True)
        prefix,key,code=recipe(num,dst,version)
        names=sorted(k for k in base if k.startswith(prefix+'/'))
        require(names and all('pakchunk'+str(num)+'-' in base[k][1]for k in names),('wrong layer',prefix,names[:1]))
        row=dict(folder=prefix,env=key,code=code.name if code else '',assets=names,inputs=source(dst))
        if num==990:row['native']=contacts()
        else:
            require(code.parent==dst,code)
            for f in dst.glob('*.py'):compile(f.read_text('utf8'),str(f),'exec')
        papers[str(num)]=row
        store(SOURCE,dict(version=version,lots=papers))
    if set(map(int,papers))==STOCK:
        print('recipes',len(papers),'assets',sum(len(i['assets'])for i in papers.values()),sig(papers),flush=True)

if __name__=='__main__':prepare_lots(sys.argv[1],list(map(int,sys.argv[2:])))

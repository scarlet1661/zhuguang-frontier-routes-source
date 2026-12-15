"""Convert source art in a dedicated project. No editor windows, PIE or personal saves."""
from foundry59 import *
import native_sill as seat
FLAGS=['-unattended','-NoSplash','-NoSound','-nullrhi','-NoP4','-NoShaderCompile','-notraceserver',
       '-NoLiveCoding','-NoAssetRegistryCache','-NoCrashDialog','-UTF8Output','-stdout','-FullStdOutLogOutput']
FAMILIES=('World261','World276','World279')
ROOMS=('K01HabitatNative','K01CargoNative','K01EngineeringNative')
MARKS=REL/'imports'
def selected(files,folders):
    return sorted(i for i in files if i.split('/')[0]in folders)
def frame_recipe():
    # An unrelated repair to a sky or zone importer must not invalidate an
    # already validated windscreen. Include shared startup and dispatch code.
    import ast
    data=(AUTHOR/'editor59.py').read_text('utf8')
    keep=[ast.get_source_segment(data,node)for node in ast.parse(data).body
          if not isinstance(node,ast.FunctionDef) or node.name not in ('sky','relocate','lot','execute')]
    return sig(keep)

def material_driver():
    """5.9 needs a rendering RHI for RecompileMaterial, including headless jobs.
    Build a separate entry point for this host only. Keep all project/path checks,
    and check shader diagnostics before the source recipe is allowed to save.
    """
    scripts=[AUTHOR/n for n in ('native276.py','stars279.py')]
    scripts.extend(sorted(LOTS.rglob('*.py')))
    scripts.extend([LAB/'Tools/K01Interior'/n for n in ('ue_zone.py','optic_material1064.py')])
    root=AUTHOR/'Bake'
    head=AUTHOR/'editor59.py'
    read='path.read_text(\'utf-8-sig\')'
    checks=("all(w in U.SystemLibrary.get_command_line().lower().split() for w in "
            "('-renderoffscreen','-allowcommandletrendering','-unattended','-nosplash','-nocrashdialog','-run=pythonscript')) "
            "and '-nullrhi' not in U.SystemLibrary.get_command_line().lower()")
    table={}
    for source in [*scripts,head]:
        key=source.relative_to(AUTHOR).as_posix() if source.is_relative_to(AUTHOR) else source.name
        require(key not in table,source.name)
        body=source.read_text('utf-8-sig')
        if source==head:
            require(body.count(read)==1,'check editor driver')
            body=body.replace("def execute(path):","def execute(path):\n    key=path.relative_to(A).as_posix() if path.is_relative_to(A)else path.name\n    src=A/'Bake'/key\n    assert src.resolve()==src and src.is_relative_to(A/'Bake') and sha(src)==read(A/'Bake/scripts.json')[key]")
            body=body.replace(read,"src.read_text('utf-8-sig')").replace("'__file__':str(path)","'__file__':str(src)")
        body,guards=re.subn(r'''['"]-nullrhi['"] in U\.SystemLibrary\.get_command_line\(\)\.lower\(\)''',checks,body)
        require(guards==1 if source==head else guards<=1,'ambiguous driver guard')
        # 5.9 returns actual errors. Do not accept a successfully serialized fallback shader.
        body,compiles=re.subn(r'(\w+\.recompile_material\(\w+\))',r'assert not (shader_errors:=\1),list(shader_errors)',body)
        require(compiles==body.count('.recompile_material('),'missed editor call')
        dst=root/key
        compile(body,str(dst),'exec')
        put(dst,body)
        table[key]=digest(dst)
    put(root/'scripts.json',json.dumps(table,sort_keys=True))
    return root/head.name,table

def authoring(version):
    private()
    meta=load(REL/'base-assets.json')
    old=mounted()
    doc=load(SOURCE)
    require(doc['version']==version and set(map(int,doc['lots']))==STOCK,'incomplete recipes')
    src=doc['lots']
    for n,t in src.items():
        require(t['inputs']==source(LOTS/n),('stale authoring kit',n))
    require(len(meta['native'])==7413 and len(meta['ufs'])==11,'editor inputs')
    sky=selected(old,FAMILIES);zones=selected(old,ROOMS)
    rebuilt=[k for r in src.values() for k in r['assets']]
    allfiles=list(meta['native'])+rebuilt+sky+zones
    require(len(allfiles)==len(set(allfiles))==8100 and set(allfiles)==set(old),'source inventory changed')
    pending=REL/'map-5.9.json'
    for file,info in meta['native'].items():
        expected=load(pending)['map']if file==BASE_MAP and pending.exists()else info['sha']
        if file==BASE_MAP and not pending.exists() and (AUTHOR/'lamp-pass.json').is_file():
            expected=load(AUTHOR/'lamp-pass.json')['light']['native']
        if file==seat.LINER:
            require(expected==seat.ORIGINAL and digest(LAB/info['source'])==seat.ORIGINAL,'unapproved glazing liner input')
            if seat.REPORT.exists():expected=load(seat.REPORT)['liner']
            elif (AUTHOR/'frame-pass.json').exists():expected=load(AUTHOR/'frame-pass.json')['frame']['liner']['native']
        if file==seat.FILE:
            require(expected==seat.OLD and digest(LAB/info['source'])==seat.OLD,'unapproved frame input')
            if seat.REPORT.exists():expected=load(seat.REPORT)['native']
            elif (AUTHOR/'frame-pass.json').exists():expected=load(AUTHOR/'frame-pass.json')['frame']['native']
        require(digest(GAME/file)==expected,('modified native',file))
    for name,h in meta['ufs'].items():require(digest(GAME/name)==h,name)
    for zone,files in meta['interior'].items():
        for f,h in files.items():require(digest(AUTHOR/'Zones'/zone/f)==h,zone+'/'+f)
    for name,h in meta['sky'].items():require(digest(AUTHOR/'Sky'/(name+'.png'))==h,name)
    put(AUTHOR/'editor59.py',(HERE/'editor59.py').read_bytes())
    put(AUTHOR/'native276.py',(LAB/'Tools/World276/native.py').read_bytes())
    code=(LAB/'Tools/World279/material.py').read_text('utf8')
    obsolete='root.name=="20261029-200714-340daa6c"'
    require(code.count(obsolete)==1,'sky author changed')
    put(AUTHOR/'stars279.py',code.replace(obsolete,'root==Path(os.environ["ZG59_PRIVATE"]) and (root/".firsthaul59").is_file() and U.SystemLibrary.get_engine_version().startswith("5.9.")'))
    for f in ['editor59','native276','stars279']:
        p=AUTHOR/(f+'.py');compile(p.read_text('utf-8-sig'),str(p),'exec')
    _,compiler=material_driver()
    todo=[]
    def add(key,values):
        v=dict(values,task=key)
        if key!='frame':
            v['editor59']=sig({name:h for name,h in compiler.items() if name in (
                'editor59.py','Lots/'+key+'/'+str(values.get('code')),*{'sky':('native276.py','stars279.py'),'zones':('ue_zone.py','optic_material1064.py')}.get(key,()))})
        v['signature']=sig(v)
        todo.append(v)
    glass=load(REL/'skin-source.json')['parts']['frame']
    require(digest(seat.CORNERS)==glass,'window trim markers')
    add('frame',dict(assets=[seat.FILE,seat.LINER],original=seat.OLD,backing=seat.ORIGINAL,cut=glass,
                     generator={f.name:digest(f) for f in sorted((HERE/'editor_frame').glob('FirstHaulFrame.*'))},
                     editor=frame_recipe()))
    if seat.REPORT.is_file():
        report=load(seat.REPORT)
        require(report['original']==seat.OLD and report['report']['signature']==todo[-1]['signature'],'stale frame source')
    add('sky',dict(assets=sky,sources=meta['sky'],recipe=[digest(p) for p in (AUTHOR/'Sky/textures.json',AUTHOR/'native276.py',AUTHOR/'stars279.py',HOST/'SourceData/Reference276.hlsl',HOST/'Input279/Stars.hlsl')]))
    script=LAB/'Tools/K01Interior/ue_zone.py'
    add('zones',dict(assets=zones,script=str(script),inputs=[digest(script),digest(script.with_name('optic_material1064.py')),sig(meta['interior'])]))
    for n,v in sorted(src.items(),key=lambda row:row[0]=='987'):
        if n in ('991','990'):continue
        add(n,v)
    # Keep the map recipe independent of all material imports. DuplicateActor
    # dereferences GUnrealEd in 5.9; that global is null in a Python commandlet.
    module=HOST/'Plugins'/seat.STEP/'Source'/seat.STEP
    helpers={}
    for ext in ('.cpp','.h'):
        path=module/('FirstHaulLamp'+ext)
        put(path,(HERE/'editor_frame'/path.name).read_bytes())
        helpers[path.name]=digest(path)
    driver=(AUTHOR/'editor59.py').read_text('utf-8-sig')
    old="inst=actors.duplicate_actor(donor)\n        assert inst and actors.destroy_actor(subject)"
    require(driver.count(old)==1,'fixture migration entry changed')
    driver=driver.replace(old,"inst=U.FirstHaulLamp.replace_fixture(subject,donor)\n        assert inst")
    tint="U.Color(*d['srgbColor'],255)"
    require(driver.count(tint)==1,'fixture tint recipe changed')
    driver=driver.replace(tint,"U.Color(r=d['srgbColor'][0],g=d['srgbColor'][1],b=d['srgbColor'][2],a=255)")
    driver=driver.replace("assert [color.r,color.g,color.b]==d['srgbColor']","assert [color.r,color.g,color.b]==d['srgbColor'],(color,d['srgbColor'])")
    compile(driver,'fixture59.py','exec')
    put(AUTHOR/'fixture59.py',driver)
    add('lamp',dict(assets=[BASE_MAP],original=EDIT,transform=digest(AUTHOR/'lamp.json'),
                    generator=helpers,driver=digest(AUTHOR/'fixture59.py')))
    print(len(allfiles),'unique. Rebuild',len(rebuilt),'+',len(sky),'+',len(zones),'; migrate one map light.',flush=True)
    return todo,src
def write_job(job):
    store(AUTHOR/'batch.json',job)
    for entry in job:
        marker=AUTHOR/(entry['task']+'-pass.json')
        if marker.exists():
            require(marker.resolve()==marker and marker.stat().st_nlink==1,'linked receipt')
            marker.unlink()
def rollback_one(batch):
    # Only entered after the private editor process has terminated. Each task
    # writes its marker last. Keep all completed groups, unwind the interrupted one.
    current=next((q for q in batch if not readback(q)),None)
    if not current:return
    key=current['task']
    if key.endswith('-open')or key.startswith('w269-'):return
    private()
    inventory=load(REL/'base-assets.json')['native']
    paths=[]
    for name in current['assets']:
        path=GAME/name
        require(path.resolve()==path and path.is_relative_to(GAME) and path.suffix in ('.uasset','.umap')
                and not path.is_symlink() and (not path.exists() or (path.is_file() and path.stat().st_nlink==1)),name)
        original=inventory.get(name)
        if original:
            require(name in (seat.FILE,seat.LINER,BASE_MAP),'foreign existing asset')
            source=LAB/original['source']
            require(source.resolve()==source and source.is_relative_to(LAB) and digest(source)==original['sha'],name)
        else:require(name in mounted() and path.suffix=='.uasset' and key not in ('frame','lamp'),name)
        paths.append((path,original))
    for path,original in paths:
        if original:
            transfer(LAB/original['source'],path,original['sha'])
        elif path.is_file():path.unlink()
    print('Restored private group',key,'only. All preceding checks retained.',flush=True)

def invoke(label,files,jobs):
    write_job(jobs)
    fixture=any(j['task'].startswith('lamp') for j in jobs)
    if fixture:require(all(j['task'].startswith('lamp') for j in jobs),'map must run alone')
    material=not fixture and any(not j['task'].startswith(('frame','w269-native'))for j in jobs)
    flags=FLAGS if not material else [f for f in FLAGS if f not in ('-nullrhi','-NoShaderCompile')]+['-AllowCommandletRendering','-RenderOffScreen']
    if any(j['task'].startswith(('sky','w269-materials')) for j in jobs):
        # A placeholder during async texture build reports a 1x1 / proxy size.
        flags=[*flags,'-ini:Engine:[SystemSettings]:Editor.AsyncTextureCompilation=0']
    entry=AUTHOR/('fixture59.py'if fixture else 'Bake/editor59.py'if material else 'editor59.py')
    command=[files['editor'],PROJECT,'-run=pythonscript','-script='+str(entry),*flags]
    with reserve('cook',timeout=600):
        try:
            log=run(label,command,env={'ZG59_PRIVATE':str(HOST)})
            for job in jobs:
                proof=readback(job)
                require(proof is not None,('no editor pass',job['task']))
        except (RuntimeError,ValueError,subprocess.TimeoutExpired):
            rollback_one(jobs)
            raise
    return log
def readback(job):
    marker=AUTHOR/(job['task']+'-pass.json')
    if not marker.is_file():return
    report=load(marker)
    if report['signature']==job['signature'] and report['engine'].startswith('5.9.'):return report
def editor(files,project=PROJECT):
    name=project.stem+'Editor'
    with reserve('build',timeout=600):
        return run('compile-'+name,[files['dotnet'],files['ubt'],name,'Win64','Development',f'-Project={project}',
                '-WaitMutex','-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=10','-log='+str(REL/(name+'.log'))],cwd=project.parent,deadline=4*3600)
def hashes(names):
    return {n:digest(GAME/n) for n in names}
def reusable(job,spec):
    path=MARKS/(job['task']+'.json')
    if not path.exists():return False
    rec=load(path)
    return (rec['signature']==job['signature'] and rec['engine']==spec['version']
            and all((GAME/k).is_file()for k in job['assets'])and hashes(job['assets'])==rec['native'])
def remember(job,spec,log):
    h=hashes(job['assets'])
    store(MARKS/(job['task']+'.json'),dict(signature=job['signature'],engine=spec['version'],native=h,log=log))
def hull(job):
    num=job['task']
    slots=load(AUTHOR/('locks-'+num+'.json'))
    plan=load(LOTS/num/'wharf.json')
    require({r['name'] for r in slots}==set(plan),'unmapped components')
    for r in slots:
        row=plan[r['name']]
        require(r['triangles']==row['triangles'] and sorted(r['materials'])==sorted(row['materials']),('material drift',r))
    if num=='972':
        require(load(LOTS/num/'sections.json')==slots,'skin audit drift')
        # The runtime binds by element number. A permutation can swap a lens and its bezel.
        for row in slots:
            require(row['materials']==plan[row['name']]['materials'],('skin slot order',row['name']))
    else:
        sheet=load(OUT/(SHOPS[int(num)][2]+'.json'))
        old=load(OUT/sheet['key']/'receipt.json')
        if 'code' in old:require([q['materials']for q in slots]==[plan[q['name']]['materials']for q in slots],'dock section map')
    return dict(triangles=sum(q['triangles'] for q in slots),source=sig(plan),native=sig(slots))
def import_group(files,spec,jobs):
    # Once a job has completed in full, never touch its source or save it a second time.
    todo=[q for q in jobs if not reusable(q,spec)]
    if not todo:return
    batch=[j for j in todo if readback(j)is None]
    for q in batch:
        if q['task']=='frame':
            require(digest(GAME/seat.FILE)==seat.OLD and digest(GAME/seat.LINER)==seat.ORIGINAL and digest(seat.CORNERS)==q['cut'],'wrong window original')
        elif q['task']=='lamp':
            require(digest(GAME/BASE_MAP)==EDIT,'changed source')
        else:require(not any((GAME/k).exists() for k in q['assets']),('uncommitted native data',q['task']))
    log=invoke('import-'+batch[0]['task'],files,batch)if batch else dict(resume='validated outputs')
    reopen=[dict(q,task=q['task']+'-open')for q in todo if q['task']in ('lamp','sky','frame')]
    if reopen:log['reload']=invoke('reopen-'+reopen[0]['task'].split('-')[0],files,reopen)
    for q in todo:
        key=q['task']
        report=readback(q)
        require(report is not None,key)
        if key in ('lamp','sky','frame'):
            check=readback(dict(q,task=key+'-open'))
            require(check==dict(report,key=key+'-open'),('reopen mismatch',key))
            if key=='frame':
                require(check['frame']['native']==digest(GAME/seat.FILE)!=seat.OLD,'missing cut')
                require(check['frame']['liner']['native']==digest(GAME/seat.LINER)!=seat.ORIGINAL,'missing inner glazing changes')
                store(seat.REPORT,dict(original=seat.OLD,native=check['frame']['native'],report=check,
                                      backing=seat.ORIGINAL,liner=check['frame']['liner']['native']))
            if key=='lamp':
                require(check['light']['native']==digest(GAME/BASE_MAP)!=EDIT,'stale map light')
                store(REL/'map-5.9.json',dict(original=EDIT,map=digest(GAME/BASE_MAP),report=check))
        if key=='zones':
            got=load(AUTHOR/'Zones/imported.json')
            require(set(got)==set(ZONES) and sum(len(x)for x in got.values())==137,'incomplete interior')
            store(REL/'zones-5.9.json',got)
        if q.get('env')=='FIRST_HAUL_LOCKS':store(MARKS/(key+'-slots.json'),hull(q))
        remember(q,spec,log)
def import_contacts(files,spec,data):
    job=dict(data,task='990',signature=sig(data))
    if reusable(job,spec):return
    require(all(digest(CONTACTS/k)==v for k,v in data['native'].items()),'changed contact compiler')
    log={'compile':editor(files,C_PRJ)}
    with reserve('cook',timeout=600):
        log['import']=run('collisions',[files['editor'],C_PRJ,'-run=HarbourCollisions',*FLAGS],cwd=CONTACTS)
    require(load(pier.REFERENCE)==load(CONTACTS/'SourceData/world271-runtime.json'),'actor or anchor changed')
    require(load(CONTACTS/'Automation/Evidence/world271-prepare.json')['passed'],'collision construction failure')
    for k in job['assets']:transfer(CONTACTS/'Content'/k,GAME/k)
    remember(job,spec,log)
def import_stations(files,spec,data):
    job=dict(data,task='991',signature=sig(data))
    if reusable(job,spec):return
    for n,h in data['inputs'].items():
        if n.endswith('.py'):continue
        require(n.startswith('Input/') or n=='world269-marker.json',n)
        transfer(LOTS/'991'/n,HOST/n,h)
    history=OUT.with_name('World269-20261031')
    plan=load(HOST/'Input/plan.json')
    proof=load(history/'native-independent.json')
    require(proof['passed'] and all(r['passed'] for r in proof['meshes']),'missing original geometry evidence')
    log={}
    for step in ['native','materials']:
        output=('materials-' if step=='materials' else '')+'create-result.json'
        frozen=Path(load(history/(step+'-run.json'))['evidence'])
        prev=load(frozen/output)
        script='World269-'+step+'.py'
        detail=dict(script=script,signature=job['signature'],assets=job['assets'] if step=='materials'else[])
        key='w269-'+step
        if not (HOST/output).exists():log[key]=invoke(key,files,[dict(detail,task=key)])
        now=load(HOST/output)
        bad=lambda r:[x for x in r['checks']if not x['passed']]
        require(now['completed'] and bad(now)==bad(prev) and (step=='native'or now['passed']),str(bad(now)[:2]))
        log[key+'-reload']=invoke(key+'-reload',files,[dict(detail,task=key+'-reload')])
        again=load(HOST/output.replace('create','reload'))
        require(again['completed'] and bad(again)==bad(now),'station reload')
        checked=[]
        for r in plan['units']:
            for part in r['lods']:
                name=(r['unit']+'_ReadyLOD'+str(part['lod'])) if step=='materials' else Path(part['fbx']).stem
                file=name+'-render.json'
                expected=load(frozen/('reload-'+file))
                for phase in ['create','reload']:
                    require(load(HOST/(phase+'-'+file))==expected,('geometry drift',phase,name))
                checked.append(digest(HOST/('reload-'+file)))
        require(len(checked)==proof['meshCount']==114,'missing station geometry')
        log.setdefault(key,{})['checked']=checked
    remember(job,spec,log)

def retire_lot(job,spec,snapshot):
    # Only a private cook with an intact, independently restorable group may
    # exchange previously certified inputs. Never infer ownership from an ID.
    if job['task'] not in ('972','973','987','988') or reusable(job,spec) or readback(job):return
    key=job['task']
    files=job['assets']
    if not any((GAME/name).exists() for name in files):return
    private()
    history=REL/snapshot
    require(re.fullmatch(r'revision[0-9]{3,4}',snapshot) and history.resolve()==history,'private archive required')
    checkpoint=load(history/'native.json')
    inputs=load(history/'recipes.json')['lots']
    require(checkpoint['recipes']==sig(inputs) and checkpoint['engine']==spec,'different predecessor')
    old=load(MARKS/(key+'.json'))
    require(old==load(history/'stamps'/(key+'.json')) and old['signature']!=job['signature'],'stale/unchanged import')
    require(files==inputs[key]['assets'] and set(files)==set(old['native']),'changed asset list')
    for name in files:
        path=GAME/name
        copy=history/'Content'/name
        require(path.resolve()==path and path.is_relative_to(GAME) and path.suffix=='.uasset'
                and path.stat().st_nlink==1 and path.is_file() and copy.resolve()==copy
                and copy.is_relative_to(history/'Content') and not path.samefile(copy),name)
        require(digest(path)==digest(copy)==old['native'][name]==checkpoint['assets'][name],('changed native',name))
    # Reuse the existing guarded unwind. Interrupted imports have the same
    # cleanup. The immutable checkpoint and the previous playable stay intact.
    rollback_one([job])

def import_all(version,check=False,*,prior=None):
    jobs,src=authoring(version)
    if check:return
    files,spec=discover()
    MARKS.mkdir(exist_ok=True)
    with acceptance_session():
        log=editor(files)
        if prior:
            require(iteration(version)>int(prior),'use an earlier revision')
            for job in jobs:retire_lot(job,spec,'revision'+prior)
        import_group(files,spec,jobs[:1])
        require(jobs[-1]['task']=='lamp','missing light job')
        import_group(files,spec,jobs[1:-1])
        import_group(files,spec,jobs[-1:])
        import_contacts(files,spec,src['990'])
        import_stations(files,spec,src['991'])
        expected=hashes(mounted())
        store(REL/'native.json',dict(engine=spec,compile=log,assets=expected,recipes=sig(src)))
        print('native',len(expected),sig(expected),flush=True)

if __name__=='__main__':import_all(sys.argv[1],'--check'in sys.argv,prior=sys.argv[sys.argv.index('--prior')+1] if '--prior' in sys.argv else None)

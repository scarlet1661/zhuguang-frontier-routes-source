"""Bounded real-client checks for the independently packaged playable preview."""
import datetime, importlib.util, os, shutil, subprocess, sys, time, uuid
from pathlib import Path
sys.dont_write_bytecode=True
from package import LAB,OUT,DEST,TOOLS,read,write,sha,guard,paths
spec=importlib.util.spec_from_file_location('render272',TOOLS/'World272/render.py')
# That module imports 'shipping'; use its directory only for its existing idle gate.
sys.path.insert(0,str(TOOLS/'World272'))
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)

def run(mode):
    approach=mode in ('yaw720','yaw1080','overspeed720','overspeed1080','stop720','stop1080')
    handoff=mode in ('handoff720','handoff1080')
    films={'window-seat720':56,'window-before720':57,'window-chase720':58}
    reveals={'switch720':59,'switch1080':59,'reverse720':60,'reverse1080':60}
    if mode in reveals:films[mode]=reveals[mode]
    film=mode in films
    returning=mode in ('return720','return1080')
    business=mode in ('business720','business1080')
    medical={'keep720':'keep','thermal720':'insulation','reliable1080':'reliability'}.get(mode)
    title=mode in ("title720","title1080")
    signed_damage=mode in ("risk720","risk1080")
    encounter=signed_damage or mode in ("encounter720","encounter1080")
    pursuit=mode in ("pursuit720","pursuit1080")
    defense=mode in ("defense720","defense1080")
    incoming=mode in ("incoming720","incoming1080")
    patch=mode in ("patch720","patch1080")
    crew_work=mode in ("crewdrive720","crewdrive1080")
    kit_port=mode in ("portkit720","portkit1080")
    drive_work=crew_work or kit_port or mode in ("drivework720","drivework1080")
    yard=drive_work or mode in ("yard720","yard1080")
    drive=mode in ("drive720","drive1080")
    supplies=mode in ("supply720","supply1080")
    locker=mode in ("locker720","locker1080")
    plume=mode in ("plume720","plume1080")
    shield=mode in ("shield720","shield1080")
    mine_ledger=mode in ('ledger720','ledger1080','offers720','offers1080')
    ore_delivery=mode in ('ore720','ore1080')
    ledger_ending=mode in ("relayledger720","relayledger1080","meadowledger720","meadowledger1080")
    partial_sale=mode in ("partial720","partial1080")
    parts_flow=partial_sale or mode in ("parts720","parts1080")
    assert ledger_ending or parts_flow or ore_delivery or mine_ledger or mode=="robot720" or yard or supplies or locker or plume or patch or drive or shield or incoming or defense or pursuit or encounter or title or approach or handoff or film or returning or business or medical or mode in ('flow','repair1080','repair720','workbench1080','workbench720','unload1080','unload720')
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    paths();s=read(OUT/'static.json');root=Path(s['root']);exe=Path(s['exe'])
    assert root==DEST/'Windows' and s['purpose']=='standalone-playable-preview'
    assert all(sha(root/r)==h for r,h in s['hashes'].items())
    identifier=uuid.uuid4().hex
    output=LAB/'Automation/Evidence/ShippingAcceptance'/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-playable273-'+mode+'-'+identifier[:8])
    fixture=root/'WayfarerCandidate/Automation/Verification'/('save_package_'+identifier)
    output.mkdir(parents=True);fixture.mkdir(parents=True)
    size=720 if mode.endswith('720') else 1080
    phases=(0,1,2,3) if mode=='flow' else (48,49) if mode.startswith('workbench') else (50,) if mode.startswith('unload') else (26,27)
    if encounter:phases=(73,74)
    if incoming:phases=(77,)
    if shield:phases=(78,)
    if drive:phases=(79,)
    if supplies:phases=(84,85)
    if locker:phases=(83,)
    if plume:phases=(82,)
    if patch:phases=(80,)
    if ledger_ending:
        phases=(93,) if mode.startswith("relay") else (94,95)
        previous=read(LAB/'Automation/Evidence/Partial350/normal/partial1080.json')
        seed=Path(previous['fixture'])/'campaign-unreal.json'
        assert seed.resolve().is_relative_to(LAB/'Builds/Wayfarer-Playable-350/Windows/WayfarerCandidate/Automation/Verification') and sha(seed)=='7c15257a2501795bc2935b45e8eb769bcd067dccea78a336d2bb320f50e739ae'
        shutil.copyfile(seed,fixture/'campaign-unreal.json')
    if parts_flow:
        phases=(91,92) if partial_sale else (89,90)
        seed=LAB/'Automation/Evidence/Parts349/accepted-main348.json'
        assert sha(seed)=='695e2978d025bbdb6889c6b108a73d9bc284ff3a6b98d8d3257722d3047cc046'
        shutil.copyfile(seed,fixture/'campaign-unreal.json')
    if ore_delivery:
        phases=(87,88)
        seed=LAB/'Automation/Evidence/Ore348/mine-ready.json'
        assert sha(seed)=='3f05bf46216ddb4c0dc2b57b5471ad2666051c2e1dc1ad3ec95cd95c14c6e93b'
        shutil.copyfile(seed,fixture/'mine-ready.json')
    if mine_ledger:
        phases=(86,)
        journey=LAB/'Automation/Evidence/Supply345/20261104-131439-039637/journey.json'
        assert sha(journey)=='8de51e0334da8d8e1f5812aea03ab9e1b9f5a6038a8a9a9bf83e23e725f4a0f7'
        write(fixture/'settled-mine.json',read(journey)['finalState'])
    if yard:
        import json
        phases=(80,)
        pin=read(LAB/'Automation/Evidence/Return340/development.json')
        journey=LAB/pin['journey']
        assert journey.resolve().is_relative_to((LAB/'Automation/Evidence').resolve()) and sha(journey)==pin['sha256']
        raw=journey.read_text('utf-8-sig').split('"returnChoiceSeed":',1)[1].lstrip()
        _,end=json.JSONDecoder().raw_decode(raw)
        seed=fixture/'audit-seed.json'
        seed.write_bytes(raw[:end].encode('utf-8-sig'))
        assert sha(seed)==pin['seedSha256']
        if drive_work:
            # A synthetic legacy opening balance lets the player buy supplies.
            # Keep the signed route, combat epoch and empty cabinet from the native fixture.
            campaign=json.loads(raw[:end])
            economy=campaign['economy']
            assert campaign['credits']==economy['opening']==0 and campaign['paid']==economy['legacy_paid']==[]
            campaign['credits']=economy['opening']=1010
            campaign['paid']=['legacy-training-freight']
            economy['legacy_paid']=list(campaign['paid'])
            write(seed,campaign)
    if mode=="robot720":phases=(81,)
    if defense:phases=(76,)
    if pursuit:phases=(75,)
    if title:phases=(68,69,70,71,72) if size==720 else (69,)
    if approach:phases=(55,) if mode.startswith('stop') else (51,) if mode.startswith('yaw') else (52,)
    if film:phases=(films[mode],)
    if handoff:
        phases=(53,54)
        seed=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c/Automation/Verification/save_processing268_156EE2F44112F97DC78B46BDEC424CDC/save_chain/campaign-unreal.json.upgrade-v11-a341f55b81d28399a3ec99b900a3f9301e7ec08ec880d4ddc926f1e290e01501'
        assert sha(seed)=='e167d9612d18f9bb060f377a24a743c3fbc8ac8bfe737d8b495146f030e3aefd'
        shutil.copyfile(seed,fixture/'ore-seed.json')
    if returning:phases=(61,62,63)
    if business or medical:
        phases=(66,67) if medical else (64,65)
        parent=LAB/'Automation/Evidence/RepairResume312'
        source=Path(read(parent/'verified.json')['native']).parent/'phase-3.json'
        assert source.resolve().is_relative_to(parent.resolve()) and sha(source)=='d2939a09d4f860727bfdb60773a9669186e93a9069998ffd0c2c434fbebd2275'
        persisted=read(source)
        assert persisted['passed'] and persisted['start']==persisted['end']
        write(fixture/'settled-medical.json',persisted['end'])
        if medical:(fixture/'medical-choice.txt').write_text(medical,encoding='ascii')
    if mode.startswith('unload') or returning:
        audit=read(LAB/'Automation/Evidence/Workbench300/verified.json')
        assert audit['passed'] and audit['candidateAccepted'] and audit['hostRestored'] and audit['unloadTracePassed']
        seed=read(Path(audit['native']))['unloadC4']
        assert seed['waitPreservesCargo'] and seed['relayRejectsActions']
        write(fixture/'arrival-300.json',seed['arrival'])
    if patch or drive or shield or incoming or defense or pursuit or mode.startswith('unload') or approach or handoff or film or returning or business or medical:
        # Leave enough wall-clock time in each eight-frame hold for the 10 Hz Slate refresh.
        config=fixture/'UserData/Saved/Config/Windows'
        config.mkdir(parents=True)
        (config/'GameUserSettings.ini').write_text('[/Script/Engine.GameUserSettings]\nVersion=5\nFrameRateLimit=24.0\n','utf8')
        (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=24\n','utf8')
    if mode.startswith('workbench') or approach or film:
        seed=LAB/'Automation/Evidence/Flight291-20261101/native/182552/flight291-native.json'
        assert sha(seed)=='c0d90772973970bc91c4295c465cc0f654269c49eec0c6143d59df71603ffb59'
        write(fixture/'industrial-298.json',read(seed)['finalState'])
    state=dict(task='MAIN273',mode=mode,resolution=[size*16//9,size],output=str(output),fixture=str(fixture),
        exe=str(exe),sha256=sha(exe),passed=False,pid=None,phases=[],personalSaveAccessed=False,
        desktopUpdated=False,osInput=False,nativeWindows=0)
    def record():write(output/'status.json',state);write(OUT/(mode+'.json'),state)
    record();proc=None;reader=None;observations=[]
    try:
        gate.low_load(output)
        started=datetime.datetime.now().astimezone().isoformat()
        guard.security_events(started,exe,output/'security-before.json')
        reader=guard.GpuLoad()
        for phase in phases:
            assert not guard.player_activity(guard.processes())
            assert not (LAB/'Automation/stop-shipping-acceptance').exists()
            args=[str(exe),'-WayfarerPackageAudit','-WayfarerAuditId='+identifier,'-WayfarerAuditPhase='+str(phase),
                '-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound',
                '-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed',
                '-ForceRes',f'-ResX={size*16//9}',f'-ResY={size}']
            prior=guard.kernel.SetErrorMode(0x8003)
            if yard:args.extend(['-WayfarerYardPreview','-WayfarerReturnStopover'])
            if drive_work:args.append('-WayfarerDriveWork342')
            if kit_port:args.append('-WayfarerPortSupply345')
            if crew_work:args.append('-WayfarerCrewWork344')
            if crew_work and os.environ.get('WF364_CREW_LEDGER')=='1':args.append('-WayfarerDriveLedger364')
            if mode=='crewdrive1080':args.append('-WayfarerCrewTakeover344')
            if signed_damage:
                args.append('-WayfarerSignedDamage343')
                if size==1080:args.append('-WayfarerBrake343')
            try:
                with (output/f'phase-{phase}.log').open('wb') as log:
                    proc=subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            finally:guard.kernel.SetErrorMode(prior)
            state.update(pid=proc.pid,phase=phase,state='running');record()
            print(mode,phase,'PID',proc.pid,flush=True)
            start=last=time.monotonic();busy=None
            while proc.poll() is None:
                assert not (LAB/'Automation/stop-shipping-acceptance').exists()
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0
                snap=guard.processes();guard.require_no_authorization(snap,output/f'authorization-{phase}.json',proc.pid)
                assert not guard.player_activity(snap,proc.pid),'Player became active; deferred'
                assert not guard.endpoints(proc.pid),'Unexpected network endpoint'
                now=time.monotonic()
                if now-last>=1:
                    row=reader.sample(proc.pid);observations.append(row);last=now
                    busy=(busy if busy is not None else now) if row['externalBusyPercent']>40 else None
                    assert busy is None or now-busy<15,'External GPU workload resumed'
                assert now-start<360,'Client timed out'
                time.sleep(.05)
            report=read(fixture/f'phase-{phase}.json');write(output/f'phase-{phase}.json',report)
            assert proc.returncode==0 and report['passed'],[c for c in report['checks'] if not c['pass']]
            assert report['actualPackagedClient'] and not report['personalSaveAccessed'] and not report['nativeWindow']
            state['phases'].append(phase);state.update(pid=None);record()
        for p in fixture.glob('*.png'):shutil.copy2(p,output/p.name)
        if ledger_ending:
            from Workflow.media import collect_fixture
            first=read(output/f'phase-{phases[0]}.json')['presentationMetrics']
            captures=first['screens']
            assert captures and all((output/row['file']).stat().st_size>1024 for row in captures)
            if mode.startswith('meadow'):
                resumed=read(output/'phase-95.json')['presentationMetrics']
                assert first['offer']['destination']==first['delivery']==resumed['delivery']
                # Session.loaded is a count of 4-U contract batches; the offer is in U.
                assert first['loaded']==resumed['loaded'] and first['offer']['units']==4*first['loaded']
                assert first['stage']==resumed['stage'] and first['credits']==resumed['credits']==3961
            state['seedSha256']=sha(seed)
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if parts_flow:
            from Workflow.media import collect_fixture
            first=read(output/f'phase-{phases[0]}.json')['presentationMetrics']
            reopened=read(output/f'phase-{phases[1]}.json')['presentationMetrics']
            assert first['credits']==reopened['credits'] and first['saleProceeds']==reopened['saleProceeds'] and len(first['images'])==(8 if partial_sale else 6)
            if partial_sale:
                assert first['ledgerCost']==606 and first['credits']==3555+first['saleProceeds']
                rows={r['port']:r for r in first['comparison']['rows']}
                assert rows['haven']['total']==first['restQuote'] and not rows['haven']['estimated']
                assert all(rows[port]['estimated'] and rows[port]['cost']==606 for port in ('relay','meadow'))
            state['seedSha256']=sha(seed)
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if ore_delivery:
            from Workflow.media import collect_fixture
            first=read(output/'phase-87.json')['presentationMetrics']
            reopened=read(output/'phase-88.json')['presentationMetrics']
            assert first['passed'] and reopened['passed'] and first['credits']==reopened['credits']
            assert len(first['images'])==7 and all((output/r['file']).stat().st_size>1024 for r in first['images'])
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if mine_ledger:
            from Workflow.media import collect_fixture
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
            images=read(output/'phase-86.json')['presentationMetrics']['images']
            frames=('settled','history','offer','away','loading','ready') if s.get('version',0)>=347 else ('settled','history','offer','loading')
            assert [r['file'] for r in images]==['mine-'+name+'.png' for name in frames]
            assert all((output/r['file']).stat().st_size>1024 for r in images)
            if mode.startswith('offers'):
                from PIL import Image
                # Slate returns the correct text even if its numeric font rendered no Chinese glyphs.
                # Sample the first remote pickup port, excluding the heading, focus stripe and border.
                with Image.open(output/'mine-away.png') as frame:
                    rect=tuple(round(v*size/1080) for v in (982,285,1192,331))
                    ink=sum(frame.crop(rect).convert('L').histogram()[145:])
                    state['pickupPortInkPixels']=ink
                    assert ink>=100*(size/1080)**2,'The pickup port is blank in the rendered remote list'
        if yard:
            from Workflow.media import collect_fixture
            metrics=read(output/'phase-80.json')['presentationMetrics']
            frames=['choice','haven','resumed','yard-inspect','yard-quote','yard-own','stopover-order']
            if drive_work:frames=['drive-damaged',*frames,'drive-equipped','drive-patched']
            if kit_port:
                index=frames.index('drive-equipped')
                frames[index:index]=['port-nokit','port-supply','port-retry']
            if crew_work:frames[-1:-1]=['crew-arrived','crew-bypass','crew-console']
            if crew_work and os.environ.get('WF364_CREW_LEDGER')=='1':
                frames+=['crew-ledger','crew-history']
                summary=metrics['ledger']; window=summary['completed']
                assert window['crewCost']==80 and window['realized']==window['cashDelta']==1446
                assert summary['credits']==2456 and metrics['finalState']['stage']=='settled'
            assert metrics['passed'] and [r['file'] for r in metrics['samples']]==['return-'+f+'.png' for f in frames]
            assert all((output/r['file']).stat().st_size>1024 for r in metrics['samples'])
            state['seedSha256']=sha(seed)
            if drive_work:
                state['baseSeedSha256']=pin['seedSha256']
                state['syntheticOpeningCredits']=1010
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if supplies:
            from Workflow.media import collect_fixture
            assert all((output/f"supply-{name}.png").is_file() for name in ("counter","locker"))
            state["duplicateScreenshotBytesRemoved"]=collect_fixture(fixture,output,True)
        if locker:
            from Workflow.media import collect_fixture
            assert all((output/f"locker-{name}.png").is_file() for name in ("full","pull","one","empty"))
            state["duplicateScreenshotBytesRemoved"]=collect_fixture(fixture,output,True)
        if plume:
            from Workflow.media import collect_fixture
            assert all((output/f'plume-{name}.png').is_file() for name in ('boost','coast','isolated','trimmed','limited','unbalanced'))
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if patch:
            from Workflow.media import collect_fixture
            assert all((output/('patch-'+name+'.png')).is_file() for name in ('station','bypass','limited','arrival'))
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if drive:
            from Workflow.media import collect_fixture
            assert all((output/('drive-'+name+'.png')).is_file() for name in ('contact','drift','trim','guarded'))
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if shield:
            from Workflow.media import collect_fixture
            assert all((output/('shield-'+name+'.png')).is_file() for name in ('aft','flank','reserve'))
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if incoming:
            from Workflow.media import collect_fixture
            assert all((output/('incoming-'+name+'.png')).is_file() for name in ('aim','launch','hit','pass'))
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if defense:
            from Workflow.media import collect_fixture
            assert all((output/('defense-'+name+'.png')).is_file() for name in ('straight','fire','break'))
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if pursuit:
            from Workflow.media import collect_fixture
            rows=read(output/'phase-75.json')['presentationMetrics']['samples']
            assert [r['profile'] for r in rows]==['light','full','damaged','patrol']
            assert all((output/('pursuit-'+r['profile']+'.png')).is_file() for r in rows)
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if encounter:
            from Workflow.media import collect_fixture
            assert all((output/('intercept-'+frame+'.png')).is_file() for frame in ('offer','contact','escaping','reopened','clear','delivered'))
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if title:
            from Workflow.media import collect_fixture
            for phase in phases:
                assert (output/f'title-{phase}.png').is_file()
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if medical:
            from Workflow.media import collect_fixture
            for n,count in ((66,5),(67,4)):
                part=read(output/f'phase-{n}.json')['presentationMetrics']
                assert part['passed'] and part['kit']==medical and len(part['images'])==count
                assert all((output/r['file']).is_file() for r in part['images'])
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if business:
            from Workflow.media import collect_fixture
            for n,expected in ((64,7),(65,3)):
                part=read(output/f'phase-{n}.json')['presentationMetrics']
                assert part['passed'] and len(part['images'])==expected
                assert all((output/row['file']).is_file() for row in part['images'])
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if handoff:
            a=read(output/'phase-53.json')['presentationMetrics']
            b=read(output/'phase-54.json')['presentationMetrics']
            assert a['passed'] and b['passed'] and a['contract']==b['contract']=='BR-002' and a['creditsAfter']==b['creditsAfter']
            rows=a['images']
            assert [r['event'] for r in rows]==['approach','stopped','docking','berthed','write-failed','fetch','first-carry','first-received','browse','parked']
            assert all(r['contract']=='BR-002' and (output/r['file']).is_file() for r in rows)
            assert rows[1]['speedMps']==0 and all(not r['dock'] for r in rows[:3]) and all(r['dock']=='relay' for r in rows[3:])
            assert [r['deliveryButton'] for r in rows]==[False]*3+[True]*2+[False]*5
            assert rows[4]['saveFailed'] and not rows[4]['cargoBusy']
            assert [(r['pending'],r['received']) for r in rows[5:]]==[(20,0),(20,0),(12,8),(12,8),(0,20)]
            assert rows[6]['cargoOnBoard']==16 and rows[-1]['cargoOnBoard']==4
            sys.path.insert(0,str(TOOLS))
            from Workflow.media import collect_fixture
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if returning:
            from Workflow.media import collect_fixture
            portions=[read(output/f'phase-{n}.json')['presentationMetrics'] for n in phases]
            load_frames=11 if s['version']>=310 else 7
            assert all(j['passed'] for j in portions) and [len(j['images']) for j in portions]==[7,load_frames,0]
            for j in portions:
                for row in j['images']:assert row['ore']==4 and (output/row['file']).is_file()
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if film:
            from Workflow.media import collect_fixture
            rows=read(output/f'phase-{phases[0]}.json')['presentationMetrics']['images']
            assert len(rows)>105 and rows[-1]['dock']=='relay' and all(r['frame']==i for i,r in enumerate(rows))
            shots=[r for r in rows if 'file' in r]
            assert (len(shots)>=10 if mode in reveals else len(shots)==len(rows)) and all((output/r['file']).is_file() for r in shots)
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        if approach:
            sys.path.insert(0,str(TOOLS))
            from Workflow.media import collect_fixture
            metrics=read(output/f'phase-{phases[0]}.json')['presentationMetrics']
            images=metrics['images']
            assert len(images)==(12 if phases==(52,) else 10)
            for seat,chase in zip(images[::2],images[1::2]):
                assert (seat['view'],chase['view'])==('seat','chase')
                for key in ('event','mode','speedMps','distanceM','rightDeg','upDeg','adviceId','localSeconds'):
                    assert seat[key]==chase[key],(key,seat,chase)
                assert (output/seat['file']).is_file() and (output/chase['file']).is_file()
            assert images[-1]['dock']=='relay'
            state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,True)
        guard.security_events(started,exe,output/'security-after.json')
        assert not (root/'WayfarerCandidate/PlayerData').exists(),'Audit wrote into playable profile'
        state.update(passed=True,state='completed',visualReviewPending=True)
    except BaseException as e:
        state.update(state='stopped',error=str(e));raise
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        if reader:reader.close()
        for p in fixture.glob('*.png'):
            if not (output/p.name).exists():shutil.copy2(p,output/p.name)
        write(output/'observations.json',observations);state.update(pid=None);record()

if __name__=='__main__':
    assert len(sys.argv)==2
    run(sys.argv[1])

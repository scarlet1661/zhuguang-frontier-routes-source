import sys,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01FlushLadder932.stage import last,art,game,gear
ev=art.EVIDENCE;out=ev/here.name;obs=out/'observer';previous=ev/'K01LadderRetract934';prior=previous/'observer'
old=game.read(previous/'playable.json')
def stage():
 with art.background_scope(out,task='Import and reopen roof workstand and functional hatch'):
  gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,gear.mount(previous),'z'*98+'K01RoofService935_97_P',canopy=True)
def vec(v):return 'FVector('+','.join(f'{f:.5f}' for f in v)+')'
def build():
 spec=game.read(out/'model/route.json')
 lamp=gear.base.lamp;obs.mkdir(parents=True,exist_ok=True)
 src=art.LAB/'Plugins/WayfarerRuntime/Source'
 pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
 hashes=game.read(prior/'build.json')['sourceHashes'].copy()
 pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=ev/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
 for k,h in hashes.items():
  for folder in (last.attitude.fade.prior.OBS,last.attitude.fade.aft.OBS,last.attitude.fade.OBS,last.attitude.OBS,last.last.OBS,last.OBS,ev/'K01FlushLadder932/observer',prior):
   f=folder/Path(k).name
   if f.exists():pins[k]=f
  assert game.digest(pins.get(k,src/k))==h,k
 def edit(name,fn):
  k=next(k for k in hashes if k.endswith('/'+name));dst=obs/name
  result=fn(pins[k].read_text('utf8'))
  if not dst.exists() or dst.read_text('utf8')!=result:dst.write_bytes(result.encode('utf8'))
  pins[k]=dst;hashes[k]=game.digest(dst)
 def fill(t):
  for sym,key in [('HINGE','hinge'),('AXIS','axis'),('LATCH','latch')]:t=t.replace('@'+sym+'@',vec(spec[key]))
  return t.replace('@WALK@',','.join(map(vec,spec['walk']))).replace('@ASCENT@',','.join(map(vec,spec['ascent'])))
 once=last.attitude.once
 def mech(t):
  t=once(t,'Top(365,-251,328.)','Top'+vec(spec['ascent'][-1])[7:])
  a=t.index('    auto* C=NewObject<UBoxComponent>(Ship,TEXT("Roof931LandingSurface"))');b=t.index('double RouteLength()',a)
  t=t[:a]+fill((here/'station.inl').read_text('utf8'))+'\n'+t[b:]
  t=once(t,'void AWayfarerMechanisms::UpdateRoofControls',fill((here/'actuate.inl').read_text('utf8'))+'\nvoid AWayfarerMechanisms::UpdateRoofControls')
  t=once(t,'if(!Docked||!Landed){RoofExtended=false;', 'if(!Docked||!Landed){RoofVentRequested=false;RoofExtended=false;')
  t=once(t,'if(PC->WasInputKeyJustPressed(EKeys::F8)&&RoofServiceClock<0)RoofServiceClock=0;', '''if(PC->WasInputKeyJustPressed(EKeys::F8)&&!User->External&&!User->Seated){
                if(!ToggleVentCover(User)&&RoofServiceClock<0){
                    const FVector P=GetActorTransform().InverseTransformPosition(User->GetActorLocation());
                    if(P.Z<305. && FMath::Abs(P.X-209.)<135. && FMath::Abs(P.Y+390.)<115.)RoofServiceClock=0;
                }
            }''')
  t=once(t,'const TCHAR* Suffix=i<8?','if(i==13)continue;\n        const TCHAR* Suffix=i<8?')
  t=once(t,'for(int j=0;j<13;++j)','for(int j=0;j<11;++j)')
  t=once(t,'for(int i=0;i<2;++i){\n        const double X=i?401.:329., RootZ=i?305.37:306.6;', '{\n        const int i=0;const double X=329.,RootZ=306.6;')
  return once(t,'    MoveRoofClimber(Dt);','    AdvanceVentCover(Dt);\n    MoveRoofClimber(Dt);')
 edit('WayfarerMechanisms.cpp',mech)
 edit('WayfarerMechanisms.h',lambda t:once(t,'    void MoveRoofClimber', '    bool ToggleVentCover(ACharacter* Person);\n    void AdvanceVentCover(float Dt);\n    bool RoofVentRequested=false;\n    float RoofVentTravel=0;\n    void MoveRoofClimber'))
 def audit(t):
  a=t.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))');b=t.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))',a)
  return t[:a]+fill((here/'film.inl').read_text('utf8'))+'\n'+t[b:]
 edit(Path(lamp.basis.observe.OWNER).name,audit)
 if not (obs/'build.json').is_file() or game.read(obs/'build.json')['sourceHashes']!=hashes:
  with art.background_scope(out,task='Compile isolated playable roof maintenance route and pawn camera'):
   game.guard.idle(lamp.basis.H)
   with art.exterior.reserve('build'):lamp.basis.observe.build(obs,809,isolated_sources=pins)
 assert game.read(obs/'build.json')['sourceHashes']==hashes
def capture():
 b=obs/game.read(obs/'build.json')['binary'];pack=gear.mount(out)
 folder=out/'shipping'/game.digest(b)[:12]/pack.parent.name/'720'
 names=[f'walk-{i:03}.png' for i in range(292)]
 def verify(m):
  assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
  s=m['samples'];assert [r['file'] for r in s]==names
  assert all(r['vpHeight']==720 for r in s) and s[-1]['returned'] and any(r['opened'] for r in s) and any(r['stood'] for r in s)
 if not (folder/'captures.json').exists():
  with art.background_scope(out,task='Film one continuous pawn climb, roof approach, hatch opening and return'):
   game.capture('Distribution725',binary=b,folder=folder,bundle_dir=pack,seed=art.SEED,base_version=821,height=720,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
 report=game.read(folder/'phase-110.json');verify(report['presentationMetrics'])
 assert report['actualPackagedClient'] and report['passed'] and not any(report[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
 game.write(out/'result.json',dict(directory=str(folder),binary=game.digest(b),bundle=pack.parent.name))
def playable():
 pack=gear.mount(out);b=obs/game.read(obs/'build.json')['binary']
 assert game.read(out/'result.json')['binary']==game.digest(b)
 art.prepare_playable(b,output=out,build_name='K01-RoofService935-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
 r=game.read(out/'playable.json');launcher=Path(r['workingDirectory'])/'逐光.exe'
 if not launcher.exists():shutil.copy2(old['launcher'],launcher)
 game.write(out/'playable.json',dict(r,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
 gear.base.setup()
 for act in sys.argv[1:]:dict(stage=stage,build=build,capture=capture,playable=playable)[act]()

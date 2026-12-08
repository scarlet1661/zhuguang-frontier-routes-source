"""Use ordinary landing progress for the A3 ship installation and photograph its true poses."""
from pathlib import Path
import math
import re
import shutil
import sys

from stage import HERE, OUT, PRIOR, MODEL, art, game, setup
from K01RoofTurret841Scope import capture as basis

SRC=art.LAB/'Plugins/WayfarerRuntime/Source'
OWNER='WayfarerRuntime/Private/WayfarerMechanisms.cpp'
OLD=PRIOR/'motion/observer'
FRAMES=21
DETAIL=[f'side-{i:02}.png' for i in range(FRAMES)]
NAMES=DETAIL+['belly-down.png','belly-up.png','ship-down.png','ship-up.png','side-back.png']

def subst(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

def build():
    folder=OUT/'shipping-build'
    folder.mkdir(parents=True,exist_ok=True)
    hashes=game.read(OLD/'build.json')['sourceHashes'].copy()
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    header='WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    pins[header]=art.EVIDENCE/'K01Cowl834/observer'/Path(header).name
    audit=basis.observe.OWNER
    pins[audit]=OLD/Path(audit).name
    assert all(game.digest(pins.get(k,SRC/k))==v for k,v in hashes.items())
    def pin(key,s):
        p=folder/Path(key).name
        p.write_bytes(s.encode('utf8'))
        pins[key]=p;hashes[key]=game.digest(p)
    geom=(HERE/'FootA3.inl').read_text('utf8')
    palette=game.read(MODEL/'manifest.json')['materials']
    def num(v):return f'{v:.7f}f'
    values=['{TEXT("'+k+'"),FLinearColor('+','.join(map(num,m['color']))+',1.f),'+num(m['rough'])+','+num(m['metal'])+'}' for k,m in sorted(palette.items())]
    geom=subst(geom,'/* A3 authored finishes */',',\n'.join(values))
    code=(SRC/OWNER).read_text('utf8')
    code=subst(code,'AWayfarerMechanisms::AWayfarerMechanisms()', '#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"\n#include "Materials/MaterialInstanceDynamic.h"\n#include "Misc/PackageName.h"\n'+geom+'\nAWayfarerMechanisms::AWayfarerMechanisms()')
    code=subst(code,'Ready=true;Pose();LandingPose();','FootA3::Install(this,Nodes,Actors);\n    Ready=true;Pose();LandingPose();')
    # Constant landing states need no per-frame A3 pose writes.
    code=subst(code,'Landing=FMath::FInterpConstantTo','const float PreviousLanding=Landing;\n    Landing=FMath::FInterpConstantTo')
    code=subst(code,'Dt,.7f);LandingPose();','Dt,.7f);LandingPose();\n    if (PreviousLanding!=Landing) FootA3::Pose(Nodes,Landing);')
    code=subst(code,'if(Ready)LandingPose();','if(Ready){LandingPose();FootA3::Pose(Nodes,Landing);}')
    code=subst(code,'Ready=true;Pose();LandingPose();','Ready=true;Pose();LandingPose();FootA3::Pose(Nodes,Landing);')
    pin(OWNER,code)
    code=pins[audit].read_text('utf8')
    first=code.index('        const int Steps = 30;')
    last=code.index('        const FRotator Angle',first)
    code=code[:first]+'''
        const int SampleCount=26;
        const double Fold=Step<=20 ? Step/20. : (Step==22||Step==24 ? 1. : 0.);
        const double LandingSample=1.-Fold;
        if (Warm==0) {
            if (!Need(R.Ship && R.Ship->IsReady(),TEXT("right front gear bound"))) return Result(false);
            R.Ship->SetActorTickEnabled(false);
            if (Step==25) { R.Ship->SetLanding(false,true);R.Ship->SetLanding(true);R.Ship->Advance(1.f/.7f); }
            else { R.Ship->SetLanding(true,true);R.Ship->SetLanding(false);R.Ship->Advance(float(Fold)/.7f); }
        }
        const bool Belly=Step==21||Step==22, Whole=Step==23||Step==24;
        const FVector Eye=Whole ? FVector(1380,2350,275) : Belly ? FVector(710,416,-155) : FVector(730,655,-118);
        const FVector Aim=Whole ? FVector(0,0,32) : Belly ? FVector(463,186,-100) : FVector(482,202,-83);
''' +code[last:]
    code=subst(code,'const float HFov = 38.f;','const float HFov = Whole ? 53.f : Belly ? 46.f : 38.f;')
    code=subst(code,'Name=FString::Printf(TEXT("gear-%03d.png"),Step);','''
            TArray<UStaticMeshComponent*> Foot;
            R.Ship->GetComponents(Foot);
            for (auto* C:Foot) if (C->GetName().StartsWith(TEXT("A3Foot"))) Record(C->GetName(),C);
            Name=Step<=20 ? FString::Printf(TEXT("side-%02d.png"),Step) :
                Step==21 ? TEXT("belly-down.png") : Step==22 ? TEXT("belly-up.png") :
                Step==23 ? TEXT("ship-down.png") : Step==24 ? TEXT("ship-up.png") : TEXT("side-back.png");
''')
    pin(audit,code)
    report=folder/'build.json'
    if not report.is_file() or game.read(report)['sourceHashes']!=hashes:
        game.guard.idle(basis.H)
        with art.exterior.reserve('build'):
            basis.observe.build(folder,809,isolated_sources=pins)
    meta=game.read(report)
    assert meta['sourceHashes']==hashes and meta['hostRestored']
    exe=folder/meta['binary']
    assert game.digest(exe)==meta['sha256']
    return exe

def xyz(part):
    return [float(s) for s in re.findall(r'=([-\d.]+)',part['location'])]

def verify(m):
    assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
    samples=m['samples']
    assert [r['file'] for r in samples]==NAMES
    for i,row in enumerate(samples):
        parts=row['meshParts']
        assert parts['forward']['triangles']==80641
        assert row['dockedAt']=='haven' and (row['vpWidth'],row['vpHeight'])==(1280,720)
        groups=[(n,p) for n,p in parts.items() if n.startswith('A3Foot')]
        assert len(groups)==7 and all(p['visible'] and p['mesh'].startswith('/Game/K01ForeFoot899/') for n,p in groups)
        assert not parts['part_02218']['visible'] and not parts['part_02219']['visible']
        f=1-row['landing']
        smooth=lambda v:(lambda t:t*t*(3-2*t))(min(1,max(v,0)))
        angle=math.atan2(-54.5,15)
        angle+=(math.radians(-17)-angle)*smooth((f-.30)/.70)
        length=math.hypot(54.5,15)
        pad=[445+length*math.cos(angle)-15,180,-163.5+length*math.sin(angle)+54.5]
        assert math.dist(xyz(parts['A3FootPad']),pad)<.06,(i,xyz(parts['A3FootPad']),pad)
        assert abs(xyz(parts['A3FootPin'])[1]-180-14.3*smooth(f/.24))<.04
    for start,end in [(0,20),(21,22),(23,24),(0,25)]:
        assert all(samples[start][k]==samples[end][k] for k in ('camera','rotation','fov','exposure'))

def run():
    binary=build()
    if sys.argv[1:] == ['build']:return
    dest=Path(game.read(OUT/'selected-assets.json')['directory'])
    symbols=Path(game.read(PRIOR/'playable.json')['executable']).with_suffix('.pdb')
    folder=OUT/'shipping'/dest.name/'720'
    if not (folder/'captures.json').is_file():
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=dest/'mounted',seed=art.SEED,
                     base_version=821,height=720,fixed_step=True,expected_images=NAMES,distribution_check=verify,shipping_symbols=symbols)
    phase=game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    shots=game.read(folder/'captures.json')
    assert shots['clientSha256']==game.digest(binary) and all(game.digest(folder/n)==shots['images'][n] for n in NAMES)
    art.prepare_playable(binary,output=OUT,build_name='K01-ForeFoot-A3-899-'+dest.name,release_manifest=art.NORMAL/'static.json',
                         overlay=dest/'mounted',shipping_symbols=symbols)
    item=game.read(OUT/'playable.json')
    source=Path(game.read(PRIOR/'playable.json')['launcher'])
    launch=Path(item['workingDirectory'])/source.name
    if not launch.exists():shutil.copy2(source,launch)
    assert game.digest(launch)==game.read(PRIOR/'playable.json')['launcherSha256']
    game.write(OUT/'playable.json',dict(item,launcher=str(launch),launcherSha256=game.digest(launch),installedOnDesktop=False))
    print(launch,flush=True)

if __name__=='__main__':
    setup()
    with art.background_scope(OUT,task='Verify A3 attachment and original K01 landing input in isolated Shipping'):
        run()

"""Prepare a two-view A/B observer; do not modify or build the game yet."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from diagnose import L, E, read, ref, write


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new, 1)


def main():
    source = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFoundation576Audit.inl'
    s = source.read_text(encoding='utf-8')
    s = s.replace('Foundation576', 'Surface577').replace('foundation576', 'surface577')
    s = once(s, '// No OS input; independent fixture. Baseline hides only the new mother-rock visual; its query stays active.',
        '// No OS input; independent fixture. Swap old/new rock only while simulation is held.\n'
        '// The actual trip runs on the candidate. Do not stage this until native acceptance.')
    s = once(s, 'Warm=0,Handoff=0;', 'Warm=0;')
    s = once(s, 'Total=0,HandoffAt=0;', 'Total=0;')
    s = once(s, 'static Map Pose,Exposure,EnvironmentChecks=Make({});static TArray<UStaticMeshComponent*> Visuals;',
        'static Map Pose,Exposure,EnvironmentChecks=Make({});static TArray<UStaticMeshComponent*> Visuals;\n'
        ' static TStrongObjectPtr<UStaticMesh> Before,After;static List Bindings;')
    s = once(s, 'auto Show=[&](bool On){for(auto* C:Visuals)C->SetVisibility(On);};',
        'auto Show=[&](bool Candidate){if(!Before.IsValid()||!After.IsValid())return;for(auto* C:Visuals){C->SetStaticMesh(Candidate?After.Get():Before.Get());C->EmptyOverrideMaterials();}};')
    s = once(s, '{"checks",EnvironmentChecks},{"samples",Images},', '{"checks",EnvironmentChecks},{"samples",Images},{"parts",Bindings},')
    s = once(s, '  ActionsDone=true;return {};', '''  Before.Reset(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/World428/Foundation574/Meshes/SM_W14_MotherRock")));
  After.Reset(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/World428/Surface577/Meshes/SM_W14_MotherRock")));
  if(!Before.IsValid()||!After.IsValid()||Before.Get()==After.Get()||Visuals[0]->GetStaticMesh()!=After.Get()||Visuals[0]->OverrideMaterials.Num())
   return Fail(TEXT("surface577 reviewed candidate really staged; baseline retained"));
  Bindings.Add(V(Make({{"before",Before->GetPathName()},{"after",After->GetPathName()},
   {"component",Visuals[0]->GetPathName()},{"relativeTransform",Visuals[0]->GetRelativeTransform().ToString()}})).Data);
  ActionsDone=true;return {};''')
    # X/C was validated by MAIN576 and no input/route implementation is changed.
    start = s.index(' if(Handoff==0&&Snap.Phase==TEXT("cruise")){')
    end = s.index(' if(!Pairing){\n  const double Range=', start)
    s = s[:start] + ''' if(Group==2){Record("sameRouteArrived",G.Session.Dock()==TEXT("belt_mine"));return End(B(EnvironmentChecks,"sameRouteArrived"));}
''' + s[end:]
    s = once(s, 'Group<2?(Snap.Phase==TEXT("orbital_arrive")&&Range<=(Group==0?200000.:70000.))',
             'Group==0?(Snap.Phase==TEXT("orbital_arrive")&&Range<=70000.)')
    s = once(s, 'if(Group<2)ViewSite();else{', 'if(Group==0)ViewSite();else{')
    s = once(s, 'TEXT("approach-exterior"),TEXT("near-exterior"),TEXT("berth-wide")',
             'TEXT("near-exterior"),TEXT("berth-wide")')
    s = s.replace('"oneNativeFoundation"', '"oneNativeSurface"')
    out = Path(__file__).with_name('observer.inl')
    out.write_bytes(s.encode('utf-8'))
    # Preserve the exact basis used to derive this observer. No claim that the
    # resulting C++ has been compiled or that pending assets exist.
    write(E / 'capture-preflight.json', dict(task='MAIN577', source=ref(source), observer=ref(out),
        views=['near-exterior', 'berth-wide'], heights=[720,1080], imagesPerResolution=4,
        changes=['Baseline is current MAIN576 rock, not empty space.',
                 'Candidate is restored before flight resumes; A/B only during held simulation.',
                 'Reuse normal orbit controls and natural arrival; remove repeated X/C regression and redundant 2km image pair.'],
        expectedCandidate='/Game/World428/Surface577/Meshes/SM_W14_MotherRock',
        waitingFor='Frozen art identity/native acceptance, then staged ordinary-client build and actual visual review.',
        cppCompiled=False, gameCodeChanged=False, desktopUpdated=False))
    print('Two-view observer prepared in Tools only; game not changed or built.')


if __name__ == '__main__':
    main()

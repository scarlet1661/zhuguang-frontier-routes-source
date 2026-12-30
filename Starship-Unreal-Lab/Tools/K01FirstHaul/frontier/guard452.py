"""T0094. At Haven, guard the flight through the whole throat, including lateral entries."""


def install(change, read, unit):
    # This transient helper has identical definitions in all three translation units.
    for name in ('Flight.cpp', 'Gameplay.cpp', 'GameplayStellar.cpp'):
        field = 'bool Waits104=false,Yield104=false,Halt104=false;'
        head = 'FVector3f Doorstep104(FVector3f Before,FVector3f Step,float Delta'
        change(name, (field, field + '\n    int32 Guard452=0;\n    float Pier453=-1.f;'),
               (head + ');', head + ',FVector3f& Jets,FVector3f PreviousJets);'))

    before = read('WayfarerFlight.cpp')
    advice, volume = unit('guard452.inl').split('\n\n// The protected throat', 1)
    start = before.index('// Straight on to the doorway')
    shut = before[start:before.index('\n}', before.index('double Shut(', start)) + 2]
    start = before.index('// By hand the doorway stays shut')
    guard = before[start:before.index('\n\nbool FWayfarerFlight::TickSurface', start)]
    change('Flight.cpp', (shut, advice), (guard, '// The protected throat' + volume.rstrip()),
           ('Doorstep104(PriorVelocity+Drifted104,Step104,Delta);',
            'Doorstep104(PriorVelocity+Drifted104,Step104,Delta,Translation,Drifted104);else{Helm104.Keys.Guard452=0;Helm104.Keys.Pier453=-1.f;}'),
           ('Helm104.Drift104=Helm104.Waits104?FVector3f(Translation.X,Translation.Y,0.f):Translation;',
            'Helm104.Drift104=Translation;'))

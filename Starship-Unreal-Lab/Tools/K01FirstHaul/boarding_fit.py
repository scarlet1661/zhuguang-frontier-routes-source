"""Substitute only the four stair meshes that are live in the prefab, plus the folding group."""
def apply(read,write,unit,patch,version):
    name='WayfarerMechanisms.cpp'
    s=read(name)
    for key,body in [('    FreightBridge::Install(this,Nodes,','boarding_install.inl'),
                     ('    Axis(T(Boarding,TEXT("backRail"))','boarding_motion.inl')]:
        s=patch(s,key,unit(body)+'\n'+key)
    from crossing import iteration
    if iteration(version)>=137:
        start='    FreightBridge::Install(this,Nodes,'
        s=patch(s,start,unit('valance_fit.inl')+'\n'+start)
    if iteration(version)>=138:
        # Enough room at the start for the lower grip and mast to swing out.
        # After Reach is complete the doors park above foot traffic.
        s=patch(s,'    for(int32 I=0;I<Leaves.Num();I++)Axis(Resolve(Leaves[I]->AsString()),0,0,FMath::DegreesToRadians(-34.f)*Smooth(',
            '''    const float DoorSweep=FMath::Lerp(-34.f,-20.f,Smooth(.792f,.973f,Extension));
    for(int32 I=0;I<Leaves.Num();I++)Axis(Resolve(Leaves[I]->AsString()),0,0,FMath::DegreesToRadians(DoorSweep)*Smooth(''')
    if iteration(version)>=140:
        s=patch(s,'float Rot=FMath::Lerp(-PI*.5f,-Angle,Guard);','float Rot=FMath::Lerp(FMath::DegreesToRadians(-81.f),-Angle,Guard);')
        s=patch(s,start,unit('recess_fit.inl')+'\n'+start)
    write(name,s)
    # Preserve the inboard exit identifier. No second sign suspended in the
    # moving freight guard: the handrail now turns back along the actual route.
    name='WayfarerKestrelHelm.cpp'
    s=read(name)
    i=s.index('    // n00577: between the two original rungs')
    j=s.index('\n}',i)
    s=s[:i]+s[j+1:]
    s=patch(s,'    auto* Bar=Actors.FindRef(TEXT("part_00550"));','    (void)Actors;')
    s=patch(s,'if(!Bar||!Bar->GetRootComponent()||!Enamel){','if(!Enamel){')
    write(name,s.replace('missing transfer bar or sign enamel','missing door enamel'))

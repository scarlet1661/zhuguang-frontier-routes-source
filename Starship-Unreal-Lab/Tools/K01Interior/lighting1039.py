"""Optional isolated light controls in the private host only."""
def stage(source):
    def patch(filename,old,new):
        p=source/filename
        data=p.read_text(encoding='utf8')
        assert data.count(old)==1,old
        p.write_text(data.replace(old,new),encoding='utf8')
    patch('WayfarerKestrelHelm.cpp','            Lamp->SetCastShadows(IsLocal);','''            if(!IsLocal && D->HasField(TEXT("surfaceResponse"))){
                Lamp->SetSpecularScale(FMath::Clamp(float(N(D,"surfaceResponse")),0.f,1.f));
                Lamp->SetIndirectLightingIntensity(FMath::Clamp(float(N(D,"bounce")),0.f,1.4f));
            }
            Lamp->SetCastShadows(IsLocal || (D->HasField(TEXT("occlude")) && N(D,"occlude")>.5));''')
    patch('WayfarerLighting.cpp','Light->SetIntensity(SourceIntensity*2.95f);Light->SetCastShadows(false);',
          'Light->SetIntensity(SourceIntensity*1.12f);Light->SetCastShadows(false);')


    import os
    if os.getenv('K01_LIGHT_PROFILE') in ('B','C','D','E'):
        patch('WayfarerLighting.cpp','Light->SetIntensity(SourceIntensity*1.12f);Light->SetCastShadows(false);',
            'Light->SetIntensity(SourceIntensity*1.82f);Light->SetCastShadows(false);')
        patch('WayfarerLighting.cpp','if(Fixture->ActorHasTag(TEXT("light_part_00995")))', '''if(Fixture->ActorHasTag(TEXT("light_part_01342"))){Light->SetIntensity(SourceIntensity*Scale*.075f);}
                if(Fixture->ActorHasTag(TEXT("light_part_01424"))){Light->SetIntensity(SourceIntensity*Scale*.15f);}
                if(Fixture->ActorHasTag(TEXT("light_part_00995")))''')
    if os.getenv('K01_LIGHT_PROFILE') in ('C','D','E'):
        patch('WayfarerBunkPresentation.cpp','Lamp->SetIntensity(2.5f);','Lamp->SetIntensity(0.f);')
        patch('WayfarerBunkPresentation.cpp','Lamp->SetSourceRadius(.60f);','Lamp->SetSourceRadius(1.22f);')
        patch('WayfarerBunkPresentation.cpp','const bool Lit=Next>3.f;', '''const bool Lit=Next>3.f;
                    const float Switch=FMath::Clamp((Next-3.f)/17.f,0.f,1.f);
                    GalleyColdLight->SetIntensity(.56f*Switch*Switch*(3.f-2.f*Switch));''')

        patch('WayfarerCabinPresentation.h','    bool GalleyHold=false;','    bool GalleyHold=false;\n    float ColdLampReadback() const;')
        patch('WayfarerBunkPresentation.cpp','bool AWayfarerCabinPresentation::InspectGalley(','''float AWayfarerCabinPresentation::ColdLampReadback() const
{
    const auto* L=GalleyColdLight.Get();
    return L ? (L->IsVisible() ? L->Intensity : 0.f) : -1.f;
}
bool AWayfarerCabinPresentation::InspectGalley(''')
        patch('HelmInstallAudit.inl','auto SampleObj=Make({{"opalLeft",','auto SampleObj=Make({{"coldLamp",R.Cabin->ColdLampReadback()},{"opalLeft",')

    if os.getenv('K01_LIGHT_PROFILE') in ('D','E'):
        import table1042
        table1042.stage(patch)
        if os.getenv('K01_LIGHT_PROFILE')=='E':
            # Reuse the original breakfast's UVs and split normals. Skip the
            # previous bowl and cutlery sections, which H23 replaces entirely.
            patch('HelmInstallAudit.inl','TriCorner<9874*3','TriCorner<Lod0Tris*3')
            patch('HelmInstallAudit.inl','const uint32 Id=IdxView[TriCorner];',
                  'if(TriCorner>=9874*3 && TriCorner<12606*3)continue;\n                                const uint32 Id=IdxView[TriCorner];')

def tune(lights,version):
    assert version in ('A','B','C','D','E')
    for light in lights:
        if 'caseDoor' in light:continue
        p=light['centre']
        # Those marked as bounce provide indirect fill only. Direct light comes from
        # the open faces of the fittings, so metal sees a finite reflected area.
        if p==[208,283,173]:
            light.update(centre=[204.5,283.5,173.4],width=104,height=7.1,cd=1.06,rgb=[1,.832,.664],
                         surfaceResponse=.63,occlude=1,bounce=.88)
        elif p==[221,-215,205]:
            light.update(cd=.88,width=122,height=21,rgb=[1,.865,.704])
        elif p==[140,-219,177]:
            light.update(cd=.61,radius=143,width=62,height=18,rgb=[1,.813,.608])
        elif p[1:]==[0,226]:
            light.update(height=38,width=126,cd=.79,rgb=[.91,.958,1.])
        elif p==[-68,-145,228]:
            light.update(cd=.39,height=24)
        elif p==[320,113,185]:
            light.update(cd=.71,height=24)
        elif p==[-102,248,207]:
            light.update(cd=.62,height=19,surfaceResponse=.44,occlude=1,bounce=.7)
    lights.append(dict(centre=[-65,-225,154.8],direction=[0,-.26,-1],width=112,height=5.8,
                       cd=.57,radius=116,rgb=[1,.954,.87],surfaceResponse=.48,occlude=1,bounce=.76))
    if version in ('B','C','D','E'):
        for light in lights:
            if light['centre']==[-65,-225,154.8]:
                light.update(centre=[-65,-224,153.7],height=6.3,width=119,cd=1.46)
                light.update(radius=133,rgb=[1,.924,.795],surfaceResponse=.38,direction=[0,-.22,-1])
            elif light['centre']==[204.5,283.5,173.4]:
                light.update(surfaceResponse=.31,cd=.98)
            elif light['centre']==[221,-215,205]:
                light.update(cd=1.07)
        lights.append(dict(centre=[211,-188,15],direction=[0,1,-.83],width=143,height=3.4,
                           cd=.093,radius=62,rgb=[1,.78,.57],surfaceResponse=.08,occlude=1,bounce=.21))
    if version in ('C','D','E'):
        # Diffuse bounce from the dining light onto the storage door beside the monitor.
        lights.append(dict(centre=[156,219,145],direction=[-.36,1,-.19],width=58,height=55,
                           cd=.31,radius=117,rgb=[1,.905,.813],surfaceResponse=.055,occlude=1,bounce=.32))
    return lights

"""A confirmed berth is a real reference frame even on a pre-stellar fresh start."""
def install(read,write,unit,patch,version):
    f='WayfarerGameRuntime.cpp'
    src=read(f)
    # Select only the confirmed dock for saves without a stellar leg. This
    # does not change the save, the flight frame, or space away from a berth.
    def local(expr):
        return '''{
        const auto& VesselState=Game->Flight.State;
        const bool RestingOrigin=VesselState.SceneContext.IsEmpty() && !VesselState.Dock.IsEmpty()
            && !VesselState.StellarTransfer && !VesselState.InterstellarTransfer;
        Stations->SetStellarContext(RestingOrigin?VesselState.Dock:'''+expr+''',
            RestingOrigin||!VesselState.SceneContext.IsEmpty());
    }'''
    normal='Stations->SetStellarContext(Game->LocalSceneContext(),!Game->Flight.State.SceneContext.IsEmpty());'
    assert src.count(normal)==2
    src=src.replace(normal,local('Game->LocalSceneContext()'))
    src=patch(src,'Stations->SetStellarContext(Previous,!Game->Flight.State.SceneContext.IsEmpty());',local('Previous'))
    write(f,src)

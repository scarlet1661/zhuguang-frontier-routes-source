"""Aft maintenance bench, using the checked code-only export of the original GLB."""
def install(change,read,unit):
    from . import bench100
    def bake(name):
        assert name=='bench100.inl'
        data=unit(name)
        # The cooked wall remains available on a failed assembly. Inspection
        # toggles live entirely inside the separate observer, never Shipping.
        def replace(a,b):
            nonlocal data
            if data.count(a)!=1: raise ValueError('unexpected S100 revision')
            data=data.replace(a,b)
        replace(' Launch with -BenchR59 to see the cooked bench in the same build.', '')
        replace('    if(FParse::Param(FCommandLine::Get(),TEXT("BenchR59")))return;','')
        replace('    UStaticMeshComponent* stock=nullptr;', '''    static_assert([]() constexpr {
        int Required=0;
        for(const Part& P:Parts){
            if(P.L%3||P.N<=0||P.L<=0||P.N>65535)return false;
            Required+=P.N*13+P.L*2;
        }
        return Required==Bytes;
    }(),"bench byte layout");
    UStaticMeshComponent* stock=nullptr;''')
        replace('        v.T[w]=0.;', '        if(width<=1.e-8)return false;\n        v.T[w]=0.;')
        replace('    bench->RegisterComponent();','''    bench->ComponentTags.Add(TEXT("K01.Aft.Workstand"));
    bench->RegisterComponent();
    if(!bench->IsRegistered()){
        bench->DestroyComponent();
        UE_LOG(LogTemp,Error,TEXT("K01 workstand could not register"));
        return;
    }''')
        return data
    bench100.install(change,read,bake)

def observer(hud,patch,unit):
    return patch(hud,'    O::State(Packet);',unit('frontier/bench_observer.inl')+'    O::State(Packet);')

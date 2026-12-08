"""Add precise first-difference reporting without changing acceptance conditions."""
from pathlib import Path
L=Path(__file__).resolve().parents[2];D=Path(__file__).parent
p=D/'observer.inl';s=p.read_text('utf8')
s=s.replace('static TMap<UStaticMeshComponent*,FString> Meshes;','static TMap<UStaticMeshComponent*,FString> Meshes;static Map Difference;')
old='auto Intact=[&](){for(auto& Q:Meshes)if(!IsValid(Q.Key)||Binding(Q.Key)!=Q.Value)return false;for(auto& Q:LightStates)if(!IsValid(Q.Key)||LampState(Q.Key)!=Q.Value)return false;for(auto& Q:OtherSpecular)if(Q.Key->SpecularScale!=Q.Value)return false;return true;};'
new='''auto Intact=[&](){for(auto& Q:Meshes)if(!IsValid(Q.Key)||Binding(Q.Key)!=Q.Value){Difference=Make({{"kind","mesh-binding-transform"},{"component",IsValid(Q.Key)?Q.Key->GetPathName():TEXT("invalid")},{"before",Q.Value},{"after",IsValid(Q.Key)?Binding(Q.Key):TEXT("invalid")}});return false;}for(auto& Q:LightStates)if(!IsValid(Q.Key)||LampState(Q.Key)!=Q.Value){Difference=Make({{"kind","light-properties"},{"component",IsValid(Q.Key)?Q.Key->GetPathName():TEXT("invalid")},{"before",Q.Value},{"after",IsValid(Q.Key)?LampState(Q.Key):TEXT("invalid")}});return false;}for(auto& Q:OtherSpecular)if(Q.Key->SpecularScale!=Q.Value){Difference=Make({{"kind","other-light-specular"},{"component",Q.Key->GetPathName()},{"before",Q.Value},{"after",Q.Key->SpecularScale}});return false;}return true;};'''
assert s.count(old)==1;s=s.replace(old,new)
old='{"assetsAndOtherLightsUnchanged",Kept}';assert s.count(old)==1
s=s.replace(old,old+',{"firstDifference",Difference}')
target=D/'observer_r1.inl';assert not target.exists();target.write_bytes(s.encode())

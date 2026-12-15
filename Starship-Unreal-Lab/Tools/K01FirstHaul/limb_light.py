"""Use the live chart inside the material crossing. The orbital plane is masked,
so the additive sky behind it cannot be recovered with alpha on that plane."""
import re

def orbit(planet,field):
    # Both planes sample one sky recipe and the same three texture assets.
    # The view ray is already in observer space, before the catalogue rotation.
    ray='float3 ray = normalize(Position - Eye);'
    if field.count(ray)!=1 or field.count('return colour*Gain;')!=1 or planet.count('return radiance;')!=1:
        raise ValueError('sky/planet expression has changed')
    # 'vector' is reserved on standalone HLSL 2021 compilers.
    shared=re.sub(r'\bvector\b','catalogueDelta',field.replace(ray,''))
    header="""struct FHorizonLight {
 float3 Read(float3 ray, float3 Tide, float3 SystemX, float3 SystemY, float3 SystemZ,
             float Gain, Texture2D Atlas, SamplerState AtlasSampler,
             Texture2D Veil, SamplerState VeilSampler, Texture2D WakeLut, SamplerState WakeLutSampler) {
"""
    tail="""
 }
};
// Only the closest body follows the drive near field. Height is along the
// centre ray of the physical disk, independent of where the pilot is looking.
// The outer limb transmits first (less optical depth). Both endpoints are exact.
float metresAbove=(1.-radii[selected])*distances[selected]*1.e9;
float silicatePath=1.-smoothstep(470000.,1990000.,metresAbove);
float transfer=saturate(NearField)*silicatePath;
[branch] if(transfer>0.){
    FHorizonLight sky;
    float3 background=sky.Read(ray,Tide,SystemX,SystemY,SystemZ,Gain,
                               Atlas,AtlasSampler,Veil,VeilSampler,WakeLut,WakeLutSampler);
    float viewColumn=saturate(dot(-ray,normal));
    float f=smoothstep(.215*viewColumn,.785+.215*viewColumn,transfer);
    radiance=lerp(radiance,background,f);
}
return radiance;"""
    return planet.replace('return radiance;',header+shared+tail)

def install(read,write,patch):
    target='WayfarerWorldReference.cpp'
    text=read(target)
    anchor='StarMaterial->SetVectorParameterValue(TEXT("Tide"),Field);'
    text=patch(text,anchor,anchor+"""
        if(Dynamic){
            Dynamic->SetVectorParameterValue(TEXT("Tide"),Field);
            // We expose the distant light before an intersecting disk reaches
            // the analytic near clip. Never advance a separate time on pause.
            const float Coupled=S.QuantumPassesMatter?1.f:FMath::SmoothStep(.053f,.222f,Wave.Coupling);
            Dynamic->SetScalarParameterValue(TEXT("NearField"),Coupled);
        }""")
    anchor='StarMaterial->SetScalarParameterValue(TEXT("Gain"),DeepSpaceStarGain*Transmission*.57f);'
    text=patch(text,anchor,anchor+'\n        Dynamic->SetScalarParameterValue(TEXT("Gain"),DeepSpaceStarGain*Transmission*.57f);')
    anchor='StarMaterial->SetVectorParameterValue(AxisNames[I],FLinearColor(Axis.X,Axis.Y,Axis.Z));'
    write(target,patch(text,anchor,anchor+'\n            Dynamic->SetVectorParameterValue(AxisNames[I],FLinearColor(Axis.X,Axis.Y,Axis.Z));'))

def editor(text):
    anchor="nodes['Position']=expr(m,U.MaterialExpressionWorldPosition)"
    if text.count(anchor)!=1:raise ValueError('orbit inputs changed')
    return text.replace(anchor,"""# UE5.9. Imported after 992. The assets here are hard references, not a
# second catalogue. A missing input must fail authoring before cook.
for key,asset in (('Atlas','Angular'),('WakeLut','Arc'),('Veil','Veil')):
    tex=EA.load_asset('/Game/FirstHaulSky/T_W01_'+asset)
    assert isinstance(tex,U.Texture2D),asset
    nodes[key]=expr(m,U.MaterialExpressionTextureObject,texture=tex,
                    sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
for key,v in (('SystemX',(1,0,0)),('SystemY',(0,1,0)),('SystemZ',(0,0,1)),('Tide',(0,0,0))):
    nodes[key]=expr(m,U.MaterialExpressionVectorParameter,parameter_name=key,default_value=U.LinearColor(*v,1))
    vectors.add(key)
for key,value in (('NearField',0.),('Gain',1.)):
    nodes[key]=expr(m,U.MaterialExpressionScalarParameter,parameter_name=key,default_value=value)
"""+anchor)

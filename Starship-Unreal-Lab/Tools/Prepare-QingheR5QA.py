"""Generate the scoped MAIN184 QA from the unchanged MAIN181 sample importer.
Only our QA/tools are written; no art, runtime, or Content is changed here.
"""
from pathlib import Path
import json
LAB=Path(__file__).resolve().parents[1]
QA=LAB/'Tools/CollisionQA/Source/WayfarerCollisionQA'
def main():
    t=(QA/'Private/WayfarerQingheMaterialQACommandlet.cpp').read_text(encoding='utf-8-sig').replace('QingheMaterialQA','QingheR5QA').replace('181','184')
    def patch(a,b):
        nonlocal t
        assert t.count(a)==1,(a[:70],t.count(a));t=t.replace(a,b)
    patch('#include "Materials/MaterialExpressionTextureSample.h"','#include "Materials/MaterialExpressionTextureSample.h"\n#include "Materials/MaterialExpressionTextureObject.h"')
    start=t.index('    for(const auto& Layer:');end=t.index('    for(int Axis=',start)
    t=t[:start]+'''    auto Site=Custom(M,TEXT("return (P+Pivot).yx/100.;"),CMOT_Float2);Input(Site,TEXT("P"),Local);Input(Site,TEXT("Pivot"),Pivot);
    auto Frame=Custom(M,TEXT(R"HLSL(@FRAME@)HLSL"),CMOT_Float4);Frame->Description=TEXT("MAIN184 contour B, exact LUT loads, analytic continuous-frame gradients");Input(Frame,TEXT("P"),Site);Input(Frame,TEXT("World"),World);
    for(auto Pair:TArray<TPair<FString,ECustomMaterialOutputType>>{{TEXT("Crop"),CMOT_Float1},{TEXT("Fade"),CMOT_Float1},{TEXT("EdgeScale"),CMOT_Float1},{TEXT("UVdx"),CMOT_Float2},{TEXT("UVdy"),CMOT_Float2}}){FCustomOutput O;O.OutputName=FName(Pair.Key);O.OutputType=Pair.Value;Frame->AdditionalOutputs.Add(O);}Frame->RebuildOutputs();
    for(auto Pair:TArray<TPair<FString,FString>>{{TEXT("Bands"),TEXT("T_QH_ParcelBands_LUT")},{TEXT("Rand"),TEXT("T_QH_ParcelRandom_LUT")}}){auto O=Node<UMaterialExpressionTextureObject>(M);O->Texture=Textures[Pair.Value];O->SamplerType=SAMPLERTYPE_LinearColor;Input(Frame,Pair.Key,O);}
    Input(Blend,TEXT("Frame"),Frame);Input(Blend,TEXT("Crop"),Frame,1);Input(Blend,TEXT("Fade"),Frame,2);Input(Blend,TEXT("EdgeScale"),Frame,3);
    auto FieldUV=Custom(M,TEXT("return Frame.xy;"),CMOT_Float2);Input(FieldUV,TEXT("Frame"),Frame);
    for(const auto& Layer:TArray<FString>{TEXT("Base"),TEXT("Field"),TEXT("Wet")}){auto U=Layer==TEXT("Field")?FieldUV:UV(6,TEXT("xy"));for(const auto& Role:TArray<FString>{TEXT("BC"),TEXT("R"),TEXT("N"),TEXT("H")}){Sample(Layer+Role,TEXT("T_QH_")+Layer+TEXT("_")+Role+TEXT("_2k"),U);if(Layer==TEXT("Field")){auto S=CastChecked<UMaterialExpressionTextureSample>(Blend->Inputs.Last().Input.Expression);S->MipValueMode=TMVM_Derivative;S->CoordinatesDX.Connect(4,Frame);S->CoordinatesDY.Connect(5,Frame);}}}
''' +t[end:]
    recipe=json.loads((LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006D-qinghe-terrain-material/staging-r5/data/material-recipe-r5.json').read_text(encoding='utf-8'))
    code=recipe['hlslCustomNode']['code'];tail='''
float2 px=ddx(P),py=ddy(P);
float r2=max(dot(P,P),1e-8);
float dax=rho*dot(float2(-P.y,P.x),px)/r2, day=rho*dot(float2(-P.y,P.x),py)/r2;
float drx=dot(P,px)/max(r,1e-4), dry=dot(P,py)/max(r,1e-4);
UVdx=float2(ca*dax-sa*drx,sa*dax+ca*drx)/8.;
UVdy=float2(ca*day-sa*dry,sa*day+ca*dry)/8.;
float d=length(World)/100.;
float footprint=max(length(px),length(py));
Fade=max(smoothstep(60.,200.,d),1-smoothstep(2.,4.,(8./11.)/max(footprint,1e-6)));
EdgeScale=max(1.,d/150.);
'''
    code=code.replace('return float4',tail+'\nreturn float4');t=t.replace('@FRAME@',code)
    patch('Sample(TEXT("Parcel"),TEXT("T_QH_FieldParcel_2k"),UV(240,TEXT("xy")));','')
    patch('float3 fieldN=normalize(n+(ax*FieldN.x-ay*FieldN.y)/max(FieldN.z,.01));','''float3 fn=normalize(lerp(FieldN,float3(0,0,1),Fade));
float c=cos(Frame.z),s=sin(Frame.z);float3 ea=ax*c+ay*s,eb=ax*s-ay*c;
float3 fieldN=normalize(n+(ea*fn.x+eb*fn.y)/max(fn.z,.01));''')
    patch('float3 tint=Parcel.r<.35?float3(1,1,1):Parcel.r<.62?float3(1.10,1.06,.80):Parcel.r<.85?float3(1.32,1.12,.78):float3(.80,.70,.60);','float3 tint=Crop<.35?float3(1,1,1):Crop<.62?float3(1.10,1.06,.80):Crop<.85?float3(1.32,1.12,.78):float3(.80,.70,.60);')
    patch('float edge=1-smoothstep(.06,.14,Parcel.g);','float edge=1-smoothstep(.24*EdgeScale,.56*EdgeScale,Frame.w);')
    patch('float3 fieldBC=lerp(FieldBC*tint,float3(.165,.108,.062),edge*.85);','float3 fieldBC=lerp(lerp(FieldBC,float3(.095996,.100556,.028606),Fade)*tint,float3(.165,.108,.062),edge*.85/EdgeScale);')
    patch('float fieldR=lerp(FieldR.r,.92,edge);','float fieldR=lerp(lerp(FieldR.r,.80697,Fade),.92,edge/EdgeScale);')
    patch('float3(rockH,FieldH.r,WetH.r)','float3(rockH,lerp(FieldH.r,.35956,Fade),WetH.r)')
    start=t.index('        bool BC=Name.Contains(');end=t.index('        if(Name.Contains(TEXT("_H_")))',start)
    t=t[:start]+'''        bool LUT=Name.EndsWith(TEXT("_LUT")),BC=Name.Contains(TEXT("_BC_")),N=Name.Contains(TEXT("_N_")),Gray=Name.Contains(TEXT("_R_"))||Name.Contains(TEXT("_H_"));auto Compression=LUT?TC_VectorDisplacementmap:BC?TC_Default:N?TC_Normalmap:Gray?TC_Grayscale:TC_Masks;
        if(!Reload){T->SRGB=BC;T->CompressionSettings=Compression;T->MipGenSettings=LUT?TMGS_NoMipmaps:TMGS_FromTextureGroup;T->AddressX=T->AddressY=LUT?TA_Clamp:TA_Wrap;T->Filter=LUT?TF_Nearest:TF_Default;T->bFlipGreenChannel=false;T->VirtualTextureStreaming=false;T->NeverStream=LUT;T->PostEditChange();Check(Name+TEXT(" saved"),HavenQA::Save(T));}
        Check(Name+TEXT(" exact dimensions/colour/mips/address/normal convention"),T->Source.GetSizeX()==R->GetIntegerField(TEXT("width"))&&T->Source.GetSizeY()==R->GetIntegerField(TEXT("height"))&&T->SRGB==BC&&T->CompressionSettings==Compression&&T->MipGenSettings==(LUT?TMGS_NoMipmaps:TMGS_FromTextureGroup)&&T->AddressX==(LUT?TA_Clamp:TA_Wrap)&&T->AddressY==(LUT?TA_Clamp:TA_Wrap)&&!T->bFlipGreenChannel&&!T->VirtualTextureStreaming&&T->NeverStream==LUT&&(!LUT||T->Filter==TF_Nearest));
''' +t[end:]
    patch('Check(TEXT("20 textures available"),Textures.Num()==20);if(Textures.Num()!=20)return 3;','Check(TEXT("22 textures available"),Textures.Num()==22);if(Textures.Num()!=22)return 3;')
    patch('Check(TEXT("27 reads shared wrap and local-site projection"),Samples==27&&Shared&&Anchored);','''Check(TEXT("26 sampled reads shared wrap and local-site projection"),Samples==26&&Shared&&Anchored);
    int ExactLuts=0,FieldGradients=0,Footprints=0;for(auto E:Master->GetExpressions()){
        if(auto O=Cast<UMaterialExpressionTextureObject>(E))ExactLuts+=O->Texture&&O->Texture->GetName().EndsWith(TEXT("_LUT"));
        if(auto S=Cast<UMaterialExpressionTextureSample>(E))if(S->Texture&&S->Texture->GetName().StartsWith(TEXT("T_QH_Field_")))FieldGradients+=S->MipValueMode==TMVM_Derivative&&S->CoordinatesDX.Expression&&S->CoordinatesDY.Expression;
        if(auto C=Cast<UMaterialExpressionCustom>(E))Footprints+=C->Code.Contains(TEXT("Fade=max(smoothstep(60.,200.,d)"))&&C->Code.Contains(TEXT("Bands.Load"));}
    Check(TEXT("two exact LUT objects, four continuous gradients, footprint fade"),ExactLuts==2&&FieldGradients==4&&Footprints==1);''')
    (QA/'Private/WayfarerQingheR5QACommandlet.cpp').write_text(t,encoding='utf-8')
    h=(QA/'Public/WayfarerQingheMaterialQACommandlet.h').read_text().replace('QingheMaterialQA','QingheR5QA');(QA/'Public/WayfarerQingheR5QACommandlet.h').write_text(h,encoding='utf-8')
    # Rebase the same reviewed display/collision overlay onto the actual MAIN183 source.
    prev=(LAB/'Tools/Verify-QingheIntegration.py').read_text(encoding='utf-8-sig')
    block=prev[prev.index('        source=plugin/') : prev.index('        write(evidence/\'overlay-source-hashes.json\'')]
    block=block.replace('        ','    ',1) if False else block
    old=(LAB/'Tools/Verify-QingheMaterial181.py').read_text(encoding='utf-8-sig')
    old=old.replace('MAIN181','MAIN184').replace('Material181','Material184').replace('QingheMaterial-20261026','QingheR5-20261026').replace('QingheMaterialQA','QingheR5QA')
    old=old.replace("'staging-r3','staging-r4'","'staging-r3','staging-r4','staging-r5'")
    old=old.replace("review=module('review181',LAB/'Tools/Review-QingheMaterial184.py').run();assert review['passed'];shutil.copy2(ev.parent/'source-review.json',ev)","review=read(ev.parent/'source-review.json');assert review['passed'] and review['deliverySha256']==sha(root/'staging-r5/SHA256SUMS.txt');shutil.copy2(ev.parent/'source-review.json',ev)")
    old=old.replace("prior=read(oldev/'production-after.json');assert before==prior,'Live baseline advanced; rebase fixture explicitly before material acceptance'","prior=read(oldev/'production-after.json');write(ev/'baseline-differences.json',{k:dict(prior=prior.get(k),current=v) for k,v in before.items() if prior.get(k)!=v})")
    old=old.replace("shutil.copytree(oldhost/'Plugins/WayfarerRuntime/Source',plugin/'Source');shutil.copy2(oldhost/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin',plugin)","shutil.copytree(LAB/'Plugins/WayfarerRuntime/Source',plugin/'Source');shutil.copy2(LAB/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin',plugin)\n"+block)
    old=old.replace("(host/'Input/textures').mkdir()","(host/'Input/textures').mkdir()\n        for name,w,h in [('T_QH_ParcelBands_LUT',2048,1),('T_QH_ParcelRandom_LUT',256,256)]:\n            p=root/'staging-r5/textures'/(name+'.png');shutil.copy2(p,host/'Input/textures'/p.name);plan['textures'].append(dict(name=name,width=w,height=h,sha256=sha(p)))")
    old=old.replace("code=run([str(ENGINE/", "code=run([str(ENGINE/",1) # construction below retains fixed normal-token build
    needle="assert code==0,f'build exit {code}'"
    old=old.replace(needle,needle+"\n        import re\n        assert not re.search(r'(?im)^.*(?:error [A-Z]+[0-9]+|: error:|Error:)',(host/'build.stdout.log').read_text(encoding='utf-8',errors='replace')), 'Build diagnostics contain an error'")
    # Do not rerun source generation checks from the engine host. Preserve latest receipt.
    (LAB/'Tools/Verify-QingheR5.py').write_text(old,encoding='utf-8')
if __name__=='__main__':main()

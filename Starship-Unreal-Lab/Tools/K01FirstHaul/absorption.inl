// Compact chart address, constant across any face fan (including the
// mitres). Clamp in the chart to the centres of its terminal texels.
float4 code=floor(float4(PlateAddress.rgb,Digits)*255.+.49);
[branch]if(code.a>0.5 && code.a<225.5){
    float2 start=code.rg+256.*float2(fmod(code.b,16.),floor(code.b/16.));
    int dim[15]={1,2,3,4,5,6,8,11,15,21,28,38,52,72,96};
    int k=clamp((int)code.a-1,0,224);
    float2 size=float2(dim[k%15],dim[k/15]);
    float2 q=saturate(.5*(1.+Dim/max(Limits,.001)));
    float2 uv=(start+.5+(size-1.)*q)*(1./4096.);
    return Texture2DSampleLevel(Field,FieldSampler,uv,0.).rgb;
}
return float3(1.,0.,0.);

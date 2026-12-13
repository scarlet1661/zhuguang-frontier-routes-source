// Sheet grid in a 4K by 8K chart. Decode the survey on a single texel
// register per face. Half-pixel gutters are inside each allocation.
float4 code=floor(float4(PlateAddress.rgb,Digits)*255.+.49);
[branch]if(code.a>0.5 && code.a<249.5) {
    float bank=step(128.,code.a);
    int k=clamp((int)(code.a-1.-bank*128.),0,120);
    float2 origin=code.rg+256.*float2(fmod(code.b,16.),floor(code.b/16.));
    origin.y+=4096.*bank;
    int table[11]={1,2,3,4,6,9,14,21,34,55,96};
    float2 size=float2(table[k%11],table[k/11]);
    float2 q=saturate(.5*(1.+Dim/max(Limits,.001)));
    float2 uv=(origin+.5+(size-1.)*q)*float2(.000244140625,.0001220703125);
    return Texture2DSampleLevel(Field,FieldSampler,uv,0.);
}
// Moving objects use dynamic sunlight. No contribution from the fixed bake.
return float4(1.,0.,0.,0.);

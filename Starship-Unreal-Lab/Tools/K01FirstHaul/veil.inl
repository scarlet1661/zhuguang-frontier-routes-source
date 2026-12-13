// Angular dust is fixed in the star frame. The stellar catalogue remains
// separate and sub-pixel; this component is unresolved light behind it.
float2 dustUV=float2(atan2(dir.x,dir.z)*.1591549431+.5,asin(clamp(dir.y,-1.,1.))*.3183098862+.5);
float3 gas=Texture2DSampleLevel(Veil,VeilSampler,dustUV,0).rgb;
float3 colour=.37*gas*gas+arm*arm*float3(.052,.061,.076);

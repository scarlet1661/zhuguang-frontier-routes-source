// Deep light is part of the same inertial frame as the W01 catalogue.
float2 dustUV=float2(atan2(dir.x,dir.z)*.1591549431+.5,asin(clamp(dir.y,-1.,1.))*.3183098862+.5);
float3 gas=Texture2DSampleLevel(Veil,VeilSampler,dustUV,0).rgb;
float3 colour=.58*gas*gas+arm*arm*float3(.042,.054,.073);

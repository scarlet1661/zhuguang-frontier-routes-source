// A catalogue direction fixed in the system, not the view. Move the bright
// ridge into the starboard window. The outbound station now silhouettes
// against the inter-arm cloud lane. Port markers never move with this.
float3 inertial=float3(dot(dir,float3(0.9770338768,-0.1562345285,0.1448985016)),dot(dir,float3(0.0951089825,0.9282581108,0.3595708013)),dot(dir,float3(-0.1906805840,-0.3375317049,0.9217989277)));
float2 dustUV=float2(atan2(inertial.x,inertial.z)*.1591549431+.5,asin(clamp(inertial.y,-1.,1.))*.3183098862+.5);

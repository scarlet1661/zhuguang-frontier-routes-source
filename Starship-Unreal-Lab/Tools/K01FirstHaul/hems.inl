// Fold normals are computed from local sheet coordinates, in centimetres.
float2 extent=max(.01,LimitsCm*.02);
float2 n=max(1.,floor(extent*float2(.096,.151)+.51));
float2 pitch=extent/n;
float2 p=clamp((CentreCm+LimitsCm)*.01/pitch,0.,n-.00011);
float2 at=(frac(p)-.5)*pitch;
float2 leave=max(0.,pitch*.5-abs(at));
float dx=max(.006,.01*max(fwidth(CentreCm.x),fwidth(CentreCm.y)));
float use=smoothstep(.79,2.46,min(extent.x,extent.y))*(1.-smoothstep(.16,.64,dx));
float2 nearEdge=1.-smoothstep(.022,.115+.64*dx,leave);
float2 trim=1.-smoothstep(.0,.056+.52*dx,abs(leave-.141));
float2 dv=sign(at)*(nearEdge*.35-.14*trim);
return normalize(float3(Grain.xy*.74+float2(dv.x,-dv.y)*use, max(.38,Grain.z)));

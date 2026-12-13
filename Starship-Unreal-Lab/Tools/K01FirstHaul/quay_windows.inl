// Secondary irradiance in station coordinates. Room cues belong only to
// the sheets marked by the builder. No screen-space seams or timed noise.
float folded=max(0.,ReturnLight.x);
float bottom=min(1.,max(0.,ReturnLight.y));
float3 bounced=folded*float3(.73,.89,1.04)+bottom*float3(1.02,.76,.49);
float3 addition=Finish.rgb*bounced;
float3 glow=LampColour.rgb;
[branch] if(ReturnLight.y>1.5) {
    float seed=frac(ReturnLight.y);
    float3 local=mul(Parameters.TangentToWorld,Parameters.CameraVector);
    float2 ext=max(LimitsCm,1.);
    float2 face=CentreCm/ext;
    // The inner plane sits behind a window reveal. The sign on V accounts
    // for sheet coordinates growing in T cross N, i.e. towards the floor.
    float2 slope=float2(-local.x,local.y)/max(.23,abs(local.z));
    float depth=min(ext.y*1.18,126.);
    float2 inside=face+slope*(depth/ext);
    float aamin=max(.012,fwidth(inside.y)*.62);
    float aa=max(.012,max(fwidth(inside.x),fwidth(inside.y))*.58);
    float2 edg=max(abs(inside)-.993,0.);
    float farWall=1.-smoothstep(.0,aa+.056,length(edg));
    float2 scale=round(ext/float2(91.,131.));
    float2 cells=inside*max(scale,1.);
    float2 slat=abs(frac(cells*.5+.5)-.5);
    float pilaster=smoothstep(.45-aa*.38,.47+aa*.38,slat.x);
    float ledge=smoothstep(.42-aa*.29,.477+aa*.40,slat.y);
    float inner=(1.-.72*pilaster)*(1.-.56*ledge);
    float2 nearPlane=face+slope*(depth/ext)*.32;
    float sill=smoothstep(.29-aamin,.34+aamin,nearPlane.y);
    float cabinet=abs(frac(nearPlane.x*1.31+seed*3.07)-.5);
    sill*=.44+.56*smoothstep(.06-aa*.2,.16+aa*.1,cabinet);
    float ceiling=1.-smoothstep(.045,.23+aa,abs(inside.y+.59));
    float frame=max(abs(face.x),abs(face.y));
    float reveal=1.-smoothstep(.91-aa*.35,1.+aa,frame);
    float2 first=abs(frac((face*.5+.5)*max(float2(1.,1.),scale))-.5);
    float mullion=1.-smoothstep(.43-aa*.42,.495+aa*.36,first.x);
    float rooms=(farWall*(.32+.55*inner+.92*ceiling)+(1.-farWall)*(.13+.14*abs(inside.x)));
    float aperture=(.27+.73*reveal)*(.27+.73*mullion);
    float through=clamp(rooms,.07,2.)*aperture*(1.-.64*sill);
    // At the angular limit integrate the panes instead of letting them sparkle.
    float stable=1.-smoothstep(.27,1.,aa);
    float variation=.48+seed*.66;
    float3 cabin=lerp(float3(.047,.071,.078),float3(.163,.115,.057),smoothstep(.42,.85,seed));
    float lit=smoothstep(.09,.31,glow.r+glow.g);
    glow+=cabin*(1.-lit)*(.34+.76*smoothstep(.22,.54,seed));
    glow*=lerp(.66,through,stable)*variation;
    addition+=float3(.039,.066,.082)*pow(1.-saturate(abs(local.z)),3.);
} 
return glow+addition;

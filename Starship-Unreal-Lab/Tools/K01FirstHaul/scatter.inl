// Amber fine flank and cool broad flank use one density distribution.
// Cylindrical projection is continuous across the side and back windows.
// Avoid aliasing at the axial poles. Light never covers the docking field.
float radial=length(ray.yz);
[branch] if(strength>.0001 && radial>.16) {
    float2 rim=ray.yz/radial;
    float offset=ray.x/radial;
    float sweep=atan2(rim.y,rim.x)*.1591549431+.5;
    float flank=abs(rim.x);
    float stream=travel+.131*offset;
    float shearing=.043*rim.y+.017*rim.x+.019*rim.x*rim.y;
    float3 nearWake=Texture2DSampleLevel(WakeLut,WakeLutSampler,float2(stream+shearing,sweep),0.).rgb;
    float3 farWake=Texture2DSampleLevel(WakeLut,WakeLutSampler,float2(1.381*travel+.269*offset-.27,1.-sweep),0.).rgb;
    float bright=smoothstep(.24,.715,radial)*(.092+.908*flank*flank);
    float folds=nearWake.y*nearWake.y+.34*farWake.y*farWake.y;
    // Average at both ends of the motion footprint instead of long radial streaks.
    float blur=.0026*rate;
    float3 drawn=Texture2DSampleLevel(WakeLut,WakeLutSampler,float2(stream+shearing-blur,sweep),0.).rgb;
    float haze=(nearWake.x+drawn.x)*.5+.26*farWake.x;
    folds=folds*.55+.45*(drawn.y*drawn.y+.34*farWake.y*farWake.y);
    float3 seaLight=float3(.132,.412,.684);
    float3 ionHue=lerp(float3(.285,.647,.885),float3(1.,.621,.294),smoothstep(.17,.72,nearWake.z));
    float heat=strength*(.36+.64*rate);
    float3 bloom=(seaLight*haze*.267+ionHue*folds*1.36)*bright;
    float shade=1.-heat*bright*min(.52,.31*haze+.18*folds);
    colour=shade*colour+heat*bloom;
}

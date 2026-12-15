// The two wakes have different optical depths. Two independently advected
// stripes of the actual curvature map bend the grazing light. Keep the
// axial pencil clear even when the observer looks across the tail.
float eclipse=strength*(.385+.615*rate);
float rho=length(ray.yz);
colour*=1.-eclipse*(.809-.21*smoothstep(.16,.6,rho));
[branch] if(strength>.0001 && rho>.038){
    float2 rim=ray.yz/rho;
    float shape=1.+.055*rim.y*rim.x-.074*rim.x*rim.x;
    float depth=(ray.x/rho)*shape+.017*rim.x;
    float phi=atan2(rim.y,rim.x)*.1591549431+.5;
    float offset=.014*rim.y-.013*rim.x+.008*rim.x*rim.y;
    float2 q1=float2(1.53*travel+.153*depth+offset,phi);
    float2 q2=float2(.94*travel+.257*depth+.08*rim.x,1.-phi);
    float3 arc=Texture2DSampleLevel(WakeLut,WakeLutSampler,q1,0.).rgb;
    float3 mid=Texture2DSampleLevel(WakeLut,WakeLutSampler,q2,0.).rgb;
    float2 expose=float2(.0018*rate,0.);
    float3 last=Texture2DSampleLevel(WakeLut,WakeLutSampler,q1-expose,0.).rgb;
    float3 loft=Texture2DSampleLevel(WakeLut,WakeLutSampler,q1+expose,0.).rgb;
    float front=smoothstep(.092,.428,rho);
    float white=front*(.34+.66*rim.x*rim.x);
    float caustic=((.32*last.y+.36*arc.y+.32*loft.y)*(.32*last.y+.36*arc.y+.32*loft.y));
    float dust=.29*last.x+.42*arc.x+.29*loft.x;
    float d=(1.-.62*rate)*dust;
    float shimmer=mid.y*mid.y*.57;
    float3 ice=float3(.182,.496,.865);
    float3 copper=float3(.988,.524,.226);
    float3 scatter=lerp(ice,copper,smoothstep(.23,.89,.26*mid.z+.74*arc.z));
    float3 veil=ice*(.121*d+.147*mid.x)+scatter*(caustic*2.21+shimmer*1.74);
    float2 gap=float2(1.156*travel+.142*depth,phi*3.+.019*depth+.077*travel);
    float3 glow=Texture2DSampleLevel(WakeLut,WakeLutSampler,float2(gap.x,gap.y-floor(gap.y)),0.).rgb;
    float sharpen=smoothstep(.17,.61,glow.y);
    float silicate=smoothstep(.038,.297,arc.x)*sharpen;
    float3 cold=float3(.436,.783,.95);
    float3 edge=lerp(cold,float3(1.,.678,.371),smoothstep(.37,.83,mid.z));
    float3 rimLight=edge*silicate*(.051+.19*glow.y);
    colour+=eclipse*white*(.95*veil+rimLight);
}

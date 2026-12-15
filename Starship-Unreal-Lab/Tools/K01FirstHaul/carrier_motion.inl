// Constant-speed middle with short smooth shoulders. Integral of the
// cubic acceleration ramps. Each stroke keeps its original duration, stops
// with zero speed and acceleration, and is evaluated directly on resume.
static inline float DockStroke(float u,float r){
    if(u<=0.f||u>=1.f)return u;
    float t=u<.5f?u:1.f-u;
    const float v=t/r;
    float d=t>=r?(t-.5f*r):r*v*v*v*(1.f-.5f*v);
    d/=1.f-r;
    return u<.5f?d:1.f-d;
}
static inline float DockDrive(float clock){
    // Remap the whole pose, including the shutter and bridge. Never ease a
    // pallet separately from the forks under it or from the floor supporting it.
    const auto Shift=[clock](float a,float b,float r){
        return a+(b-a)*DockStroke((clock-a)/(b-a),r);
    };
    if(clock<=4.9f)return clock;
    if(clock<6.1f)return Shift(4.9f,6.1f,.22f);
    if(clock<6.7f)return Shift(6.1f,6.7f,.17f);
    if(clock<8.5f)return Shift(6.7f,8.5f,.20f);
    if(clock<9.5f)return Shift(8.5f,9.5f,.20f);
    if(clock<9.8f)return Shift(9.5f,9.8f,.22f);
    return clock;
}
inline bool IsScalePickup(float x,float face,float angle,float extension){
    const float dx=x-face;
    return dx>-.04f && dx<.04f && (angle>87.f||angle< -87.f)
           && (extension>.025f||extension< -.025f);
}

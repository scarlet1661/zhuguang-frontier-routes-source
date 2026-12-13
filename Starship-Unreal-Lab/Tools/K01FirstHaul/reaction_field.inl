// Hull-conducted sound. The two pumps freewheel at slightly different rates.
// Side load is measured from ship yaw only, never camera movement. There is
// no prerecorded pass, listener re-entry cue or timer tied to a route.
struct ReactionField {
    Voice rotor[13];
    float fore=0,side=0,back=0,torque=0,ambient=0;
    Filter plate[5];
    void render(float& L,float& R,float yawRate,float decel,float bearing,
                float rough,float airL,float airR,float seed){
        float turn=FMath::Abs(yawRate);
        // 65 ms manifold response, 280 ms mechanical run-down.
        side+=(turn-side)*(turn>side?.00032f:.000074f);
        back+=(decel-back)*(decel>back?.000106f:.000051f);
        torque+=(side-torque)*.000037f;
        fore+=(back-fore)*.000041f;
        ambient+=(bearing-ambient)*.00032f;
        if(side+back+torque+fore<.0002f)return;
        // Two resonant bands under the dashboard. Feed them with the same
        // broadband vibration that drives the main engine, with a much shorter
        // response at the release of the valve than during pump wind-up.
        float pick=FMath::Min(1.f,FMath::Abs(side-torque)*1.6f);
        float letgo=FMath::Min(1.f,FMath::Max(0.f,fore-back)*2.6f);
        float left=plate[0].follow(airL,.105f)-plate[1].follow(airL,.017f);
        float right=plate[2].follow(airR,.101f)-plate[3].follow(airR,.018f);
        float beat=rotor[0].wave(3.4f+torque*4.8f+.37f*seed);
        float bias=plate[4].follow(rough,.012f);
        float pipe=49.f+27.f*side+4.7f*torque+.61f*beat+seed;
        float driver=rotor[1].wave(pipe)+.63f*rotor[2].wave(2.016f*pipe);
        float bell=(.022f*side+.024f*pick)*rotor[3].wave(3.972f*pipe+.9f*beat)
                  +.008f*side*rotor[4].wave(6.13f*pipe+5.f*seed);
        float cross=(.017f*torque+.009f*pick)*rotor[5].wave(pipe*2.017f+2.42f);
        float pump=(.041f*driver+.26f*bias)*side*(.92f+beat*.078f);
        // Regeneration. Its slope changes as the ship takes the load off
        // the drive. Forward and aft harmonics fall out of tune before idle.
        float spool=57.2f+38.f*fore+13.8f*back+.84f*seed;
        float bed=.033f*rotor[6].wave(spool)+.013f*rotor[7].wave(spool*2.019f);
        float teeth=.012f*rotor[8].wave(spool*3.628f)+.007f*rotor[9].wave(spool*5.74f+.58f*beat);
        float lift=(.58f+.42f*rotor[10].wave(2.f+2.3f*back));
        float take=back*(bed+teeth*(.56f+.44f*lift)+.142f*bias);
        float fall=letgo*(.018f*rotor[11].wave(72.f+35.f*fore)+.013f*rotor[12].wave(161.f+33.f*back));
        float skin=take+fall+pump;
        float pan=ambient*.53f;
        float near=.18f*side+.69f*pick+.31f*letgo;
        L+=skin+(bell+left*near)*(1.f-pan)+cross*(1.f+pan);
        R+=skin+(bell+right*near)*(1.f+pan)+cross*(1.f-pan);
    }
};

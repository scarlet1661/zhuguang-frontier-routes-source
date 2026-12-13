// Five plucked modes on a damped sheet. The same 73.4 Hz interval is
// picked up later by the paired fields of the main drive. All oscillators
// live on the real 48 kHz stereo mix, not the level clock.
struct WakeChord {
    struct Bar {
        float env[5]={},decrement[5]={},gain[5]={};
        float roots[5]={};
        float gainL=0,gainR=0;
        Voice phase[5];
        float rise=0;
        void hit(float freq,float touch,float pan,float length){
            constexpr float mode[5]={1.f,2.0018f,3.021f,4.176f,5.362f};
            constexpr float rel[5]={1.f,.33f,.19f,.114f,.051f};
            constexpr float damping[5]={4.62f,6.42f,10.3f,16.8f,24.6f};
            for(int i=0;i<5;i++){
                env[i]=1.f;
                roots[i]=freq*mode[i];
                gain[i]=touch*rel[i];
                decrement[i]=1.f-damping[i]/(48000.f*length);
            }
            gainL=1.f-pan;gainR=1.f+pan;
        }
        float play(){
            if(env[0]<.00015f)return 0.f;
            // The initial vibration is raised gently to avoid a click on
            // the membrane. The high modes are deliberately inharmonic.
            rise+=(1.f-rise)*.00127f;
            float sum=0;
            for(int j=0;j<5;j++){
                env[j]*=decrement[j];
                sum+=gain[j]*env[j]*phase[j].wave(roots[j]*(1.f+.00067f*env[j]));
            }
            return sum*rise;
        }
    } note[9];
    int32 Time=0;
    Voice rotor[12];
    void mix(float& L,float& R,float visibility,float speed,float travel,float drift) {
        if(Time<20*48000 && (visibility>.00002f||Time>0)){
            const int32 t=Time++;
            // D/A, open ninth, a single major third. No timer or loop on
            // the menu. The tail is free to decay into a quick start.
            if(t==6000)note[0].hit(146.8324f,.031f,-.18f,7.2f);
            if(t==6800)note[1].hit(73.4162f,.032f,.14f,10.8f);
            if(t==33200)note[2].hit(220.f,.029f,.28f,7.9f);
            if(t==57120)note[3].hit(329.628f,.022f,.03f,5.8f);
            if(t==109600)note[4].hit(440.f,.0147f,-.25f,8.6f);
            if(t==159120)note[5].hit(277.183f,.021f,.2f,5.3f);
            if(t==205200)note[6].hit(184.997f,.019f,-.27f,7.5f);
            if(t==251460)note[7].hit(220.f,.013f,-.085f,5.1f);
            if(t==258110)note[8].hit(110.f,.021f,.24f,8.3f);
            float a=0,b=0;
            for(auto& voice:note){
                float s=voice.play();a+=s*voice.gainL;b+=s*voice.gainR;
            }
            // Attach late reflections to the bulkheads instead of adding a
            // wash of constant reverb on top of footsteps and panel latches.
            float hull=rotor[0].wave(73.07f)+.82f*rotor[1].wave(73.61f);
            float breath=rotor[2].wave(146.82f+.072f*drift)+rotor[3].wave(146.98f-.041f*drift);
            const float far=visibility*(1.f-FMath::SmoothStep(7.f,17.f,float(t)/48000.f))*(.0095f*hull+.0058f*breath);
            const float amount=FMath::Min(1.f,visibility*2.4f);
            L+=far+amount*a;R+=far+amount*b;
        }
        if(speed<.001f)return;
        // A changing fifth in the cruise field. Symmetric cancellation on
        // braking, continuous timbre after a head turn or reload.
        float broad=FMath::SmoothStep(.015f,.48f,travel)*(1.f-FMath::SmoothStep(.62f,.991f,travel));
        float weight=FMath::Sqrt(speed)*(.59f+.41f*broad);
        float offset=.04f*drift+.83f*(1.f-broad);
        float f=73.415f+.22f*broad;
        float root=rotor[4].wave(f)+.88f*rotor[5].wave(f+offset+.33f);
        float fifth=rotor[6].wave(1.49915f*f)+.69f*rotor[7].wave(1.50165f*f-.18f);
        float wingA=rotor[8].wave(3.f*f+.18f*drift);
        float wingB=rotor[9].wave(3.00275f*f-.18f*drift);
        float fine=rotor[10].wave(4.489f*f)+.31f*rotor[11].wave(5.031f*f);
        float saddle=weight*(.0093f*root+.0063f*fifth+.0035f*broad*fine);
        L+=saddle+weight*(.0031f*wingA+.001f*wingB);
        R+=saddle+weight*(.0031f*wingB+.001f*wingA);
    }
};

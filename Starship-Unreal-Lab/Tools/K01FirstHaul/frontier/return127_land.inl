// ZG-DESK-127. The highest ground under a hull that reaches so far round a place: the grid that is drawn and that collides,
// in metres over the plane of the pad. Back and Right are the axes of the grid.
namespace WFLand127 {
double Top(bool Ore,double Back,double Right,double Reach){
    using C=WFBerth::Catchment;const int* const Z=Ore?C::Cutaway:C::Crops;
    // The last node at or before a place.
    const auto Node=[](double X){int Lo=0,Hi=C::N-1;while(Hi-Lo>1){const int M=(Lo+Hi)/2;if(C::AX[M]<=X)Lo=M;else Hi=M;}return Lo;};
    double Best=-1.e6;
    // The nodes under the hull, and its rim between them. Of the two ways to split a square into triangles the higher one counts.
    const int I0=Node(Back-Reach),I1=Node(Back+Reach),J0=Node(Right-Reach),J1=Node(Right+Reach);
    for(int J=J0+1;J<=J1;++J)for(int I=I0+1;I<=I1;++I)Best=FMath::Max(Best,Z[J*C::N+I]*.01);
    for(int A0=-1;A0<2;++A0)for(int B0=-1;B0<2;++B0){
        const double X=FMath::Clamp(Back+A0*Reach,-C::Range,C::Range),Y=FMath::Clamp(Right+B0*Reach,-C::Range,C::Range);
        const int I=Node(X),J=Node(Y),K=J*C::N+I;
        const double U=(X-C::AX[I])/(C::AX[I+1]-C::AX[I]),V=(Y-C::AX[J])/(C::AX[J+1]-C::AX[J]);
        const double P=Z[K],Q=Z[K+1],R=Z[K+C::N],S=Z[K+C::N+1];
        const double One=U>V?P+(Q-P)*U+(S-Q)*V:P+(R-P)*V+(S-R)*U,Two=U+V<1?P+(Q-P)*U+(R-P)*V:S+(R-S)*(1-U)+(Q-S)*(1-V);
        Best=FMath::Max(Best,FMath::Max(One,Two)*.01);
    }
    return Best;
}
}

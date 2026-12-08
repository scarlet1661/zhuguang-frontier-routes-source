void RoofPose(double Ladder,double Hatch,double Exchange);
    double InspectServiceOperator(bool Show);
    bool BeginRoofClimb(class ACharacter* Person);
    void MoveRoofClimber(double Dt);
    bool RoofSupports(class ACharacter* Person) const;
    void UpdateRoofControls(float Dt);
    float RoofBlend=0,RoofServiceClock=-1;
    bool RoofExtended=false,RoofDescending=false;
    double RoofTravel=0;
    FString RoofObstruction;
    TWeakObjectPtr<class ACharacter> RoofClimber;
    FVector MountFeet=FVector::ZeroVector;


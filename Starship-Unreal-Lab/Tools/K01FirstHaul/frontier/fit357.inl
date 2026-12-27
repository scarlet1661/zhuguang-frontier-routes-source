// Fit on arrival, not from the flat authoring floor. Both stand-off and tool
// travel are in cm. The physical cabinet normal is independent of wheel pitch.
const FVector Port357(-839.5,189.5492401,125.73);
const FVector Out357(.09801647,-.99518472,0.);
constexpr double Heading357=95.625;
const FVector Datum357(-813.482,141.669,1.73);
FVector Stand357=Datum357;
if(RobotGround){
    if(PlannedTarget==WantedStation&&FVector::Dist2D(WorkPoint,Datum357)<7.){
        Stand357=WorkPoint;
    }else{
        // On the final pivot all four tyres run tangent to the turn circle.
        double Steer357[4]={},Walk357[4]={};
        WFRobot::MeasureWheels(Datum357,0.,Datum357,1.,Steer357,Walk357);
        double Best357=DBL_MAX;
        WFRobotGround::FSolution Solution357;
        for(int J357=-4;J357<=22;++J357){
            const FVector Try357=Datum357-Out357*(J357*.25);
            if(!RobotGround->Solve(Try357,Heading357,Solution357,Steer357))continue;
            const FVector End357=Solution357.Visual.TransformPosition(FVector(50.,21.4750004,123.5237045));
            const double Gap357=FVector::DotProduct(End357-Port357,Out357);
            if(Gap357<.4||Gap357>5.)continue;
            const double Score357=FMath::Abs(Gap357-.8)+.025*FMath::Abs(End357.Z-Port357.Z);
            FVector Grounded357;
            if(Score357>=Best357||!Supported(Try357,Grounded357,true))continue;
            Stand357=Try357;Best357=Score357;
        }
    }
}
const bool Shift357=Bench.Active&&(Bench.Reading==Mechanical);
Arrived=AdvanceAtService(Dt,Stand357,Port357,Heading357,Shift357,Mechanical,TEXT("engineering"));
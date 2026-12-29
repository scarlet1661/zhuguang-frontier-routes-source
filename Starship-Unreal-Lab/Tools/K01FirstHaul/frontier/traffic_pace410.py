"""K01 neighbour display. Flight, sector messages and light commands remain authoritative."""
def install(change,read,unit):
    peer='    FVector Filtered=FVector::ZeroVector;'
    anchor='static FRetire301 Retire301;'
    move='        P.Filtered=P.Fresh?P.Position:FMath::Lerp(P.Filtered,P.Position,Alpha);'
    level='    const int32 Level=Hold301?Kit.Level:Wanted301;'
    change('GameRuntime.cpp',
        (peer,peer+'\n    FVector Stage410=FVector::ZeroVector;'),
        (anchor,anchor+'\n'+unit('traffic_pace410.inl')),
        (level,'    const int32 Level=(Hold301||!Rise410.Allow(Kit.Level,Wanted301,Metres))?Kit.Level:Wanted301;'),
        (move,'        Traffic64::Present410(P,Delta);'))

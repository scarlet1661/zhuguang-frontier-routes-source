"""Short sessions must not drain a startup queue for unrelated global effects."""
def install(change,read,unit):
    point='#include "Modules/ModuleManager.h"'
    change('Runtime.cpp',(point,point+'\n'+unit('departure450.inl')))
    # Phase 128 reads only a prepared local package fixture. It adds no input or
    # save redirection to the player path. The base guard still requires an
    # unattended offscreen app, run GUID and matching private UserDir.
    probe='    if(Phase==69&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerLaneSettlement"))){'
    resume='''        if(!Loading){
            if(Step==0){
            Check(TEXT("real resume button"),HUD->ClickAuditButton(TEXT("title:resume"))&&G.Started);'''
    change('PackageAudit.cpp',
        ('(Phase<48||Phase>127)', '(Phase<48||Phase>128)'),
        (probe,unit('farewell450.inl')+probe),
        (resume,resume.replace('            Check(TEXT("real resume button"),',
            '            if(WFEntry::IsCovering())return;\n            Check(TEXT("real resume button"),')))

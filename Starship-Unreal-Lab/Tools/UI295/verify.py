"""Run the approved helm and trade interaction against real Slate in an isolated game world."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from Trade293 import verify as trade
from Workflow.resource_budget import check_ubt_trace_access

OUT=trade.E/'Interface295'
SOURCES=('Private/WayfarerStellar.cpp','Public/WayfarerStellar.h','Private/WayfarerSmoothFlight.cpp','Public/WayfarerSmoothFlight.h','Private/WayfarerQuantum.cpp','Public/WayfarerQuantum.h','Private/WayfarerStellarTransit.cpp','Public/WayfarerStellarTransit.h','Private/WayfarerGameplayStellar.cpp','Private/WayfarerFreightSecurity.h','Private/WayfarerFreightSecurity.cpp','Private/WayfarerInterceptor317.inl','Private/WayfarerRobotGround.cpp','Private/WayfarerRobotClearance.cpp','Public/WayfarerRobotGround.h','Private/WayfarerEngineerPawn.cpp','Public/WayfarerEngineerPawn.h','Private/WayfarerEncounterUI.cpp','Private/WayfarerGameRuntime.cpp','Public/WayfarerGameRuntime.h','Public/WayfarerSession.h','Private/WayfarerSession.cpp','Private/WayfarerSessionStellar.cpp','Private/WayfarerCatalog.cpp','Public/WayfarerCatalog.h','Private/WayfarerSaveStore.cpp','Public/WayfarerSaveStore.h','Private/WayfarerEconomy.cpp','Public/WayfarerEconomy.h','Private/WayfarerViewTrade.cpp','Private/WayfarerInteraction.cpp',
         'Private/WayfarerStartMenu.h','Public/WayfarerPursuit.h','Private/WayfarerPursuit.cpp','Private/WayfarerTitle316.inl','Private/WayfarerUIPresentation.h','Public/WayfarerTradePanel.h','Private/WayfarerTradePanel.cpp',
         'Private/WayfarerProcessing.cpp','Public/WayfarerProcessing.h',
         'Private/WayfarerWorkbench298.inl','Private/WayfarerHoldPlan298.h','Private/WayfarerWorkbenchMotion.h','Public/WayfarerClientHUD.h',
         'Private/WayfarerWorkbenchColors.h','Private/WayfarerDriveReadout326.h','Private/WayfarerDevice226.h','Public/WayfarerCabinPresentation.h',
         'Public/WayfarerYard.h','Private/WayfarerYard.cpp','Private/WayfarerDriveDamage.h','Private/WayfarerDriveDamage.cpp',
         'Public/WayfarerFlightPath.h','Private/WayfarerFlightPath.cpp','Public/WayfarerStellarTransit.h',
         'Private/WayfarerBusiness.cpp','Public/WayfarerBusiness.h','Public/WayfarerCargo.h','Private/WayfarerCargo.cpp',
         'Public/WayfarerCharacter.h','Private/WayfarerCharacter.cpp',
         'Public/WayfarerOrbit.h','Private/WayfarerOrbit.cpp',
         'Private/WayfarerPresentationRegression.h','Public/WayfarerInterface225.h','Private/WayfarerInterface225.cpp',
         'Public/WayfarerUILayout.h','Private/WayfarerUILayout.cpp',
         'Private/WayfarerInstrument225.h','Private/WayfarerCabinPresentation.cpp',
         'Private/WayfarerFlightGuidance.cpp','Public/WayfarerFlightGuidance.h',
         'Private/WayfarerRepairUI.cpp','Public/WayfarerRepair.h',
         'Private/WayfarerInterface231.cpp','Public/WayfarerInterface231.h',
         'Private/WayfarerInterface226.cpp','Public/WayfarerInterface226.h',
         'Public/WayfarerFlightVisuals.h','Private/WayfarerFlightVisualState.cpp','Private/WayfarerFlightVisuals.cpp','Private/WayfarerDrivePlumes330.inl','Private/WayfarerLocker331.inl',
         'Public/WayfarerFlightSpace.h','Private/WayfarerFlightSpace.cpp',
         'Public/WayfarerWorldReference.h','Private/WayfarerWorldReference.cpp',
         'Public/WayfarerFlight.h','Private/WayfarerFlight.cpp',
         'Public/WayfarerGameplay.h','Private/WayfarerGameplay.cpp','Public/WayfarerApproachHistory.h',
         'Public/WayfarerApproachFeedback.h','Private/WayfarerApproachFeedback.cpp',
         'Public/WayfarerRobotVisual.h','Private/WayfarerRobotVisual.cpp',
         'Public/WayfarerBenchMotion.h','Private/WayfarerBenchMotion.cpp','Private/WayfarerBenchKeys.inl')

def instrument(hud,sales):
    hud=trade.one(hud,'bool CheckOutlets293(const FString& Picture){',
        (HERE.parent/'UI298/checks.inl').read_text('utf8')+'\nbool CheckOutlets293(const FString& Picture){\n    if(Layout.Workbenches)return Check298(Picture);')
    hud='#include "HAL/PlatformFileManager.h"\n'+hud
    hud=trade.one(hud,'if(WFPackageAudit::Requested())AuditButtons.Add(TEXT("trade:confirm"),AuditButtons.FindRef(Caption));',
        'if(IsRunningCommandlet()||WFPackageAudit::Requested())AuditButtons.Add(TEXT("trade:confirm"),AuditButtons.FindRef(Caption));')
    hud=trade.one(hud,'if(WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));',
        'if(IsRunningCommandlet()||WFPackageAudit::Requested())AuditButtons.Add(Id,AuditButtons.FindRef(Text));')
    start=sales.index('    if(Visual)return')
    sales=sales[:start]+'''    if(!Visual){
        if(!Fixture(TEXT("transaction295")))return {};
        auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);
        Ok &= UI->Transaction295();
        if(!Fixture(TEXT("flight295")))return {};
        UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);
        Ok &= UI->Helm295();
    }
'''+sales[start:]
    return hud,sales

def main():
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])

if __name__=='__main__':
    main()

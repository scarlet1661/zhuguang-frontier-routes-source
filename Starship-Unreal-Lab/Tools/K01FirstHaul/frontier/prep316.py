"""Shipping dock first-use cost. Keep all art, capture intervals and resolution."""
def install(change,read,unit):
    wb=read('WayfarerWorkbench298.inl')
    a=wb.index('const FSlateBrush* Image245(const FString& Key){')
    b=wb.index('        FString block;',a)
    # Do not duplicate the 43 MB of chart literals when applying this transform.
    c=wb.index('        TArray<uint8> bytes;',b)
    d=wb.index('TSharedRef<SWidget> Icon245',c)
    if 'ImportBufferAsTexture2D(bytes)' not in wb[c:d] or 'PortCharts' not in wb[a:b]:
        raise ValueError("recheck Slate chart lifecycle")
    change('Workbench298.inl',(wb[a:b],'static FString EncodedInk316(const FString& Key){\n'),
           (wb[c:d],'        return block;\n}\n'+unit('ink316.inl')))
    change('ClientHUD.cpp',('#include "ImageUtils.h"','#include "ImageUtils.h"\n#include "Async/Async.h"\n#include "Modules/ModuleManager.h"'),
        ('        PrepareTable(Time);','        WarmInk316();\n        PrepareTable(Time);'),
        ('Feed->bCaptureOnMovement=false;','Feed->bCaptureOnMovement=false;\n        Feed->bAlwaysPersistRenderingState=true;'),
        ('    Feed->CaptureSceneDeferred();','    Feed->bCameraCutThisFrame=Cut;\n    Feed->CaptureSceneDeferred();'))

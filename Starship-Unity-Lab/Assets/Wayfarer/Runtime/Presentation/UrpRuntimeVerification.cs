using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
namespace Wayfarer.Presentation
{
    // Runs only inside the existing approved synthetic player, never in normal gameplay or personal save folders.
    public static class UrpRuntimeVerification
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void VerifyPackagedPipeline()
        {
            if(!Application.isBatchMode||!Environment.GetCommandLineArgs().Contains("--wayfarer-verify"))return;
            var p=GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;
            bool pipeline=p&&p.renderScale==1&&p.msaaSampleCount==4&&p.supportsHDR;
            bool lights=p&&p.additionalLightsRenderingMode==LightRenderingMode.PerPixel&&p.supportsAdditionalLightShadows&&p.supportsMainLightShadows;
            bool probes=p&&p.reflectionProbeBlending&&p.reflectionProbeBoxProjection;
            bool text=Resources.Load<Shader>("WorldLabel")&&Resources.Load<Shader>("InstrumentText");
            bool glass=Shader.Find("Wayfarer/Canopy Glass"),metal=Shader.Find("Wayfarer/Industrial Finish");
            bool pass=pipeline&&lights&&probes&&text&&glass&&metal;
            string dir=Path.Combine(Path.GetDirectoryName(Application.dataPath),"Verification","URP");Directory.CreateDirectory(dir);
            File.WriteAllText(Path.Combine(dir,Guid.NewGuid().ToString("N")+".json"),
                Wayfarer.Game.GameJson.Serialize(Wayfarer.Game.D.M("pass",pass,"pipeline",pipeline,"lights",lights,"probes",probes,"fontShaders",text,"glassShader",glass,"metalShader",metal,"gpuVerified",false,"syntheticOnly",true)));
            if(!pass)throw new InvalidOperationException("Packaged URP presentation prerequisites failed");
        }
    }
}

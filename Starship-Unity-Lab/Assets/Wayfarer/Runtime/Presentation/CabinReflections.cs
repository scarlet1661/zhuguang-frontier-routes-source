using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;
using Wayfarer.ApplicationModel;
using Wayfarer.Game;
namespace Wayfarer.Presentation
{
    // The authored four local probes are captured only in a player's graphical game.
    // Editor inspection, preview tests and nographics must never submit render work.
    public sealed class CabinReflections:MonoBehaviour
    {
        public int CaptureRequests {get;private set;}
        GameRoot game;ReflectionProbe[] probes;bool previousEmergency;Coroutine pending;
        public static bool CanCapture=>UnityEngine.Application.isPlaying&&!UnityEngine.Application.isBatchMode&&SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Null&&QualitySettings.realtimeReflectionProbes;
        public void Bind(GameRoot root){game=root;probes=root.Ship.GetComponentsInChildren<ReflectionProbe>();}
        void Start(){if(CanCapture)pending=StartCoroutine(Capture());}
        void Update()
        {
            if(!CanCapture||!game||game.Session==null)return;
            bool emergency=ColdChain.Broken(game.Session.Data)&&(D.B(game.Session.Voyage,"legacy")||game.Flight.Dock=="");
            if(emergency!=previousEmergency&&pending==null){previousEmergency=emergency;pending=StartCoroutine(Capture());}
        }
        IEnumerator Capture()
        {
            // Let the normal cabin light state and world transform settle first.
            yield return null;
            foreach(var probe in probes){
                if(!CanCapture){pending=null;yield break;}
                if(!probe||!probe.enabled)continue;
                CaptureRequests++;int id=probe.RenderProbe();
                float deadline=Time.realtimeSinceStartup+10;
                while(CanCapture&&probe&&!probe.IsFinishedRendering(id)&&Time.realtimeSinceStartup<deadline)yield return null;
            }
            pending=null;
        }
        void OnDisable(){StopAllCoroutines();pending=null;}
    }
}

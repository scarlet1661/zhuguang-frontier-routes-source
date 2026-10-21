using System;
using System.IO;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Wayfarer.Game;
namespace Wayfarer.ApplicationModel
{
    // Batch-only packaged-player acceptance. Its save directory is always a new child
    // of this executable's Verification directory, never persistentDataPath or Godot.
    public sealed class RuntimeVerification:MonoBehaviour
    {
        GameRoot root;string directory;List<object> checks=new List<object>();bool finished;
        // One-shot callback for a fresh scene inside the isolated batch verifier only.
        internal static Action<GameRoot> Reentry;
        public static void Begin(GameRoot root)
        {
            if(!UnityEngine.Application.isBatchMode||UnityEngine.SystemInfo.graphicsDeviceType!=UnityEngine.Rendering.GraphicsDeviceType.Null){UnityEngine.Application.Quit(2);return;}
            if(Reentry!=null){var initialize=Reentry;Reentry=null;initialize(root);return;}
            var verifier=root.gameObject.AddComponent<RuntimeVerification>();verifier.root=root;
            verifier.directory=Path.Combine(Path.GetDirectoryName(UnityEngine.Application.dataPath),"Verification",Guid.NewGuid().ToString("N"));Directory.CreateDirectory(verifier.directory);verifier.StartCoroutine(verifier.Run());
        }
        // CL-105: a failed check also records the save layer's last error, so intermittent failures carry their cause.
        void Check(string name,bool pass){var entry=D.M("name",name,"pass",pass);if(!pass&&root&&root.Save!=null){entry["saveWarning"]=root.Save.Warning;entry["saveError"]=root.Save.LastError;entry["message"]=root.Message;}checks.Add(entry);if(!pass)throw new Exception(name);}
        IEnumerator Run()
        {
            yield return null;
            try{
                root.Initialize(Path.Combine(directory,"synthetic-campaign.json"));Check("actual scene initialization",root.Session!=null&&root.Player.InteriorCamera&&root.Player.OrbitCamera);
                Check("packaged hollow hull has inner contact faces",root.Ship.GetComponentsInChildren<Wayfarer.Presentation.InnerHullCollision>().Count(c=>c.Inner&&c.Inner.enabled)==4);
                var cabin=root.GetComponent<Wayfarer.Presentation.CabinStatusPresentation>();Check("original cargo fixtures bound",cabin!=null);
                Check("all live instruments",GetComponentsInChildren<TextMesh>().Count(t=>t.name.StartsWith("Live instrument line"))==15);
                Check("instrument shader included in player",Resources.Load<Shader>("InstrumentText")!=null);
                var corridor=root.Ship.Find("CorridorSample");
                // Matches Art/Corridor/manifest.json meshCount (52 corridor + 67 cargo wall/light tray CL-100 + 23 habitat wall CL-101 + 28 cockpit CL-111 + 2 side-window sills CL-113).
                Check("Blender corridor survives packaged scene",corridor&&corridor.GetComponentsInChildren<MeshRenderer>().Length==172);
                Check("corridor visuals add no competing collision",corridor.GetComponentsInChildren<Collider>(true).Length==0);
                var typography=root.GetComponent<Wayfarer.Presentation.WorldTextPresentation>();
                Check("imported world labels use live atlas binding",typography&&typography.StyledCount>50);
                Check("world labels keep high density depth-tested font",root.GetComponentsInChildren<TextMesh>(true).Where(t=>t.font&&!t.name.StartsWith("Live instrument line")).All(t=>t.fontSize>=128&&t.GetComponent<Renderer>().sharedMaterial.shader.name=="Wayfarer/World Label"));
                var returnSign=root.Ship.Find("Habitat return sign");
                Check("return-side sign faces cargo approach",returnSign&&Vector3.Dot(-returnSign.forward,Vector3.back)>.999f);
                var reflections=root.GetComponent<Wayfarer.Presentation.CabinReflections>();
                Check("batch player never renders reflection probes",reflections&&!Wayfarer.Presentation.CabinReflections.CanCapture&&reflections.CaptureRequests==0);
                Check("four local reflections included in player",root.Ship.GetComponentsInChildren<ReflectionProbe>().Length==4);
                // The ship also contains two environment directional lights under fixture IDs.
                // Check the sixteen authored cabin lights by ID, not the entire hierarchy count.
                File.WriteAllText(Path.Combine(directory,"lighting-runtime.json"),GameJson.Serialize(D.M("supportsShadows",SystemInfo.supportsShadows,"graphicsDevice",SystemInfo.graphicsDeviceType.ToString(),"lights",root.Ship.GetComponentsInChildren<Light>(true).Select(l=>(object)D.M("id",l.GetComponent<ShipPart>().sourceId,"shadows",l.shadows.ToString(),"renderMode",l.renderMode.ToString(),"enabled",l.enabled,"active",l.gameObject.activeInHierarchy)).ToList())));
                var shadowIds=new[]{"n00958","n00974","n00990","n01006","n01022","n01261","n01400","n01612","n01652","n02184"};
                var cabinLights=root.Ship.GetComponentsInChildren<Light>(true).Where(l=>l.GetComponent<ShipPart>().sourceId.StartsWith("n",StringComparison.Ordinal)).ToArray();
                Check("sixteen cabin lights preserve ten shadows and six fills",cabinLights.Length==16&&cabinLights.All(l=>shadowIds.Contains(l.GetComponent<ShipPart>().sourceId)?l.shadows==LightShadows.Soft&&l.renderMode==LightRenderMode.ForcePixel:l.shadows==LightShadows.None));
                Check("cockpit optical material included",root.Mechanism.Resolve("n01811").GetComponent<Renderer>().sharedMaterial.shader.name=="Wayfarer/Canopy Glass"&&root.Mechanism.Resolve("n01811").GetComponent<Renderer>().sharedMaterial.GetTexture("_RoughnessMap")!=null);
                Check("paused helm cannot accept",!root.UI.RunHelmAction(()=>root.Act("accept"))&&root.Session.Stage=="available");
                // CL-086: leaving from the start menu must not create a campaign that blocks legacy import.
                Check("unstarted exit writes no campaign",root.ExitCheckpoint()&&!File.Exists(root.Save.PathName));
                root.Resume();root.UI.OpenPanel("journal");Check("journal blocks underlying helm",!root.UI.RunHelmAction(()=>root.Act("accept"))&&root.Session.Stage=="available"&&!root.Player.InputEnabled);
                root.UI.ClosePanel();root.UI.RunHelmAction(()=>root.Act("accept"));Check("helm accepts contract",root.Session.Stage=="loading");
                root.UI.RunHelmAction(()=>root.Act("load"));Check("helm loads once",root.Cargo.Busy&&root.Session.Stage=="rendezvous");
                var instruments=root.GetComponent<Wayfarer.Presentation.InstrumentPresentation>();instruments.Refresh();
                Check("instrument waits for physical load",root.Mechanism.Resolve("n00088").GetComponentsInChildren<TextMesh>()[3].text.Contains("0 / 24"));
                root.Travel();Check("travel waits for load",root.Flight.Dock=="haven");
                var crewHome=root.Player.transform.position;var body=root.Player.GetComponent<CharacterController>();body.enabled=false;root.Player.transform.position=new Vector3(6.44f,-1.6f,0);root.SimulatePresentation(.05f);Check("packaged cargo yields to crew on lift",root.Cargo.Waiting);root.Player.transform.position=crewHome;body.enabled=true;
                for(int i=0;i<10000&&root.Cargo.Busy;i++){root.SimulatePresentation(.05f);}Check("packaged cargo loaded",!root.Cargo.Busy);
                instruments.Refresh();Check("instrument shows physically loaded cargo",root.Mechanism.Resolve("n00088").GetComponentsInChildren<TextMesh>()[3].text.Contains("12 / 24"));
                var worldLabels=root.GetComponentsInChildren<TextMesh>(true).Where(t=>t.font&&!t.name.StartsWith("Live instrument line")).ToArray();
                Check("new physical cargo includes manifest labels",worldLabels.Any(t=>t.name=="Manifest"&&t.gameObject.activeInHierarchy));
                Check("new cargo and all world labels retain depth shader",worldLabels.All(t=>t.fontSize>=128&&t.GetComponent<Renderer>().sharedMaterial.shader.name=="Wayfarer/World Label"));
                // Exercise the native font-material reset failure after startup, not just initial Bind.
                foreach(var t in root.GetComponentsInChildren<TextMesh>(true).Where(t=>t.font))t.GetComponent<Renderer>().sharedMaterial=t.font.material;
                typography.RefreshBindings();instruments.RefreshBindings();
                // Null graphics cannot validate texture bindings; the native editor check covers atlas identity.
                Check("world text repairs default font material after atlas reset",worldLabels.All(t=>t.GetComponent<Renderer>().sharedMaterial.shader.name=="Wayfarer/World Label"));
                Check("physical instruments repair depth binding after atlas reset",root.GetComponentsInChildren<TextMesh>(true).Where(t=>t.name.StartsWith("Live instrument line")).All(t=>t.GetComponent<Renderer>().sharedMaterial.shader.name=="Wayfarer/InstrumentText"));
                var labelScales=worldLabels.Select(t=>t.characterSize).ToArray();typography.Register(root.transform);
                Check("repeated text registration preserves physical glyph size",worldLabels.Select((t,i)=>Mathf.Approximately(t.characterSize,labelScales[i])).All(s=>s));
                cabin.Tick(1);Check("loaded receivers lock",root.Fixtures.Find("CargoBerths/Berth0").GetComponentsInChildren<Transform>().Where(t=>t.Find("LatchLever")!=null).All(t=>Quaternion.Angle(t.localRotation,Quaternion.identity)<.01f));
                Check("capacity board follows actual cargo",root.Mechanism.Resolve("n01571").GetComponentInChildren<TextMesh>().text.Contains("12 / 24"));
                root.Travel();Check("one-click departs",root.Flight.Dock=="");
                // CL-086: gates move once per rendered frame (0.8/s), never again in the fixed flight step.
                float gate0=root.Aperture("haven");root.SimulateFlight(.05f);float gate1=root.Aperture("haven");root.SimulatePresentation(.05f);float gate2=root.Aperture("haven");
                Check("hangar gate advances once per frame at design speed",Mathf.Approximately(gate0,gate1)&&Mathf.Abs(gate2-gate1-.04f)<.0001f);
                // CL-086: like Godot blocked(), an open panel holds the voyage and cold-chain clock.
                var held=GameJson.Clone(root.Session.Data);var heldAt=root.Flight.Position;root.UI.OpenPanel("journal");
                for(int i=0;i<60;i++){root.Mechanism.SetDocked(false);root.Mechanism.Tick(.1f);root.FixedStep(.1f);}
                Check("open panel holds voyage and cold-chain clock",root.Flight.Position==heldAt&&D.Equal(held,root.Session.Data));root.UI.ClosePanel();
                for(int i=0;i<60;i++){root.Mechanism.SetDocked(false);root.Mechanism.Tick(.1f);root.FixedStep(.1f);}
                Check("closed panel resumes voyage",root.Flight.Position!=heldAt);
                // CL-086: rendering interpolates between the last two fixed flight states.
                var fromAt=root.Flight.Position;var fromTurn=root.Flight.UnityRotation;root.SimulateFlight(.1f);var toAt=root.Flight.Position;var toTurn=root.Flight.UnityRotation;root.UpdateWorld(.5f);
                var midTurn=Quaternion.Inverse(Quaternion.Slerp(fromTurn,toTurn,.5f));var expected=-(midTurn*FlightController.Reflect(Vector3.Lerp(fromAt,toAt,.5f)));
                Check("world draws between fixed flight steps",fromAt!=toAt&&Vector3.Distance(root.World.localPosition,expected)<.001f&&Quaternion.Angle(root.World.localRotation,midTurn)<.01f);root.UpdateWorld();
                for(int i=0;i<7000&&root.Flight.Dock=="";i++){root.Mechanism.SetDocked(false);root.Mechanism.Tick(.1f);root.SimulateFlight(.1f);}Check("packaged ship reaches relay",root.Flight.Dock=="relay");
                root.Mechanism.SetDocked(true,true);root.Act("deliver");Check("helm settles once",root.Session.Stage=="settled"&&D.I(root.Session.Data,"credits")==1130&&root.Cargo.Busy);
                for(int i=0;i<10000&&root.Cargo.Busy;i++){root.SimulatePresentation(.05f);}Check("packaged unload finishes",!root.Cargo.Busy);root.Act("deliver");Check("no duplicate payment",D.I(root.Session.Data,"credits")==1130);
                cabin.Tick(1);Check("empty receivers release",root.Fixtures.Find("CargoBerths/Berth0").GetComponentsInChildren<Transform>().Where(t=>t.Find("LatchLever")!=null).All(t=>Mathf.Abs(Quaternion.Angle(t.localRotation,Quaternion.identity)-90)<.01f));
                root.Act("next");var quote=root.Session.Quote("ore",2,true);root.Trade(quote);Check("helm market commits",Economy.Units(root.Session.EconomyData)==2);for(int i=0;i<10000&&root.Cargo.Busy;i++){root.SimulatePresentation(.05f);}Check("trade cargo loaded",!root.Cargo.Busy);
                root.Upgrade(root.Session.UpgradeQuote("hold"));cabin.Tick(1);var upper=root.Fixtures.Find("CargoBerths/Berth2");Check("purchased rack capacity and physical receiver",Economy.Capacity(root.Session.EconomyData)==28&&upper.gameObject.activeInHierarchy&&upper.GetComponentsInChildren<Collider>(true).All(c=>c.enabled)&&upper.GetComponentsInChildren<Renderer>().Any(r=>r.enabled));
                root.SelectOrder("greenhouse");root.Act("accept");root.Act("load");for(int i=0;i<10000&&root.Cargo.Busy;i++){root.SimulatePresentation(.05f);}Check("greenhouse mixed shipment",!root.Cargo.Busy&&D.S(root.Session.Data,"order_key")=="greenhouse"&&Enumerable.Range(0,5).Sum(i=>root.Cargo.SeatedUnits(i))==10);
                root.Travel();for(int i=0;i<7000&&root.Flight.Dock=="";i++){root.Mechanism.SetDocked(false);root.Mechanism.Tick(.1f);root.SimulateFlight(.1f);}Check("third station reached",root.Flight.Dock=="meadow");root.Mechanism.SetDocked(true,true);root.Act("deliver");for(int i=0;i<10000&&root.Cargo.Busy;i++){root.SimulatePresentation(.05f);}Check("meadow supplied and private cargo retained",D.S(D.Map(root.Session.EconomyData,"frontier"),"phase")=="restoring"&&!root.Cargo.Busy&&Enumerable.Range(0,5).Sum(i=>root.Cargo.SeatedUnits(i))==2);
                Check("write packaged checkpoint",root.Flight.Checkpoint());var store=new SaveStore(root.Save.PathName);Check("packaged progress reload",D.Equal(store.Load(),root.Session.Data));
                // CL-086: a protected campaign still opens (view only); writes are refused and the file is untouched.
                var protectedBytes=File.ReadAllBytes(root.Save.PathName);root.Session.ReadOnly=true;root.Pause();root.Resume();var refused=root.Session.Act("next");
                Check("protected campaign opens read-only and refuses writes",root.Started&&!root.Paused&&!refused.Ok&&refused.Message==GameSession.ReadOnlyMessage&&root.ExitCheckpoint()&&File.ReadAllBytes(root.Save.PathName).SequenceEqual(protectedBytes));root.Session.ReadOnly=false;
                root.Player.SetExternal(false,false);Check("first person camera",root.Player.InteriorCamera.enabled&&!root.Player.OrbitCamera.enabled);root.Player.SetExternal(true,false);Check("third person camera",root.Player.OrbitCamera.enabled&&!root.Player.InteriorCamera.enabled);
                InteractionVerification.Run(root,directory,Check);
                VoyageVerification.Run(root,directory,Check);
                CommerceVerification.Run(root,directory,Check);
                FlowVerification.Run(root,directory,Check);
                MigrationExperienceVerification.Run(root,directory,Check);
            }catch(Exception e){Finish(1,e.ToString());}
            if(finished)yield break;
            var persistence=PersistenceVerification.Run(root,directory,Check);
            while(!finished){
                object next=null;bool more=false;
                try{more=persistence.MoveNext();if(more)next=persistence.Current;}catch(Exception e){Finish(1,e.ToString());}
                if(finished)yield break;if(!more)break;yield return next;
            }
            Finish(0,"");
        }
        void Finish(int code,string error){if(finished)return;finished=true;File.WriteAllText(Path.Combine(directory,"result.json"),GameJson.Serialize(D.M("checks",checks,"error",error,"exitCode",code,"graphicsValidated",false,"syntheticOnly",true,"graphicsDevice",UnityEngine.SystemInfo.graphicsDeviceType.ToString())));Debug.Log("WAYFARER_VERIFICATION "+directory);UnityEngine.Application.Quit(code);}
    }
}

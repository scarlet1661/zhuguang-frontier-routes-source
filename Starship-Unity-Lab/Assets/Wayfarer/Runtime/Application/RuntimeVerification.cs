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
                var exterior=root.Ship.Find("ExteriorP2");
                var hullContacts=root.Ship.GetComponentsInChildren<Wayfarer.Presentation.InnerHullCollision>(true);
                Check("packaged hollow hull has inner contact faces",hullContacts.Count(c=>c.Inner&&c.Inner.enabled)==(exterior?17:4));
                var beforeHullFaces=hullContacts.Select(c=>c.Inner).ToArray();int beforeBodies=root.Ship.GetComponentsInChildren<Collider>(true).Length;
                Wayfarer.Presentation.InnerHullCollision.Bind(root.Ship);
                Check("hull rebinding preserves contact identities and body count",beforeHullFaces.SequenceEqual(root.Ship.GetComponentsInChildren<Wayfarer.Presentation.InnerHullCollision>(true).Select(c=>c.Inner))&&beforeBodies==root.Ship.GetComponentsInChildren<Collider>(true).Length);
                Check("reported cockpit side-wall penetration and preserved door seat access",CockpitContactVerification.Run(root,directory));
                Check("all S1 and L4 cargo cases have no skin under solid rim bands",CargoEdgeVerification.Run(root,directory));
                if(exterior){
                    Check("r12 exterior meshes survive player",exterior.GetComponentsInChildren<MeshRenderer>(true).Length==60);
                    Check("four solid bevelled rear rails survive player",root.Ship.GetComponentsInChildren<MeshCollider>(true).Count(c=>c.convex&&c.enabled&&c.name.StartsWith("Collision solid Bay_RearDoorRails_"))==4);
                    foreach(string id in new[]{"n02135","n02158"}){
                        var door=root.Mechanism.Resolve(id);var cover=door.Find("GearCover_"+id);var mr=cover?cover.GetComponentInChildren<MeshRenderer>():null;
                        Check("gear cover remains child and inherits material "+id,cover&&mr&&mr.sharedMaterial==door.GetComponent<Renderer>().sharedMaterial&&cover.GetComponentsInChildren<Collider>(true).Length==0);
                    }
                }
                var drives=root.Ship.Find("DrivesP4a");
                Check("P4a eighteen visible meshes survive packaged scene",drives&&drives.GetComponentsInChildren<MeshRenderer>().Count(r=>r.enabled)==18);
                var driveContacts=root.Ship.Find("DriveContactsP4a");
                Check("P4a four drive contacts survive packaged scene",driveContacts&&driveContacts.GetComponentsInChildren<MeshCollider>().Count(c=>c.enabled&&!c.convex&&c.sharedMesh&&c.sharedMesh.vertexCount>0)==4);
                var originalCore=root.Mechanism.Resolve("n01845").GetComponent<MeshRenderer>().sharedMaterial;
                Check("P4a active cores inherit original emission",drives.GetComponentsInChildren<MeshRenderer>().Count(r=>r.name.StartsWith("Drive_Core_")&&r.sharedMaterial==originalCore)==2&&originalCore.IsKeywordEnabled("_EMISSION"));
                var oldDriveParts=root.Ship.GetComponentsInChildren<ShipPart>(true).Where(p=>(p.sourcePath.StartsWith("PortDrive/")||p.sourcePath.StartsWith("StarboardDrive/"))&&p.GetComponent<MeshRenderer>()&&!new[]{"n01841","n01842","n01869","n01870"}.Contains(p.sourceId)).ToArray();
                Check("P4a forty four old drive renderers stay disabled",oldDriveParts.Length==44&&oldDriveParts.All(p=>!p.GetComponent<MeshRenderer>().enabled));
                Check("P4a replaced RCS boxes stay disabled",exterior.GetComponentsInChildren<MeshRenderer>(true).Count(r=>r.name.StartsWith("Hull_RCS_")&&!r.enabled)==2);
                root.GetComponent<Wayfarer.Presentation.WorldTextPresentation>().RefreshBindings();
                Check("retired exterior AUX labels remain hidden after font atlas binding",new[]{"n01804","n01805","n01806","n01807","n01808","n01809"}.All(id=>{var ts=root.Mechanism.Resolve(id).GetComponentsInChildren<TextMesh>(true);return ts.Length==1&&!ts[0].GetComponent<Renderer>().enabled;}));
                Physics.SyncTransforms();
                // MAIN-121: preserve the useful freight identity, but bind its full
                // text footprint to the access hatch on the replacement shoulder.
                // The native audit verifies 3 mm above the visible hatch. The actual
                // physics skin is ~28 mm underneath it and is intentionally unchanged.
                foreach(string id in new[]{"n01858","n01886"}){
                    var label=root.Mechanism.Resolve(id).GetComponentInChildren<TextMesh>();
                    label.font.RequestCharactersInTexture(label.text,label.fontSize,label.fontStyle);
                    root.GetComponent<Wayfarer.Presentation.WorldTextPresentation>().RefreshBindings();
                    var renderer=label.GetComponent<Renderer>();var bounds=renderer.localBounds;var outward=-label.transform.forward;
                    bool supported=renderer.enabled&&label.text=="K\u201301 / FREIGHT"&&renderer.sharedMaterial.shader.name=="Wayfarer/World Label"&&bounds.size.x>.1f&&bounds.size.y>.02f;
                    string shoulder="Collision piece Hull_PowerShoulder_"+(id=="n01858"?"P":"S");
                    for(int x=0;x<=12;x++)for(int y=0;y<=4;y++){
                        var local=new Vector3(Mathf.Lerp(bounds.min.x,bounds.max.x,x/12f),Mathf.Lerp(bounds.min.y,bounds.max.y,y/4f),bounds.center.z);
                        var point=label.transform.TransformPoint(local);
                        var hits=Physics.RaycastAll(point+outward*.02f,-outward,.08f,~0,QueryTriggerInteraction.Ignore).Where(h=>h.transform.IsChildOf(root.Ship)&&h.transform.name==shoulder).OrderBy(h=>h.distance).ToArray();
                        supported&=hits.Length>0&&hits[0].distance>=.040f&&hits[0].distance<=.060f&&Vector3.Dot(hits[0].normal,outward)>.999f;
                    }
                    Check("freight label stays enabled depth-tested and near the real hull skin "+id,supported);
                }
                foreach(string id in new[]{"n01859","n01887"}){
                    var marker=root.Mechanism.Resolve(id);var outward=marker.TransformDirection(Vector3.right)*(id=="n01859"?-1:1);
                    var centre=marker.TransformPoint(marker.GetComponent<MeshFilter>().sharedMesh.bounds.center);
                    var hits=Physics.RaycastAll(centre+outward*.02f,-outward,.20f,~0,QueryTriggerInteraction.Ignore).Where(h=>h.collider.transform.IsChildOf(root.Ship)).OrderBy(h=>h.distance).ToArray();
                    Check("navigation marker supported by current hull collision "+id,marker.GetComponent<Renderer>().enabled&&hits.Length>0&&hits[0].distance>.025f&&hits[0].distance<.12f&&Vector3.Dot(hits[0].normal,outward)>.95f);
                }
                var heatMaterials=drives.GetComponentsInChildren<MeshRenderer>().SelectMany(r=>r.sharedMaterials).Distinct().Where(m=>m.name=="DriveHeatMetal"||m.name=="DriveSootSteel").ToArray();
                Check("P4a URP heat and soot material variants survive build",heatMaterials.Length==2&&heatMaterials.All(m=>m.shader.name=="Universal Render Pipeline/Lit"&&m.IsKeywordEnabled("_METALLICSPECGLOSSMAP")));
                var cabin=root.GetComponent<Wayfarer.Presentation.CabinStatusPresentation>();Check("original cargo fixtures bound",cabin!=null);
                Check("all live instruments",GetComponentsInChildren<TextMesh>().Count(t=>t.name.StartsWith("Live instrument line"))==15);
                Check("instrument shader included in player",Resources.Load<Shader>("InstrumentText")!=null);
                var corridor=root.Ship.Find("CorridorSample");
                // Matches manifest: original 170 + 15 maintenance + 6 habitat ceiling pieces (CL-114 P1a/P1b).
                Check("Blender corridor survives packaged scene",corridor&&corridor.GetComponentsInChildren<MeshRenderer>().Length==191);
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
                BugReportVerification.Run(root,directory,Check);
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

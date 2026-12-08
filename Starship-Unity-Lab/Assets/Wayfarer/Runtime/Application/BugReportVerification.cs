using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.UI;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    internal static class BugReportVerification
    {
        static void Set(object owner,string name,object value)=>owner.GetType().GetField("<"+name+">k__BackingField",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(owner,value);
        internal static void Run(GameRoot root,string directory,Action<string,bool> check)
        {
            var oldSession=root.Session;var oldFlight=root.Flight;var oldStore=root.Save;bool oldPaused=root.Paused,oldStarted=root.Started;
            string folder=Path.Combine(directory,"bug-reports");var camera=root.Player.OrbitCamera;
            var cameraPosition=camera.transform.position;var cameraRotation=camera.transform.rotation;
            GameObject fixture=null;Texture2D image=null;
            try{
                var store=new SaveStore(Path.Combine(directory,"bug-report-campaign.json"));var session=new GameSession(store.Load(),store.Persist,new System.Random(120));
                Set(root,"Save",store);Set(root,"Session",session);Set(root,"Flight",new FlightController(session));
                root.UI.ClosePanel();root.Player.ResetSafePosition();root.Player.SetExternal(true,false);root.Cargo.Finish(session.Data);root.Mechanism.SetDocked(true,true);root.Resume();
                root.Act("accept");root.Act("load");root.SimulatePresentation(.1f);
                check("bug report fixture loads through real one-click action",root.Cargo.Busy&&root.Flight.Checkpoint());
                byte[] bytes=File.ReadAllBytes(store.PathName);var state=GameJson.Serialize(session.Data);var position=root.Flight.Position;
                string cargo=root.Cargo.Status;float extension=root.Mechanism.Extension;
                // The rover and travelling pallet are GameRoot children, not hull children.
                var transforms=root.GetComponentsInChildren<Transform>().Select(t=>(t,t.localPosition,t.localRotation)).ToArray();
                root.UI.OpenReport();var report=root.UI.CurrentReport;root.UI.OpenReport();
                check("report is single modal and Null graphics never starts capture",root.UI.CurrentReport==report&&root.InputBlocked&&!root.UI.ReportCapturing&&!root.Player.InputEnabled&&root.Player.ReportModal);
                for(int i=0;i<60;i++){root.FixedStep(.1f,Vector3.forward);root.SimulatePresentation(.1f);root.Player.Tick(.1f);}
                root.Act("deliver");root.Travel();root.Trade(session.Quote("water",1,true));root.Upgrade(session.UpgradeQuote("hold"));
                check("report holds cargo transforms flight and cold-chain without transactions",GameJson.Serialize(session.Data)==state&&root.Flight.Position==position&&root.Cargo.Status==cargo&&root.Mechanism.Extension==extension&&transforms.All(t=>t.t.localPosition==t.localPosition&&t.t.localRotation==t.localRotation)&&!root.UI.RunHelmAction(()=>root.Act("next")));
                check("empty description cannot create report",!root.UI.SaveReport("  \n",folder)&&!Directory.Exists(folder));
                string obstacle=Path.Combine(directory,"report-output-is-file");File.WriteAllText(obstacle,"synthetic blocker");
                check("report IO failure stays editable without success claim",!root.UI.SaveReport("测试失败后重试",obstacle)&&report.SavedFolder==""&&root.UI.ReportOpen);
                report.Select(new Vector2(.18f,.71f));string description="左侧喷口悬空\n转动后仍然存在；<test> \\\"";
                check("Unicode report persists to isolated output",root.UI.SaveReport(description,folder)&&Directory.Exists(report.SavedFolder));
                var data=(Map)GameJson.Parse(File.ReadAllText(Path.Combine(report.SavedFolder,"report.json")));
                check("report stores description mark snapshot and honest missing screenshot",D.S(data,"description")==description&&D.S(D.Map(data,"capture"),"status")=="no-graphics"&&D.B(D.Map(data,"target"),"userMarked")&&!File.Exists(Path.Combine(report.SavedFolder,"screenshot.png")));
                var keys=data.Keys.OrderBy(k=>k).ToArray();
                check("report uses explicit non-save schema",keys.SequenceEqual(new[]{"schema","id","utc","coordinates","build","screen","camera","player","ui","flight","cargo","systems","privacy","target","description","capture"}.OrderBy(k=>k))&&!GameJson.Serialize(data).Contains(store.PathName)&&!data.ContainsKey("economy"));
                var final=report.SavedFolder;root.UI.SaveReport("duplicate",folder);
                check("save button is idempotent and completed bundle has no partial flag",Directory.GetDirectories(folder).Length==1&&root.UI.CurrentReport.SavedFolder==final&&Directory.GetFiles(final).Length==2);
                root.UI.CloseReport();check("close restores gameplay without changing snapshot save bytes",!root.InputBlocked&&root.Player.InputEnabled&&!root.Player.ReportModal&&File.ReadAllBytes(store.PathName).SequenceEqual(bytes));
                root.SimulatePresentation(.1f);check("cargo animation resumes after report",transforms.Any(t=>t.t.localPosition!=t.localPosition||t.t.localRotation!=t.localRotation));
                for(int i=0;i<12000&&root.Cargo.Busy;i++)root.SimulatePresentation(.1f);
                root.Travel();for(int i=0;i<120;i++){root.SimulatePresentation(.1f);root.FixedStep(.1f);}
                check("report fixture is underway",root.Flight.Cruise&&root.Flight.Dock=="");
                root.UI.OpenReport();var voyageAt=root.Flight.Position;var voyageData=GameJson.Serialize(session.Data);
                for(int i=0;i<50;i++){root.FixedStep(.1f);root.SimulatePresentation(.1f);}
                check("underway report holds navigation and voyage state",root.Flight.Position==voyageAt&&GameJson.Serialize(session.Data)==voyageData);
                root.UI.CloseReport();for(int i=0;i<20;i++){root.SimulatePresentation(.1f);root.FixedStep(.1f);}
                check("closing underway report continues existing navigation",root.Flight.Cruise&&root.Flight.Position!=voyageAt);
                // Terminal focus must not capture the pointer over the report or after losing focus.
                root.Player.SetExternal(false,false);root.UI.OpenPanel("cargo");var focus=root.Player.Focused;
                root.UI.OpenReport();check("terminal report releases focused first-person cursor",!root.Player.WantsCursorLock(true)&&!root.UI.RunScreenAction(1));
                root.UI.CloseReport();check("cancel preserves terminal and camera focus",root.UI.Panel=="cargo"&&root.Player.Focused==focus&&!root.Player.InputEnabled);
                bytes=File.ReadAllBytes(store.PathName);root.UI.OpenReport();root.HandleFocus(false);root.HandleFocus(true);root.UI.CloseReport();
                check("report focus loss stays paused without checkpoint or automatic mouse grab",root.Paused&&!root.Player.InputEnabled&&!root.Player.WantsCursorLock(false)&&!root.Player.WantsCursorLock(true,false)&&File.ReadAllBytes(store.PathName).SequenceEqual(bytes));
                root.UI.OpenReport();root.UI.CloseReport();check("report opened in menu returns to menu",root.Paused);root.Resume();
                // Isolated target beyond the actual game: exercise native camera rays, collider identity and renderer-only hints.
                root.Player.SetExternal(true,false);camera.transform.SetPositionAndRotation(new Vector3(50000,30000,10000),Quaternion.identity);
                fixture=GameObject.CreatePrimitive(PrimitiveType.Cube);fixture.name="Report synthetic target";fixture.transform.SetParent(root.transform);fixture.transform.position=camera.transform.position+Vector3.forward*3;
                fixture.AddComponent<ShipPart>().sourceId="SYNTHETIC-REPORT";Physics.SyncTransforms();
                var aimed=new BugReport(root);var hit=D.Map(D.Map(aimed.Data,"target"),"collisionHit");
                check("report resolves aimed collider stable identity",D.S(hit,"sourceId")=="SYNTHETIC-REPORT");
                var raySamples=D.A();bool rays=true;
                // Also retain the exaggerated far-origin sample. The game keeps the player's camera around the ship at origin.
                foreach(float distance in new[]{50000f,50f}){
                    camera.transform.position=new Vector3(distance,distance*.6f,distance*.2f);var snapshot=new BugReport(root);
                    foreach(var p in new[]{new Vector2(.5f,.5f),new Vector2(.1f,.8f),new Vector2(.9f,.2f)}){
                        var expected=camera.ViewportPointToRay(new Vector3(p.x,p.y));var actual=snapshot.RayAt(p);float originError=Vector3.Distance(expected.origin,actual.origin),angle=Vector3.Angle(expected.direction,actual.direction);
                        raySamples.Add(D.M("cameraX",distance,"viewport",D.A(p.x,p.y),"originError",originError,"angleError",angle,"expectedDirection",D.A(expected.direction.x,expected.direction.y,expected.direction.z),"actualDirection",D.A(actual.direction.x,actual.direction.y,actual.direction.z)));
                        if(distance==50f)rays&=originError<.006f&&angle<.05f;
                    }
                }
                File.WriteAllText(Path.Combine(directory,"report-ray-samples.json"),GameJson.Serialize(raySamples));
                camera.transform.position=new Vector3(50000,30000,10000);
                check("screenshot marker rays match native camera in reachable ship view",rays);
                fixture.GetComponent<Collider>().enabled=false;Physics.SyncTransforms();aimed.Select(new Vector2(.5f,.5f));
                var hints=D.List(D.Map(aimed.Data,"target"),"renderBoundsCandidates").Cast<Map>();
                check("non-colliding art is an explicitly approximate candidate",hints.Any(m=>D.S(m,"sourceId")=="SYNTHETIC-REPORT")&&D.Map(aimed.Data,"target")["collisionHit"]==null);
                var captured=GameJson.Serialize(D.Map(aimed.Data,"camera"));var originalRay=aimed.RayAt(new Vector2(.5f,.5f));camera.transform.position+=Vector3.right;
                var retainedRay=aimed.RayAt(new Vector2(.5f,.5f));
                check("snapshot and ray survive later camera changes",GameJson.Serialize(D.Map(aimed.Data,"camera"))==captured&&retainedRay.origin==originalRay.origin&&retainedRay.direction==originalRay.direction);
                // CPU pixels only: verifies PNG packaging/marker coordinates, not actual GPU capture.
                image=new Texture2D(96,64,TextureFormat.RGB24,false);image.SetPixels(Enumerable.Repeat(Color.gray,96*64).ToArray());image.Apply();aimed.Select(new Vector2(.5f,.5f));
                string imageFolder=aimed.Save(folder,"合成像素测试（非游戏截图）",image,"synthetic");
                var decoded=new Texture2D(2,2);try{check("PNG export keeps original and writes marked copy",decoded.LoadImage(File.ReadAllBytes(Path.Combine(imageFolder,"marked.png")))&&decoded.width==96&&decoded.height==64&&File.Exists(Path.Combine(imageFolder,"screenshot.png"))&&!File.ReadAllBytes(Path.Combine(imageFolder,"marked.png")).SequenceEqual(File.ReadAllBytes(Path.Combine(imageFolder,"screenshot.png"))));}finally{UnityEngine.Object.Destroy(decoded);}
                string renameSource=Path.Combine(directory,"report-rename-pending"),renameFinal=Path.Combine(directory,"report-rename-complete");
                // Real PNG/bundle IO is checked above. Inject every move outcome here
                // so an extra OS lock cannot be confused with our two injected failures.
                int attempts=0,wait=0;bool committed=false;
                BugReport.CommitDirectory(renameSource,renameFinal,(a,b)=>{attempts++;if(attempts<=2)throw new IOException("synthetic transient rename denial",unchecked((int)0x80070005));committed=a==renameSource&&b==renameFinal;},ms=>wait+=ms);
                check("report retries transient rename denial before committing",attempts==3&&wait==60&&committed);
                attempts=0;wait=0;bool denied=false;
                try{BugReport.CommitDirectory(renameSource,renameFinal,(a,b)=>{attempts++;throw new IOException("synthetic persistent sharing denial",unchecked((int)0x80070020));},ms=>wait+=ms);}catch(IOException){denied=true;}
                check("report rename retries are bounded and preserve failure",denied&&attempts==5&&wait==300);
                attempts=0;bool invalid=false;
                try{BugReport.CommitDirectory(renameSource,renameFinal,(a,b)=>{attempts++;throw new DirectoryNotFoundException("synthetic invalid path");},ms=>throw new Exception("invalid paths must not retry"));}catch(DirectoryNotFoundException){invalid=true;}
                check("report does not retry unrelated filesystem errors",invalid&&attempts==1);
                foreach(var screen in new[]{new Vector2(1280,720),new Vector2(1920,1080),new Vector2(3840,2160),new Vector2(1280,1024)}){var canvas=screen/GameUI.Scale(screen);var rect=GameUI.ReportBounds(canvas);check("report layout contained "+screen,rect.x>=0&&rect.y>=0&&rect.xMax<=canvas.x&&rect.yMax<=canvas.y);}
            }finally{
                root.UI.CloseReport();root.UI.ClosePanel();if(fixture)UnityEngine.Object.Destroy(fixture);if(image)UnityEngine.Object.Destroy(image);
                Set(root,"Save",oldStore);Set(root,"Session",oldSession);Set(root,"Flight",oldFlight);Set(root,"Paused",oldPaused);Set(root,"Started",oldStarted);
                root.Cargo.Finish(oldSession.Data);root.Mechanism.SetDocked(oldFlight.Dock!="",true);root.Player.ResetSafePosition();root.Player.SetExternal(true,false);root.Player.InputEnabled=!oldPaused;
                camera.transform.SetPositionAndRotation(cameraPosition,cameraRotation);root.UpdateWorld();
            }
        }
    }
}

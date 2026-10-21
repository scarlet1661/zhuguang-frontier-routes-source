using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Reflection;
using UnityEngine;
using UnityEngine.SceneManagement;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    // Each step unloads the actual game scene and initializes entirely new components.
    // Only fresh synthetic files beneath the packaged verifier's GUID directory are used.
    internal static class PersistenceVerification
    {
        sealed class PumpRandom:System.Random
        {
            public override int Next(int maxValue)=>99;
            public override int Next(int minValue,int maxValue)=>18;
        }
        internal static IEnumerator Run(GameRoot original,string directory,Action<string,bool> check)
        {
            string folder=Path.Combine(directory,"reentry");Directory.CreateDirectory(folder);
            string path=Path.Combine(folder,"campaign.json");var store=new SaveStore(path);store.Load();
            var seed=GameSession.Initial();var paid=Enumerable.Range(1,100).Select(i=>(object)("SYNTHETIC-93-"+i)).ToList();
            seed["credits"]=101000;seed["paid"]=paid;seed["economy"]=Economy.Initial(101000,paid);
            check("reentry seed persists in dedicated directory",store.Persist(seed));
            // CL-105: an outside reader briefly holding the save without delete sharing must be retried, not reported as failure.
            var holder=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read);int retries=store.Retries;
            var release=System.Threading.Tasks.Task.Delay(60).ContinueWith(_=>holder.Dispose());bool persisted=store.Persist(seed);release.Wait();
            check("transient outside file handle is retried, not failed",persisted&&store.Retries>retries&&D.Equal(new SaveStore(path).Load(),seed));
            Map expected=GameJson.Clone(seed);int maintenanceBalance=0,settledBalance=0;double damagedQuality=100;
            for(int phase=0;phase<8;phase++){
                GameRoot game=null;Exception startError=null;
                RuntimeVerification.Reentry=r=>{try{r.Initialize(path);game=r;}catch(Exception e){startError=e;}};
                yield return SceneManager.LoadSceneAsync(original.gameObject.scene.path,LoadSceneMode.Additive);
                yield return null;
                if(startError!=null)throw startError;
                check("fresh scene initialized at restart "+phase,game!=null&&game!=original&&RuntimeVerification.Reentry==null);
                check("entire persisted campaign restored at restart "+phase,D.Equal(game.Session.Data,expected)&&!game.Save.ReadOnly);
                check("no extra ledger writes on startup "+phase,D.Equal(new SaveStore(path).Load(),expected));
                check("committed cargo seated without duplicate transfer "+phase,!game.Cargo.Busy&&Enumerable.Range(0,5).Sum(game.Cargo.SeatedUnits)==CargoStandard.Plan(expected).Sum(b=>b.Units));
                check("restored pose and safe navigation state "+phase,D.Equal(game.Flight.Snapshot(),D.Map(expected,"flight"))&&!game.Flight.Cruise&&!game.Flight.Docking&&game.Flight.Speed==0);
                check("boarding and landing reflect restored dock "+phase,game.Mechanism.Stowed==(game.Flight.Dock=="")&&game.Mechanism.LandingExtension==(game.Flight.Dock==""?0:1));
                if(phase>0){
                    check("all upgrade levels survive restart "+phase,new[]{"hold","insulation","reliability"}.All(k=>Economy.Level(game.Session.EconomyData,k)==2)&&Economy.Capacity(game.Session.EconomyData)==32);
                    check("upgraded racks restored in fresh scene "+phase,game.Fixtures.Find("CargoBerths/Berth2").gameObject.activeInHierarchy&&game.Fixtures.Find("CargoBerths/Berth4").gameObject.activeInHierarchy);
                    foreach(string key in new[]{"insulation","reliability"})check("upgrade equipment restored "+key+"/"+phase,D.List(D.Map(game.Mechanism.Motion,"upgrades"),key).All(id=>game.Mechanism.Resolve((string)id).gameObject.activeInHierarchy));
                }
                game.Resume();
                void Step(int count){for(int i=0;i<count;i++){game.FixedStep(.1f);game.SimulatePresentation(.1f);}}
                void Terminal(string station,string action){
                    var p=game.Player;var body=p.GetComponent<CharacterController>();if(p.Seated)p.ToggleSeat();body.enabled=false;p.transform.position=GameRoot.Stations[station];body.enabled=true;p.SetExternal(false,false);game.UI.ClosePanel();game.Interact();
                    check("restored terminal action reachable "+action,game.UI.Panel==station&&game.Session.Allowed(action));game.Act(action,station);game.UI.ClosePanel();
                }
                void Helm(){game.Player.ResetSafePosition();game.Player.SetExternal(true,false);}
                if(phase==0){
                    foreach(string key in new[]{"hold","insulation","reliability"})for(int level=0;level<2;level++)game.Upgrade(game.Session.UpgradeQuote(key));
                    game.Trade(game.Session.Quote("medicine",2,true));Step(45);
                    check("quit during private purchase transfer",game.Cargo.Busy&&Economy.Units(game.Session.EconomyData)==2);
                }else if(phase==1){
                    typeof(GameSession).GetField("random",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(game.Session,new PumpRandom());
                    game.SelectOrder("medical");game.Act("accept");game.Act("load");Step(80);
                    check("quit during contract loading",game.Cargo.Busy&&game.Session.Stage=="rendezvous"&&D.S(game.Session.Voyage,"plan")=="pump");
                }else if(phase==2){
                    game.Travel();Step(300);check("loaded restart departs normally",game.Flight.Cruise&&game.Flight.Dock=="");game.Flight.Stop();Step(400);
                    check("mid-voyage exit after real pump fault",game.Flight.Dock==""&&ColdChain.Broken(game.Session.Data)&&D.N(game.Session.Voyage,"quality")<100);
                    damagedQuality=D.N(game.Session.Voyage,"quality");Terminal("cargo","backup");Helm();game.Travel();Step(37);
                    check("normal exit occurs during active automatic cruise",game.Flight.Cruise&&game.Flight.Dock=="");
                    check("finite battery saved part used",D.N(game.Session.Voyage,"backup_left")<90&&D.N(game.Session.Voyage,"backup_left")>0);
                }else if(phase==3){
                    check("fault damage and active battery survive restart",ColdChain.Broken(game.Session.Data)&&D.N(game.Session.Voyage,"quality")<=damagedQuality&&D.B(game.Session.Voyage,"backup_on"));
                    Terminal("engineering","diagnose");Terminal("engineering","isolate");Terminal("equipment","spare");
                    maintenanceBalance=D.I(game.Session.Data,"credits");Terminal("pump","replace");Terminal("engineering","retest");
                    check("repair committed without premature contract fee",!ColdChain.Broken(game.Session.Data)&&D.I(game.Session.Voyage,"parts")==120&&D.I(game.Session.Data,"credits")==maintenanceBalance);
                }else if(phase==4){
                    check("repaired fault cannot consume second pump",!ColdChain.Broken(game.Session.Data)&&!game.Session.Allowed("replace")&&!D.B(game.Session.Data,"spare")&&D.I(game.Session.Voyage,"parts")==120&&D.I(game.Session.Data,"credits")==maintenanceBalance);
                    string destination=game.Flight.Destination;game.Travel();
                    check("one-click resumes restored flight",game.Flight.Cruise);for(int i=0;i<9000&&game.Flight.Dock=="";i++)Step(1);
                    check("restored flight reaches destination",game.Flight.Dock==destination&&!game.Flight.SaveFailed);
                    game.Mechanism.SetDocked(true,true);var invoice=Economy.Invoice(game.Session.Data);game.Act("deliver");Step(75);
                    settledBalance=D.I(game.Session.Data,"credits");
                    check("quit during paid contract unload",game.Cargo.Busy&&game.Session.Stage=="settled"&&settledBalance==maintenanceBalance+D.I(invoice,"net"));
                }else if(phase==5){
                    check("unload restart retains private cargo and exact payment",Economy.Units(game.Session.EconomyData)==2&&Enumerable.Range(0,5).Sum(game.Cargo.SeatedUnits)==2&&D.I(game.Session.Data,"credits")==settledBalance);
                    game.Act("deliver");check("restart cannot duplicate contract payment",D.I(game.Session.Data,"credits")==settledBalance&&!game.Cargo.Busy);
                    game.Trade(game.Session.Quote("medicine",1,false));Step(60);check("quit during partial private sale",game.Cargo.Busy&&Economy.Units(game.Session.EconomyData)==1);
                }else if(phase==6){
                    check("partial sale restart preserves remaining cost and quality",Economy.Units(game.Session.EconomyData)==1&&Enumerable.Range(0,5).Sum(game.Cargo.SeatedUnits)==1);
                    var before=File.ReadAllBytes(path);game.ChooseDestination("haven");game.Travel();Step(74);
                    before=File.ReadAllBytes(path);
                    using(var gate=new FileStream(path+".lock",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
                        check("failed exit remains in game and preserves file",!game.PrepareExit()&&game.ExitSaveFailed&&File.ReadAllBytes(path).SequenceEqual(before));
                    }
                    check("exit retries after write lock released",game.PrepareExit()&&!game.ExitSaveFailed);
                }else{
                    check("retry exit restored nonempty cargo and upgrades",Economy.Units(game.Session.EconomyData)==1&&game.Flight.Dock=="");
                }
                if(phase==0||phase==1||phase==3||phase==4||phase==5)
                    check("transaction durable before quit or animation completion "+phase,D.Equal(new SaveStore(path).Load(),game.Session.Data));
                check("normal quit checkpoint succeeds "+phase,game.PrepareExit());expected=GameJson.Clone(game.Session.Data);
                File.WriteAllText(Path.Combine(folder,"phase-"+phase+"-expected.json"),GameJson.Serialize(expected));
                yield return SceneManager.UnloadSceneAsync(game.gameObject.scene);
            }
            CheckRecovery(folder,expected,check);
        }
        static void CheckRecovery(string folder,Map expected,Action<string,bool> check)
        {
            string path=Path.Combine(folder,"recovery.json");var writer=new SaveStore(path);writer.Load();check("backup fixture written",writer.Persist(expected)&&writer.Persist(expected));
            File.WriteAllText(path,"{\"engine\":\"unity\",\"version\":1,\"payload\":");var broken=File.ReadAllBytes(path);var recovery=new SaveStore(path);
            check("truncated primary restores complete backup",D.Equal(recovery.Load(),expected)&&!recovery.ReadOnly&&recovery.Warning!=""&&File.ReadAllBytes(path).SequenceEqual(broken));
            check("recovered checkpoint retains corrupt evidence",recovery.Persist(expected)&&Directory.GetFiles(folder,"recovery.json.corrupt-*").Length==1);
            var stale=new SaveStore(path);stale.Load();var fresh=new SaveStore(path);var newer=fresh.Load();D.List(newer,"journal").Add("Synthetic newer session");check("newer synthetic instance commits",fresh.Persist(newer));
            check("stale session cannot roll back restored progress",!stale.Persist(expected)&&D.Equal(new SaveStore(path).Load(),newer));
            string unreadable=Path.Combine(folder,"protected.json");File.WriteAllText(unreadable,"broken");var locked=new SaveStore(unreadable);locked.Load();check("no valid backup protects damaged file",locked.ReadOnly&&!locked.Persist(expected)&&File.ReadAllText(unreadable)=="broken");
        }
    }
}

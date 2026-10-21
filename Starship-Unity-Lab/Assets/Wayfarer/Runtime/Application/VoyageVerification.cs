using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    // Production controller/terminal flow, exclusively in the synthetic nographics player.
    internal static class VoyageVerification
    {
        sealed class VoyageRandom: System.Random
        {
            readonly int roll;
            internal VoyageRandom(int roll){this.roll=roll;}
            public override int Next(int maxValue)=>roll;
            public override int Next(int minValue,int maxValue)=>18;
        }
        static void Set(object owner,string name,object value)=>owner.GetType().GetField("<"+name+">k__BackingField",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(owner,value);
        internal static void Run(GameRoot root,string directory,Action<string,bool> check)
        {
            var original=root.Session;var originalFlight=root.Flight;var player=root.Player;var body=player.GetComponent<CharacterController>();
            void Move(Vector3 p){if(player.Seated)player.ToggleSeat();body.enabled=false;player.transform.position=p;body.enabled=true;player.SetExternal(false,false);root.UpdateInteraction();}
            void Install(int roll){
                var seed=GameSession.Initial();var paid=Enumerable.Range(1,10).Select(i=>(object)("SYNTHETIC-91-"+i)).ToList();
                seed["credits"]=10100;seed["paid"]=paid;seed["economy"]=Economy.Initial(10100,paid);
                var session=new GameSession(seed,root.Save.Persist,new VoyageRandom(roll));Set(root,"Session",session);Set(root,"Flight",new FlightController(session));
                root.UI.ClosePanel();root.Cargo.Finish(session.Data);root.Mechanism.SetDocked(true,true);Move(new Vector3(1.3f,.08f,1.4f));player.SetExternal(true,false);
            }
            void Drain(){
                Move(new Vector3(1.3f,.08f,1.4f));
                for(int i=0;i<12000&&root.Cargo.Busy;i++)root.SimulatePresentation(.05f);
                check("cold shipment physical transfer completes",!root.Cargo.Busy);
            }
            void Step(int count){for(int i=0;i<count;i++){root.FixedStep(.1f);root.SimulatePresentation(.1f);}}
            void At(string station){root.UI.ClosePanel();Move(GameRoot.Stations[station]);root.Interact();check("cold-chain station reachable "+station,root.UI.Panel==station);}
            void Act(string station,string action){
                At(station);check("cold-chain action offered "+action,root.UI.StationActions(station).Contains(action));
                root.Act(action,station);check("cold-chain action preserves valid state "+action,GameSession.Valid(root.Session.Data));
                root.UI.ClosePanel();
            }
            void Launch(){
                Move(new Vector3(0,0,5.9f));root.Interact();root.Travel();
                bool left=player.Seated&&root.Flight.Cruise&&root.Flight.Dock=="";
                // CL-105: record why a departure did not happen, so intermittent failures carry their cause.
                if(!left)File.AppendAllText(Path.Combine(directory,"launch-diagnostics.txt"),"seated="+player.Seated+" cruise="+root.Flight.Cruise+" dock="+root.Flight.Dock+" saveFailed="+root.Flight.SaveFailed+" cargoBusy="+root.Cargo.Busy+" canTravel="+root.Flight.CanTravel+" aboard="+player.Aboard+" interaction="+root.Interaction+" warning="+root.Save.Warning+" lastError="+root.Save.LastError+" message="+root.Message+"\n");
                check("cold shipment leaves with one helm action",left);
                root.Interact();var position=root.Flight.Position;Step(70);
                check("leaving helm keeps automatic voyage moving",!player.Seated&&body.enabled&&root.Flight.Cruise&&root.Flight.Position!=position);
            }
            void Arrive(){
                root.UI.ClosePanel();string destination=root.Flight.Destination;
                for(int i=0;i<8000&&root.Flight.Dock=="";i++)Step(1);
                // Free trade offers the next route immediately after docking; retain this leg's target.
                check("unattended ship docks at destination",!player.Seated&&root.Flight.Dock==destination&&!root.Flight.SaveFailed);
                check("station cooling stops thermal damage",D.N(root.Session.Voyage,"temperature")==4&&!D.B(root.Session.Voyage,"backup_on"));
            }
            try{
                Install(81);root.SelectOrder("medical");root.Act("accept");root.Act("load");Drain();Launch();Step(347);
                check("pump fault triggers during medical voyage",ColdChain.Broken(root.Session.Data)&&D.S(root.Session.Voyage,"event")=="pump"&&root.Flight.Cruise);
                check("unprotected warming causes permanent cargo loss",D.N(root.Session.Voyage,"temperature")>8&&D.N(root.Session.Voyage,"quality")<100);
                At("cargo");var heldAt=root.Flight.Position;double elapsed=D.N(root.Session.Voyage,"elapsed");Step(15);
                check("repair panel holds ship and cold-chain timer",heldAt==root.Flight.Position&&elapsed==D.N(root.Session.Voyage,"elapsed")&&root.Flight.Cruise);
                root.Act("backup","cargo");
                var saved=new SaveStore(root.Save.PathName).Load();
                check("terminal saves current flight with new repair state",D.B(D.Map(saved,"voyage"),"backup_on")&&D.Equal(D.Map(saved,"flight"),root.Flight.Snapshot()));
                root.UI.ClosePanel();Step(12);
                check("backup cools while unattended cruise continues",D.B(root.Session.Voyage,"backup_on")&&D.N(root.Session.Voyage,"backup_left")<90&&root.Flight.Cruise&&root.Flight.Position!=heldAt);
                Act("engineering","diagnose");Act("engineering","isolate");Act("equipment","spare");
                At("pump");var before=GameJson.Serialize(root.Session.Data);var bytes=File.ReadAllBytes(root.Save.PathName);
                using(var gate=new FileStream(root.Save.PathName+".lock",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
                    root.Act("replace","pump");
                    check("failed repair keeps spare money and saved bytes",before==GameJson.Serialize(root.Session.Data)&&bytes.SequenceEqual(File.ReadAllBytes(root.Save.PathName))&&D.B(root.Session.Data,"spare"));
                    check("failed repair checkpoint safely holds voyage",root.Flight.SaveFailed&&!root.Flight.Cruise&&root.Flight.Speed==0);
                }
                root.Act("replace","pump");check("repair retry consumes one pump without upfront contract charge",D.I(root.Session.Voyage,"parts")==120&&!D.B(root.Session.Data,"spare")&&D.I(root.Session.Data,"credits")==10100&&!root.Flight.SaveFailed);
                root.UI.ClosePanel();Act("engineering","retest");
                check("pump retest resolves alarm and backup",!ColdChain.Broken(root.Session.Data)&&!D.B(root.Session.Voyage,"backup_on"));
                double damagedQuality=D.N(root.Session.Voyage,"quality");saved=new SaveStore(root.Save.PathName).Load();
                check("mid-voyage reload retains repair damage and location",D.Equal(saved,root.Session.Data)&&new GameSession(saved,_=>true,new System.Random()).Allowed("replace")==false);
                Move(new Vector3(0,0,5.9f));root.Interact();root.Travel();root.Interact();Arrive();
                check("cooling does not restore lost contract quality",D.N(root.Session.Voyage,"quality")<=damagedQuality);
                var bill=Economy.Invoice(root.Session.Data);int credit=D.I(root.Session.Data,"credits");player.SetExternal(true,false);root.Act("deliver");Drain();
                check("one-click medical delivery charges actual damage and pump once",root.Session.Stage=="settled"&&D.I(root.Session.Data,"credits")==credit+D.I(bill,"net")&&D.I(bill,"parts")==120&&D.I(bill,"loss")>0&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==0);
                credit=D.I(root.Session.Data,"credits");player.SetExternal(true,false);root.Act("deliver");check("medical invoice cannot settle twice",D.I(root.Session.Data,"credits")==credit&&!root.Cargo.Busy);

                Install(80);root.SelectOrder("medical");root.Act("accept");root.Act("load");Drain();Launch();Step(120);
                check("fan fault selected independently",D.S(root.Session.Voyage,"event")=="fan");
                Act("engineering","diagnose");Act("engineering","restart_fan");
                check("fan restart needs no spare and no parts charge",!ColdChain.Broken(root.Session.Data)&&!D.B(root.Session.Data,"spare_issued")&&D.I(root.Session.Voyage,"parts")==0&&root.Flight.Cruise);
                Arrive();player.SetExternal(true,false);root.Act("deliver");Drain();
                check("fan shipment delivers full quality without pump fee",D.I(D.Map(root.Session.Data,"receipt"),"parts")==0&&D.I(D.Map(root.Session.Data,"receipt"),"quality")==100);

                Install(81);root.Trade(root.Session.Quote("medicine",2,true));Drain();Launch();Step(120);
                Act("cargo","backup");root.Flight.Stop();Step(920);
                check("finite emergency battery expires without free reset",D.N(root.Session.Voyage,"backup_left")==0&&!D.B(root.Session.Voyage,"backup_on")&&!root.Session.Allowed("backup")&&ColdChain.Broken(root.Session.Data));
                Step(200);check("private medicine also suffers unrecoverable heat damage",D.N(D.Map(D.Map(root.Session.EconomyData,"hold"),"medicine"),"quality")<100);
                Act("engineering","diagnose");Act("engineering","isolate");Act("equipment","spare");credit=D.I(root.Session.Data,"credits");Act("pump","replace");Act("engineering","retest");
                check("private trade pump repair debits exactly once",D.I(root.Session.Data,"credits")==credit-120&&D.List(root.Session.EconomyData,"ledger").OfType<Map>().Count(e=>D.S(e,"kind")=="maintenance")==1);
                Move(new Vector3(0,0,5.9f));root.Interact();root.Travel();root.Interact();Arrive();
                var quote=root.Session.Quote("medicine",2,false);credit=D.I(root.Session.Data,"credits");player.SetExternal(true,false);root.Trade(quote);Drain();
                check("private cold cargo unloads and sells without duplicate repair cost",D.N(quote,"quality")<100&&Economy.Units(root.Session.EconomyData)==0&&D.I(root.Session.Data,"credits")==credit+D.I(quote,"total")&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==0);

                Install(0);root.SelectOrder("medical");root.Act("accept");root.Act("load");Drain();Launch();Arrive();
                check("uneventful medical journey stays quiet and intact",D.S(root.Session.Voyage,"event")=="none"&&D.N(root.Session.Voyage,"quality")==100&&!ColdChain.Broken(root.Session.Data));
                check("previous fault prevents forced consecutive failures",ColdChain.UpgradedPlan(99,"pump",0)=="none"&&ColdChain.UpgradedPlan(99,"fan",0)=="none");
                File.WriteAllText(Path.Combine(directory,"voyage-coverage.txt"),"Synthetic pump/fan/quiet medical contracts and private cold cargo. Public helm, E, terminal, save-lock failure, physical loading/unloading and invoice paths; no OS input, personal data or GPU frames.");
            }finally{
                root.UI.ClosePanel();Set(root,"Session",original);Set(root,"Flight",originalFlight);root.Cargo.Finish(original.Data);root.Mechanism.SetDocked(originalFlight.Dock!="",true);
                root.Save.Persist(original.Data);Move(new Vector3(1.3f,.08f,1.4f));player.SetExternal(true,false);
            }
        }
    }
}

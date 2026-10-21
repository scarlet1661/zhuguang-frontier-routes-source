using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.Presentation;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    // Runs only inside the existing isolated packaged-player verifier, without OS input.
    internal static class InteractionVerification
    {
        static void Set(object owner,string name,object value)=>owner.GetType().GetField("<"+name+">k__BackingField",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(owner,value);
        internal static void Run(GameRoot root,string directory,Action<string,bool> check)
        {
            var original=root.Session;var flight=root.Flight;var player=root.Player;var body=player.GetComponent<CharacterController>();
            void Move(Vector3 p){if(player.Seated)player.ToggleSeat();body.enabled=false;player.transform.position=p;body.enabled=true;player.SetExternal(false,false);root.UpdateInteraction();}
            void Install(Map data){var s=new GameSession(data,root.Save.Persist,new System.Random(90));Set(root,"Session",s);Set(root,"Flight",new FlightController(s));root.UI.ClosePanel();root.Cargo.Finish(s.Data);root.Mechanism.SetDocked(true,true);}
            void Drain(){Move(new Vector3(1.3f,.08f,1.4f));for(int i=0;i<12000&&root.Cargo.Busy;i++)root.SimulatePresentation(.05f);}
            var screens=root.GetComponent<TerminalScreenPresentation>();
            void Terminal(string station,string action){
                Move(GameRoot.Stations[station]);root.Interact();
                check("legacy terminal offers "+station+"/"+action,root.UI.Panel==station&&root.UI.StationActions(station).Contains(action));
                string before=GameJson.Serialize(root.Session.Data);
                if(screens.Has(station)){
                    // CL-104 round 2: the page is on the terminal's own screen and the number key path commits it.
                    check("terminal page on its own screen "+station,root.UI.OnScreen&&screens.Shown==station&&screens.RowsVisible(station)&&!screens.LabelsVisible(station)&&player.Focused&&screens.Lines(station).Any(l=>l.Contains(Wayfarer.UI.GameUI.ActionLabel(action))));
                    check("screen number key runs "+action,root.UI.RunScreenAction(root.UI.StationActions(station).ToList().IndexOf(action)+1));
                }else root.Act(action,station);
                check("legacy terminal commits "+action,before!=GameJson.Serialize(root.Session.Data)&&GameSession.Valid(root.Session.Data));
                root.UI.ClosePanel();
                if(screens.Has(station))check("leaving restores static screen and view "+station,screens.Shown==""&&screens.LabelsVisible(station)&&!screens.RowsVisible(station)&&!player.Focused);
                if(root.Cargo.Busy)Drain();
            }
            try{
                check("five maintenance terminals bound to their screen faces",TerminalScreenPresentation.Terminals.Keys.All(screens.Has));
                foreach(string station in TerminalScreenPresentation.Terminals.Keys){
                    Move(GameRoot.Stations[station]);root.HandleInteractKey();
                    check("E opens focused screen "+station,root.UI.Panel==station&&player.Focused&&screens.Shown==station);
                    string snapshot=GameJson.Serialize(root.Session.Data);root.HandleInteractKey();
                    check("E closes screen without changing campaign "+station,root.UI.Panel==""&&!player.Focused&&screens.Shown==""&&snapshot==GameJson.Serialize(root.Session.Data));
                }
                root.UI.OpenPanel("journal");root.HandleInteractKey();
                check("E cannot dismiss or interact behind journal",root.UI.Panel=="journal"&&!player.Focused);root.UI.ClosePanel();
                player.SetExternal(true,false);root.Interact();check("E from exterior returns to interior",!player.External&&player.InteriorCamera.enabled);
                player.SetExternal(true,false);root.UI.OpenPanel("journal");root.Interact();
                check("modal refuses E view switch",player.External&&root.UI.Panel=="journal");root.UI.ClosePanel();
                Move(new Vector3(-.5f,0,-8.35f));root.Interact();
                check("nearer pump wins over earlier engineering entry",root.UI.Panel=="pump");root.UI.ClosePanel();
                Move(new Vector3(-1.05f,1,-8.35f));check("terminal rejects wrong deck height",root.NearbyStation()=="");
                Move(GameRoot.Stations["bridge"]);check("modern campaign omits retired bridge terminal",root.NearbyStation()!="bridge");
                Move(new Vector3(0,0,5.9f));root.Interact();check("E enters seat and exposes leave hint",player.Seated&&root.InteractionHint.Contains("离开"));
                root.Interact();check("E leaves seat with walking collider",!player.Seated&&body.enabled);
                Move(new Vector3(0,0,-9.2f));var light=root.Mechanism.Resolve("n00958").GetComponent<Light>();Color normal=light.color;
                root.Interact();check("engineering switch applies emergency lighting",root.ManualEmergency&&root.EmergencyLighting&&light.color!=normal);
                root.Interact();check("engineering switch restores authored light color",!root.ManualEmergency&&light.color==normal);

                // A supported pre-streamlining campaign must still complete through its original terminals.
                var legacy=GameSession.Initial();legacy["transport"]=false;legacy["voyage"]=ColdChain.Initial(true);
                check("legacy synthetic fixture valid",GameSession.Valid(legacy));Install(legacy);
                Terminal("contracts","accept");Terminal("cargo","load");
                Terminal("cargo","secure");Terminal("life","life");Terminal("engineering","power");Terminal("bridge","test");
                Move(new Vector3(0,0,-9.2f));root.Interact();
                check("fault cannot be hidden by lighting switch",root.EmergencyLocked&&root.EmergencyLighting&&!root.ManualEmergency&&root.Message.Contains("锁定"));
                Terminal("engineering","diagnose");Terminal("engineering","isolate");Terminal("equipment","spare");
                Terminal("pump","replace");Terminal("engineering","retest");Terminal("bridge","release");
                Terminal("observation","dispatch");Terminal("cargo","handover");
                check("legacy handover physically empties contract cargo",!root.Cargo.Busy&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==0);
                Terminal("contracts","settle");int credits=D.I(root.Session.Data,"credits");
                root.Act("settle","contracts");check("legacy settlement cannot pay twice",root.Session.Stage=="settled"&&credits>0&&D.I(root.Session.Data,"credits")==credits);

                // Same synthetic opening-balance convention as TransitVerification:
                // legacy seed money must be backed by paid contract IDs (1010 each).
                var trade=GameSession.Initial();var paid=Enumerable.Range(1,10).Select(i=>(object)("SYNTHETIC-90-"+i)).ToList();
                trade["credits"]=10100;trade["paid"]=paid;trade["economy"]=Economy.Initial(10100,paid);
                check("funded synthetic trade fixture has a balanced ledger",GameSession.Valid(trade));Install(trade);Move(new Vector3(1.3f,.08f,1.4f));player.SetExternal(true,false);
                root.UI.OpenPanel("map");string held=GameJson.Serialize(root.Session.Data);root.Trade(root.Session.Quote("ore",3,true));root.Travel();
                check("open map blocks trade and departure at controller",held==GameJson.Serialize(root.Session.Data)&&!root.Cargo.Busy&&root.Flight.Dock=="haven");root.UI.ClosePanel();
                var first=root.Session.Quote("ore",3,true);root.Trade(first);
                check("purchase starts physical delivery without instant cargo",root.Cargo.Busy&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==0);
                held=GameJson.Serialize(root.Session.Data);root.Trade(root.Session.Quote("water",2,true));root.Travel();
                check("busy loader refuses second transaction and departure",held==GameJson.Serialize(root.Session.Data)&&root.Flight.Dock=="haven");Drain();
                check("small purchase finishes as three units",!root.Cargo.Busy&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==3);
                player.SetExternal(true,false);root.Trade(root.Session.Quote("water",2,true));Drain();
                check("mixed purchase retains previous cargo",!root.Cargo.Busy&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==5);
                player.SetExternal(true,false);root.Trade(root.Session.Quote("ore",1,false));Drain();
                var visible=(System.Collections.Generic.List<CargoBay>)typeof(CargoPresentation).GetField("visible",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(root.Cargo);
                check("partial sale leaves correct mixed manifest",!root.Cargo.Busy&&visible.Sum(b=>b.Units)==4&&visible.SelectMany(b=>b.Cases).Count(c=>c.Good=="ore")==2&&visible.SelectMany(b=>b.Cases).Count(c=>c.Good=="water")==2);
                player.SetExternal(true,false);held=GameJson.Serialize(root.Session.Data);
                using(var gate=new FileStream(root.Save.PathName+".lock",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
                    var bytes=File.ReadAllBytes(root.Save.PathName);root.Trade(root.Session.Quote("water",1,false));
                    check("failed sale saves neither balance nor animation",held==GameJson.Serialize(root.Session.Data)&&!root.Cargo.Busy&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==4&&bytes.SequenceEqual(File.ReadAllBytes(root.Save.PathName)));
                }
                File.WriteAllText(Path.Combine(directory,"interaction-coverage.txt"),"Direct production E/terminal/helm actions; full legacy terminal loop; mixed 3+2 units, partial sale, busy and write-failure gates. Synthetic data only; no OS input or rendered frames.");
            }finally{
                root.UI.ClosePanel();Set(root,"Session",original);Set(root,"Flight",flight);root.Cargo.Finish(original.Data);root.Mechanism.SetDocked(flight.Dock!="",true);
                root.Save.Persist(original.Data);Move(new Vector3(1.3f,.08f,1.4f));player.SetExternal(true,false);root.GetComponent<CabinStatusPresentation>().Tick(0);
            }
        }
    }
}

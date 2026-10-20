using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Reflection;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    internal static class FlowVerification
    {
        sealed class QuietRandom:System.Random {public override int Next(int maxValue)=>0;public override int Next(int minValue,int maxValue)=>18;}
        static void Set(object owner,string name,object value)=>owner.GetType().GetField("<"+name+">k__BackingField",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(owner,value);
        internal static void Run(GameRoot root,string directory,Action<string,bool> check)
        {
            var savedSession=root.Session;var savedFlight=root.Flight;
            var refresh=(Action)Delegate.CreateDelegate(typeof(Action),root,typeof(GameRoot).GetMethod("RefreshUpgrades",BindingFlags.Instance|BindingFlags.NonPublic));
            void Home(){root.UI.ClosePanel();root.Player.ResetSafePosition();root.Player.SetExternal(true,false);}
            void Step(){root.FixedStep(.1f);root.SimulatePresentation(.1f);}
            void Drain(){for(int i=0;i<16000&&root.Cargo.Busy;i++)Step();check("flow physical transfer finishes",!root.Cargo.Busy);}
            int Physical()=>Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits);
            void Held(){var before=GameJson.Serialize(root.Session.Data);root.Travel();root.Act("next");root.Act("load");root.Act("deliver");root.SelectOrder("relief");check("busy transfer refuses departure and repeated service",root.Flight.Dock!=""&&before==GameJson.Serialize(root.Session.Data));}
            void Reach(){string destination=root.Flight.Destination;root.Travel();check("one action starts automatic trip",root.Flight.Cruise&&root.Flight.Dock=="");for(int i=0;i<9000&&root.Flight.Dock=="";i++)Step();check("automatic trip docks without extra action",root.Flight.Dock==destination&&!root.Flight.SaveFailed);check("arrival advertises one-click delivery",root.UI.ObjectiveText().Contains("一键卸货结算"));}
            try{
                var seed=GameSession.Initial();var paid=Enumerable.Range(1,10).Select(i=>(object)("SYNTHETIC-94-"+i)).ToList();seed["credits"]=10100;seed["paid"]=paid;seed["economy"]=Economy.Initial(10100,paid);
                var session=new GameSession(seed,root.Save.Persist,new QuietRandom());Set(root,"Session",session);Set(root,"Flight",new FlightController(session));session.Changed+=refresh;Home();root.Cargo.Finish(session.Data);root.Mechanism.SetDocked(true,true);root.Resume();
                root.Upgrade(session.UpgradeQuote("hold"));root.Upgrade(session.UpgradeQuote("hold"));check("flow starts with actual 32U upgrade",Economy.Capacity(session.EconomyData)==32);
                // Continuous campaign, no replacing the session/position between routes.
                foreach(string order in new[]{"bulk","relief","medical","greenhouse"}){
                    if(session.Stage=="settled")root.Act("next");root.SelectOrder(order);int balance=D.I(session.Data,"credits");root.Act("accept");
                    check("order accepted without advance fee "+order,session.Stage=="loading"&&D.I(session.Data,"credits")==balance);
                    if(order=="bulk"){root.Trade(session.Quote("water",12,true));check("reserved order leaves 12U private capacity",root.Cargo.Busy&&Economy.Units(session.EconomyData)==12);Held();Drain();}
                    root.Act("load");check("single load prepares full order "+order,root.Cargo.Busy&&session.Stage=="rendezvous"&&!session.Allowed("test")&&!session.Allowed("release"));Held();Drain();
                    check("all contract and private cargo physically seated "+order,Physical()==session.BatchCount*4+Economy.Units(session.EconomyData));
                    var privateBefore=CargoStandard.Plan(session.Data).Select(b=>b.Cases.Where(c=>c.Role=="trade").Sum(c=>c.Units)).ToArray();
                    Reach();var hold=GameJson.Clone(D.Map(session.EconomyData,"hold"));var invoice=Economy.Invoice(session.Data);balance=D.I(session.Data,"credits");string id=session.ContractId;root.Act("deliver");
                    check("one action settles complete order "+order,session.Stage=="settled"&&root.Cargo.Busy&&D.I(session.Data,"credits")==balance+D.I(invoice,"net"));
                    // Inspect actual scheduled carrier payloads, not just final inventory numbers.
                    var jobs=(IEnumerable)root.Cargo.GetType().GetField("jobs",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(root.Cargo);int outgoing=0,privateOutgoing=0;
                    foreach(object job in jobs){var payload=(CargoBay)job.GetType().GetField("Load").GetValue(job);outgoing+=payload.Units;privateOutgoing+=payload.Cases.Where(c=>c.Role=="trade").Sum(c=>c.Units);}
                    check("delivery schedules only contracted cargo "+order,privateOutgoing==0&&outgoing==session.BatchCount*4);
                    check("private berths stay stable through settlement "+order,privateBefore.SequenceEqual(CargoStandard.Plan(session.Data).Select(b=>b.Cases.Where(c=>c.Role=="trade").Sum(c=>c.Units))));
                    Held();Drain();check("delivery preserves private goods quality and cost "+order,D.Equal(hold,D.Map(session.EconomyData,"hold"))&&Physical()==Economy.Units(session.EconomyData));
                    balance=D.I(session.Data,"credits");root.Act("deliver");check("same contract cannot settle twice "+order,!root.Cargo.Busy&&D.I(session.Data,"credits")==balance&&D.List(session.Data,"paid").Count(x=>(string)x==id)==1);
                    if(order=="bulk"){root.Trade(session.Quote("water",10,false));Held();Drain();check("sell part of retained cargo without touching order",Physical()==2&&Economy.Units(session.EconomyData)==2);}
                    check("complete leg remains valid and persisted "+order,root.Flight.Checkpoint()&&D.Equal(new SaveStore(root.Save.PathName).Load(),session.Data));
                }
                check("greenhouse contract completes supply event",D.S(D.Map(session.EconomyData,"frontier"),"phase")=="restoring");
                File.WriteAllText(Path.Combine(directory,"flow-coverage.txt"),"Four consecutive public order/load/travel/deliver cycles: bulk/relief/medical/greenhouse, real transfer queues and natural arrival deployment, mixed private cargo retained, busy/idempotence and saved ledger checks. No personal data or OS input.");
            }finally{Home();Set(root,"Session",savedSession);Set(root,"Flight",savedFlight);root.Cargo.Finish(savedSession.Data);root.Mechanism.SetDocked(savedFlight.Dock!="",true);refresh();root.Save.Persist(savedSession.Data);}
        }
    }
}

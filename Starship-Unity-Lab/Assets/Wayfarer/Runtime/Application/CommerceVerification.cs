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
    internal static class CommerceVerification
    {
        static void Set(object owner,string name,object value)=>owner.GetType().GetField("<"+name+">k__BackingField",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(owner,value);
        internal static void Run(GameRoot root,string directory,Action<string,bool> check)
        {
            var original=root.Session;var flight=root.Flight;var player=root.Player;var body=player.GetComponent<CharacterController>();
            var refresh=(Action)Delegate.CreateDelegate(typeof(Action),root,typeof(GameRoot).GetMethod("RefreshUpgrades",BindingFlags.Instance|BindingFlags.NonPublic));
            void Home(){if(player.Seated)player.ToggleSeat();body.enabled=false;player.transform.position=new Vector3(1.3f,.08f,1.4f);body.enabled=true;player.SetExternal(true,false);root.UI.ClosePanel();}
            void Install(){var d=GameSession.Initial();var paid=Enumerable.Range(1,100).Select(i=>(object)("SYNTHETIC-92-"+i)).ToList();d["credits"]=101000;d["paid"]=paid;d["economy"]=Economy.Initial(101000,paid);var s=new GameSession(d,root.Save.Persist,new System.Random(92));Set(root,"Session",s);Set(root,"Flight",new FlightController(s));s.Changed+=refresh;refresh();Home();root.Cargo.Finish(s.Data);root.Mechanism.SetDocked(true,true);}
            void Drain(){Home();for(int i=0;i<14000&&root.Cargo.Busy;i++)root.SimulatePresentation(.05f);check("commerce physical transfer finishes",!root.Cargo.Busy);root.SimulatePresentation(.1f);}
            void Trade(string good,int units,bool buy){var q=root.Session.Quote(good,units,buy);check("valid trade quote "+good+"/"+units+"/"+buy,D.B(q,"ok"));int credits=D.I(root.Session.Data,"credits");root.Trade(q);check("trade commits quoted money exactly",D.I(root.Session.Data,"credits")==credits+(buy?-1:1)*D.I(q,"total")&&GameSession.Valid(root.Session.Data));Drain();}
            void Upgrade(string key){int before=Economy.Level(root.Session.EconomyData,key);var q=root.Session.UpgradeQuote(key);check("upgrade quote available "+key,D.B(q,"ok"));int credits=D.I(root.Session.Data,"credits");root.Upgrade(q);root.SimulatePresentation(.1f);check("upgrade applies level and quoted cost "+key,Economy.Level(root.Session.EconomyData,key)==before+1&&D.I(root.Session.Data,"credits")==credits-D.I(q,"price")&&GameSession.Valid(root.Session.Data));}
            void Reach(string port){root.ChooseDestination(port);var predicted=Economy.ProjectedMarket(root.Session.EconomyData,port);int cycle=D.I(D.Map(root.Session.EconomyData,"market"),"cycle");root.Travel();check("trade voyage departs with one action",root.Flight.Dock==""&&root.Flight.Cruise);for(int i=0;i<8000&&root.Flight.Dock=="";i++){root.FixedStep(.1f);root.SimulatePresentation(.1f);}check("trade voyage reaches chosen port",root.Flight.Dock==port);check("arrival prices and stocks match forecast",D.Equal(D.Map(predicted,"stocks"),D.Map(root.Session.EconomyData,"stocks"))&&D.Equal(D.Map(predicted,"market"),D.Map(root.Session.EconomyData,"market"))&&D.I(D.Map(root.Session.EconomyData,"market"),"cycle")==cycle+1);var stable=GameJson.Serialize(root.Session.EconomyData);root.Flight.Checkpoint();root.Flight.Checkpoint();check("repeat docking saves do not refresh supply",stable==GameJson.Serialize(root.Session.EconomyData));root.Mechanism.SetDocked(true,true);}
            try{
                Install();
                for(int level=0;level<=2;level++){
                    if(level>0)Upgrade("hold");int cap=24+4*level;
                    Trade("water",level==0?24:4,true);
                    check("capacity agrees with physical cargo at level "+level,Economy.Capacity(root.Session.EconomyData)==cap&&Economy.Units(root.Session.EconomyData)==cap&&Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==cap&&CargoStandard.Plan(root.Session.Data).All(b=>b.Units<=CargoStandard.BayCapacity[b.Index]));
                    check("full hold rejects extra unit",!D.B(root.Session.Quote("water",1,true),"ok"));
                    check("upper rack visibility matches purchased capacity",root.Fixtures.Find("CargoBerths/Berth2").gameObject.activeInHierarchy==(level>=1)&&root.Fixtures.Find("CargoBerths/Berth4").gameObject.activeInHierarchy==(level>=2));
                    check("capacity instrument agrees with physical load",root.Mechanism.Resolve("n01571").GetComponentInChildren<TextMesh>().text.Contains(cap+" / "+cap));
                    check("cold full hold cannot reserve another contract",!root.Session.Allowed("accept"));
                }
                check("maximum cargo upgrade cannot be purchased twice",!D.B(root.Session.UpgradeQuote("hold"),"ok"));
                Trade("water",32,false);root.SelectOrder("bulk");root.Act("accept");
                check("entire accepted order reserves capacity before loading",Economy.Reserved(root.Session.Data)==20&&D.B(root.Session.Quote("water",12,true),"ok")&&!D.B(root.Session.Quote("water",13,true),"ok"));
                check("unfinished contract rejects upgrades",!D.B(root.Session.UpgradeQuote("insulation"),"ok"));
                Trade("water",12,true);root.Act("load");Drain();
                check("mixed contract and private cargo really fills 32U",Enumerable.Range(0,5).Sum(root.Cargo.SeatedUnits)==32&&CargoStandard.Plan(root.Session.Data).SelectMany(b=>b.Cases).Where(c=>c.Role=="contract").Sum(c=>c.Units)==20);

                Install();
                for(int level=0;level<=2;level++){
                    if(level>0){Upgrade("insulation");Upgrade("reliability");}
                    var thermal=GameJson.Clone(root.Session.Data);thermal["order_key"]="medical";thermal["loaded"]=1;GameSession.PrepareDeparture(thermal);D.Map(thermal,"flight")["dock"]="";var v=D.Map(thermal,"voyage");v["plan"]="pump";v["event"]="pump";v["elapsed"]=18d;v["trigger_at"]=18d;
                    v["prepared"]=true;check("upgraded thermal fixture valid",GameSession.Valid(thermal));ColdChain.Advance(thermal,10);
                    check("insulation changes actual warming at grade "+level,Math.Abs(D.N(v,"temperature")-new[]{5.8,5.2,4.8}[level])<.00001);
                    int faults=Enumerable.Range(0,100).Count(roll=>ColdChain.UpgradedPlan(roll,"none",Economy.Level(root.Session.EconomyData,"reliability"))!="none");
                    check("reliability matches advertised probability at grade "+level,faults==new[]{40,25,10}[level]);
                    foreach(string key in new[]{"insulation","reliability"}){
                        var ids=D.List(D.Map(root.Mechanism.Motion,"upgrades"),key);
                        check("visible upgrade equipment matches grade "+key+"/"+level,ids.Select((id,i)=>root.Mechanism.Resolve((string)id).gameObject.activeInHierarchy==(i<level)).All(x=>x));
                    }
                }
                check("all grades persist and reload consistently",root.Flight.Checkpoint()&&D.Equal(new SaveStore(root.Save.PathName).Load(),root.Session.Data));
                Install();var before=GameJson.Serialize(root.Session.Data);var oldTrade=root.Session.Quote("food",3,true);var oldUpgrade=root.Session.UpgradeQuote("hold");
                for(int i=0;i<10;i++){root.Session.Quote("food",3,true);root.Session.UpgradeQuote("hold");Economy.ProjectedMarket(root.Session.EconomyData,"meadow");root.UI.MarketRow("food");}
                check("all previews leave money stock ledger and capacity unchanged",before==GameJson.Serialize(root.Session.Data));
                Trade("water",1,true);before=GameJson.Serialize(root.Session.Data);root.Trade(oldTrade);root.Upgrade(oldUpgrade);
                check("stale trade and upgrade quotes refused",before==GameJson.Serialize(root.Session.Data)&&!root.Cargo.Busy);
                using(var gate=new FileStream(root.Save.PathName+".lock",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){var bytes=File.ReadAllBytes(root.Save.PathName);root.Upgrade(root.Session.UpgradeQuote("hold"));check("failed upgrade charges nothing and enables no rack",before==GameJson.Serialize(root.Session.Data)&&!root.Fixtures.Find("CargoBerths/Berth2").gameObject.activeInHierarchy&&bytes.SequenceEqual(File.ReadAllBytes(root.Save.PathName)));}

                // Batch-vs-split transactions test the inventory edges and cost conservation,
                // without duplicating the pricing formula in the verifier.
                foreach(string port in Economy.PortNames.Keys)foreach(string good in Economy.AllGoods){
                    var d=GameSession.Initial();var paid=Enumerable.Range(1,100).Select(i=>(object)("PRICE-92-"+i)).ToList();d["credits"]=101000;d["paid"]=paid;d["economy"]=Economy.Initial(101000,paid);
                    var a=new GameSession(d,_=>true,new System.Random(0));
                    if(port!="haven"){a.SaveFlight(D.M("dock","","pos",D.A(0d,0d,0d),"yaw",0d,"pitch",0d));var p=GameSession.Ports[port];a.SaveFlight(D.M("dock",port,"pos",D.A(p[0],p[1],p[2]),"yaw",0d,"pitch",0d));}
                    var q=a.Quote(good,3,true);if(!D.B(q,"ok")){check("shortage inventory cannot be purchased "+port+"/"+good,port=="meadow"&&good=="parts");continue;}
                    var b=new GameSession(a.Data,_=>true,new System.Random(0));int balance=D.I(a.Data,"credits");a.Trade(q);for(int i=0;i<3;i++)b.Trade(b.Quote(good,1,true));
                    check("batch purchase equals split purchase "+port+"/"+good,D.I(a.Data,"credits")==D.I(b.Data,"credits")&&D.Equal(D.Map(a.EconomyData,"hold"),D.Map(b.EconomyData,"hold")));
                    a.Trade(a.Quote(good,3,false));b.Trade(b.Quote(good,1,false));b.Trade(b.Quote(good,2,false));
                    check("partial sales conserve cost and cannot mint credits "+port+"/"+good,D.I(a.Data,"credits")==D.I(b.Data,"credits")&&D.I(a.Data,"credits")<balance&&Economy.Basis(a.EconomyData)==0&&Economy.Basis(b.EconomyData)==0&&GameSession.Valid(a.Data)&&GameSession.Valid(b.Data));
                }

                Install();Trade("parts",10,true);Reach("meadow");var batch=root.Session.Quote("parts",10,false);var split=new GameSession(root.Session.Data,_=>true,new System.Random(0));int splitTotal=0;for(int i=0;i<10;i++){var q=split.Quote("parts",1,false);splitTotal+=D.I(q,"total");check("split greenhouse supply commits",split.Trade(q).Ok);}
                check("greenhouse bulk quote matches partial supply across demand boundary",D.I(batch,"total")==splitTotal);Trade("parts",10,false);
                check("only eight required parts consumed and surplus remains in stock",D.S(D.Map(root.Session.EconomyData,"frontier"),"phase")=="restoring"&&D.I(D.Map(D.Map(root.Session.EconomyData,"stocks"),"meadow"),"parts")==2&&D.Equal(D.Map(split.EconomyData,"stocks"),D.Map(root.Session.EconomyData,"stocks")));
                Reach("haven");check("supply restores greenhouse on next real arrival",D.S(D.Map(root.Session.EconomyData,"frontier"),"phase")=="recovered"&&D.I(D.Map(D.Map(root.Session.EconomyData,"stocks"),"meadow"),"food")>8&&!Greenhouse.Offer(root.Session.Data));
                Install();root.SelectOrder("greenhouse");root.Act("accept");check("booked order removes private supply premium",Greenhouse.Unreserved(root.Session.EconomyData)==0&&Economy.UnitPrice(root.Session.EconomyData,"meadow","parts",false)<Economy.UnitPrice(Economy.Initial(),"meadow","parts",false));

                Install();Trade("medicine",2,true);var med=D.Map(D.Map(root.Session.EconomyData,"hold"),"medicine");med["quality"]=60d;check("synthetic damaged stock remains valid",GameSession.Valid(root.Session.Data));
                var row=root.UI.MarketRow("medicine");int actual=D.I(root.Session.Quote("medicine",1,false),"total");
                check("market distinguishes damaged cargo actual selling price",row.Contains("60.0%")&&row.Contains("当前首件 "+actual+" CR"));
                var fresh=root.Session.Quote("medicine",2,true);check("new medicine preview explains mixed quality",root.UI.QuoteDetail(fresh).Contains("混装后品质 80.0%"));Trade("medicine",2,true);
                check("mixed cold cargo uses weighted quality",D.N(D.Map(D.Map(root.Session.EconomyData,"hold"),"medicine"),"quality")==80);
                File.WriteAllText(Path.Combine(directory,"commerce-coverage.txt"),"Synthetic only: physical 24/28/32U; all upgrade grades/equipment; inventory-edge batch/split equivalence across three stations; stale quotes/write locks; greenhouse supply and forecast arrivals; medicine quality display. No OS input or GPU render.");
            }finally{root.UI.ClosePanel();Set(root,"Session",original);Set(root,"Flight",flight);refresh();root.Cargo.Finish(original.Data);root.Mechanism.SetDocked(flight.Dock!="",true);root.Save.Persist(original.Data);Home();root.SimulatePresentation(.1f);}
        }
    }
}

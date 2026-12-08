using System;
using System.IO;
using System.Collections.Generic;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;

// Runs untouched production domain classes in the isolated export project.
// Only synthetic in-memory saves; never constructs SaveStore or GameRoot.
public static class UnityDomainOracle
{
    sealed class ControlledRandom:Random
    {
        public int Roll;public List<object> Draws=new List<object>();
        public override int Next(int max){Draws.Add(D.M("low",0,"high",max,"value",Roll));return Roll;}
        public override int Next(int min,int max){int v=min==14?18:min;Draws.Add(D.M("low",min,"high",max,"value",v));return v;}
    }
    sealed class Scenario
    {
        public string Name;public GameSession Session;public ControlledRandom Random;public List<object> Steps=new List<object>();public bool SaveOk=true;public int Saves;
        public Scenario(string name,int roll=0){Name=name;Random=new ControlledRandom{Roll=roll};Session=new GameSession(GameSession.Initial(),d=>{Saves++;return SaveOk;},Random);Record("initial",D.M(),true);}
        void Record(string op,Map args,bool ok,Map quote=null){if(!GameSession.Valid(Session.Data))throw new Exception("Invalid source state "+Name+" "+op);var r=D.M("op",op,"args",args,"ok",ok,"state",GameJson.Clone(Session.Data),"saves",Saves);if(quote!=null){quote=GameJson.Clone(quote);quote.Remove("message");r["quote"]=quote;}Steps.Add(r);}
        public void Act(string a){Record("act",D.M("action",a),Session.Act(a).Ok);}
        public void Select(string k){Record("select",D.M("key",k),Session.SelectOrder(k).Ok);}
        public void Choose(string k){Record("choose",D.M("key",k),Session.ChooseDestination(k).Ok);}
        public void Advance(double dt){Session.AdvanceVoyage(dt);Record("advance",D.M("delta",dt),true);}
        public void ReadOnly(bool v){Session.ReadOnly=v;Record("readonly",D.M("value",v),true);}
        public void Writer(bool v){SaveOk=v;Record("writer",D.M("value",v),true);}
        public void Flight(bool arriving){var d=Session.Data;string port=arriving?D.S(d,"destination"):Session.Dock;var p=GameSession.Ports[port];var f=D.M("dock",arriving?port:"","pos",D.A(p[0],p[1],p[2]),"yaw",0d,"pitch",0d);Record("flight",D.M("flight",f),Session.SaveFlight(f));}
        public void FreeDepart(){string target=D.S(Session.Data,"destination");var f=GameJson.Clone(D.Map(Session.Data,"flight"));f["dock"]="";Record("depart",D.M("flight",f,"destination",target),Session.DepartFree(f,target));}
        public void Trade(string good,int qty,bool buying){var q=Session.Quote(good,qty,buying);Record("trade",D.M("good",good,"qty",qty,"buying",buying),Session.Trade(q).Ok,q);}
        public void Upgrade(string key){var q=Session.UpgradeQuote(key);Record("upgrade",D.M("key",key),Session.Upgrade(q).Ok,q);}
        public void Stale(){var q=Session.Quote("water",1,true);Record("quote",D.M("good","water","qty",1,"buying",true),D.B(q,"ok"),q);Trade("food",1,true);Record("stale_trade",D.M("quote",q),Session.Trade(q).Ok);}
        public void Contract(){Act("accept");Act("load");Flight(false);Advance(1);Flight(true);Act("deliver");}
        public Map Finish(){return D.M("name",Name,"steps",Steps,"random",Random.Draws);}
    }
    public static void Run()
    {
        string cwd=Path.GetFullPath(Directory.GetCurrentDirectory()).Replace('\\','/');if(!cwd.EndsWith("/Starship-Unreal-Lab/Intermediate/UnityReadOnlyExport",StringComparison.Ordinal))throw new Exception("Isolated project only");
        string output=Path.GetFullPath("../../SourceData/domain-unity-oracle.json");if(File.Exists(output))throw new Exception("Preserve existing oracle");var cases=new List<object>();
        foreach(string order in new[]{"relief","bulk","greenhouse"}){var c=new Scenario("contract-"+order);c.Select(order);c.Contract();c.Act("deliver");c.Act("next");cases.Add(c.Finish());}
        foreach(int roll in new[]{80,81,83}){var c=new Scenario("medical-"+roll,roll);c.Select("medical");c.Act("accept");c.Act("load");c.Flight(false);c.Advance(20);c.Advance(25);if(roll!=83){c.Act("backup");c.Act("diagnose");if(roll==80)c.Act("restart_fan");else{c.Act("isolate");c.Act("replace");c.Act("spare");c.Act("replace");c.Act("retest");}}c.Advance(100);c.Flight(true);c.Act("deliver");cases.Add(c.Finish());}
        var market=new Scenario("commerce-upgrades");for(int i=0;i<8;i++){market.Contract();market.Act("next");}
        foreach(string key in new[]{"hold","insulation","reliability"}){market.Upgrade(key);market.Upgrade(key);market.Upgrade(key);}
        market.Trade("water",6,true);market.Trade("medicine",2,true);market.Trade("ore",33,true);market.Stale();market.FreeDepart();market.Advance(40);market.Flight(true);market.Trade("water",3,false);market.Trade("water",3,false);market.Trade("medicine",2,false);market.Trade("water",1,false);cases.Add(market.Finish());
        var atomic=new Scenario("transaction-guards");atomic.Writer(false);atomic.Act("accept");atomic.Writer(true);atomic.Act("accept");atomic.ReadOnly(true);atomic.Act("load");atomic.ReadOnly(false);atomic.Act("load");atomic.Flight(false);atomic.Flight(true);atomic.Act("deliver");atomic.Act("deliver");atomic.Act("next");atomic.Stale();atomic.Writer(false);atomic.Trade("water",1,true);atomic.Upgrade("hold");atomic.Choose("meadow");atomic.Writer(true);atomic.Choose("meadow");cases.Add(atomic.Finish());
        var green=new Scenario("greenhouse-market");green.Select("greenhouse");green.Contract();green.Act("next");green.FreeDepart();green.Flight(true);green.Act("next");green.Select("greenhouse");cases.Add(green.Finish());
        File.WriteAllText(output,GameJson.Serialize(D.M("task","MAIN-131-P3","cases",cases,"savesAreSynthetic",true,"saveFilesAccessed",false)));
        UnityEngine.Debug.Log("WAYFARER_DOMAIN_ORACLE_OK cases="+cases.Count);
    }
}

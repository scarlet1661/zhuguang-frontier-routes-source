using System;
using System.Collections.Generic;
using Map = System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.Game
{
    public sealed class GameSession
    {
        public Map Data {get;private set;}
        public event Action Changed;
        public event Action<string> Notice;
        readonly Func<Map,bool> persist;readonly Random random;
        public bool ReadOnly {get;set;}
        public static readonly string[] Stages={"available","loading","checks","fault","ready","rendezvous","handover","delivered","settled"};
        public static readonly Dictionary<string,double[]> Ports=new Dictionary<string,double[]>{{"haven",new[]{0d,0,0}},{"relay",new[]{0d,0,-6000}},{"meadow",new[]{-4800d,0,-3000}}};
        public static Map Initial()=>D.M("serial",1,"stage","available","loaded",0,"secured",false,"life",false,"power",false,"spare_issued",false,"spare",false,"fault_step",0,"credits",0,"paid",D.A(),"journal",D.A(),"receipt",D.M(),"transport",true,"destination","relay","flight",D.M("dock","haven","pos",D.A(0d,0d,0d),"yaw",0d,"pitch",0d),"order_key","relief","economy",Economy.Initial(),"voyage",ColdChain.Initial());
        public GameSession(Map initial,Func<Map,bool> persist,Random random)
        {
            if(!Valid(initial))throw new ArgumentException("Invalid game state");Data=GameJson.Clone(initial);this.persist=persist??throw new ArgumentNullException(nameof(persist));this.random=random??new Random();
            if(!D.B(Voyage,"legacy")&&!ColdChain.Broken(Data)&&Dock!=""&&D.In(Stage,"checks","ready"))PrepareDeparture(Data);
        }
        public string Stage=>D.S(Data,"stage");public string Dock=>D.S(D.Map(Data,"flight"),"dock");
        public Map Voyage=>D.Map(Data,"voyage");public Map EconomyData=>D.Map(Data,"economy");public Map Order=>D.Map(Economy.Orders,D.S(Data,"order_key"));
        public string ContractId=>"BR-"+D.I(Data,"serial").ToString("D3");public int BatchCount=>D.List(Order,"batches").Count;
        public bool FreeFlight=>D.In(Stage,"available","settled")&&!D.B(Voyage,"legacy");
        public bool Arrived=>!D.B(Data,"transport")||Dock==D.S(Data,"destination");
        Map Fresh(){var n=Initial();n["serial"]=D.I(Data,"serial")+1;var copy=GameJson.Clone(Data);foreach(string k in new[]{"credits","economy","paid","journal","receipt","flight"})n[k]=copy[k];D.Map(n,"voyage")["previous_event"]=Voyage["event"];n["destination"]=Economy.Other(Dock);return n;}
        void ResetVoyage(Map n,string prev){var v=ColdChain.Initial();n["voyage"]=v;v["previous_event"]=prev;v["plan"]=ColdChain.UpgradedPlan(random.Next(100),prev,Economy.Level(D.Map(n,"economy"),"reliability"));v["trigger_at"]=(double)random.Next(14,23);v["prepared"]=ColdChain.HasCargo(n);n["spare"]=false;n["spare_issued"]=false;}
        public static void PrepareDeparture(Map n){foreach(string k in new[]{"secured","life","power"})n[k]=true;if(ColdChain.HasCargo(n))D.Map(n,"voyage")["prepared"]=true;n["stage"]="rendezvous";}
        public const string ReadOnlyMessage="存档已保护，当前只能查看，操作未生效。";
        ActionResult Commit(Map n,string message){D.Journal(n,message);if(ReadOnly)return new ActionResult(false,ReadOnlyMessage);if(!Valid(n)||!persist(n))return new ActionResult(false,"保存失败，本次操作未生效。");Data=n;Changed?.Invoke();return new ActionResult(true,message);}
        public bool SaveFlight(Map flight)
        {
            var n=GameJson.Clone(Data);n["flight"]=GameJson.Clone(flight);string dock=D.S(flight,"dock");
            if(Dock==""&&dock!=""&&Ports.ContainsKey(dock))Economy.AdvanceMarket(D.Map(n,"economy"),dock);
            if(dock!=""&&!D.B(D.Map(n,"voyage"),"legacy")){D.Map(n,"voyage")["temperature"]=4d;D.Map(n,"voyage")["backup_on"]=false;}
            if(ReadOnly||!Valid(n)||!persist(n))return false;Data=n;Changed?.Invoke();return true;
        }
        public bool Flush()=>!ReadOnly&&Valid(Data)&&persist(GameJson.Clone(Data));
        public void AdvanceVoyage(double delta){if(ReadOnly||!ColdChain.Active(Data)||delta<=0)return;foreach(string note in ColdChain.Advance(Data,delta)){D.Journal(Data,note);Notice?.Invoke(note);}Changed?.Invoke();}
        public ActionResult ChooseDestination(string id)
        {
            if(ReadOnly||!FreeFlight||Dock==""||!Ports.ContainsKey(id)||id==Dock)return new ActionResult(false,"停靠后选择航线。");var n=Stage=="settled"?Fresh():GameJson.Clone(Data);if(D.S(n,"order_key")=="greenhouse"&&id!="meadow")n["order_key"]="relief";n["destination"]=id;return Commit(n,"航线："+Economy.PortNames[id]);
        }
        public ActionResult SelectOrder(string key)
        {
            if(ReadOnly||Stage!="available"||Dock==""||!Economy.Orders.ContainsKey(key))return new ActionResult(false,"停靠且没有进行中的委托时才能换单。");
            if(key=="greenhouse"&&!Greenhouse.Offer(Data))return new ActionResult(false,"温室补给已安排。");var n=GameJson.Clone(Data);n["order_key"]=key;if(key=="greenhouse")n["destination"]="meadow";return Commit(n,"已选择「"+D.S(D.Map(Economy.Orders,key),"name")+"」。");
        }
        public bool DepartFree(Map flight,string destination)
        {
            if(ReadOnly||!FreeFlight||Dock==""||!Ports.ContainsKey(destination)||destination==Dock||D.S(flight,"dock")!="")return false;
            var n=Stage=="settled"?Fresh():GameJson.Clone(Data);string prev=D.N(Voyage,"elapsed")>0||Stage=="settled"?D.S(Voyage,"event"):D.S(Voyage,"previous_event");if(D.S(n,"order_key")=="greenhouse")n["order_key"]="relief";ResetVoyage(n,prev);n["destination"]=destination;n["flight"]=GameJson.Clone(flight);foreach(string k in new[]{"secured","life","power"})n[k]=true;return Commit(n,"自由航次：前往"+Economy.PortNames[destination]).Ok;
        }
        public Map Quote(string good,int qty,bool buying)=>ReadOnly?D.Error("存档已保护。"):Economy.Quote(Data,good,qty,buying);
        public Map UpgradeQuote(string key)=>ReadOnly?D.Error("存档已保护。"):Economy.UpgradeQuote(Data,key);
        public ActionResult Trade(Map q)
        {
            try{if(ReadOnly)return new ActionResult(false,ReadOnlyMessage);if(!D.B(q,"ok"))return new ActionResult(false,"请先获取报价。");var current=Quote(D.S(q,"good"),D.I(q,"qty"),D.B(q,"buying"));if(!D.B(current,"ok"))return new ActionResult(false,D.S(current,"message"));foreach(string k in new[]{"revision","port","total","cost","profit"})if(!D.Equal(current[k],q[k]))return new ActionResult(false,"报价已变化，请重新预览。");var n=GameJson.Clone(Data);Economy.ApplyTrade(n,current);if(ColdChain.HasCargo(n)&&Dock!="")D.Map(n,"voyage")["prepared"]=true;return Commit(n,(D.B(current,"buying")?"买入":"卖出")+D.I(current,"qty")+" U "+Economy.Names[D.S(current,"good")]+" · "+D.I(current,"total")+" CR");}catch(InvalidCastException){return new ActionResult(false,"无效报价。");}catch(KeyNotFoundException){return new ActionResult(false,"无效报价。");}
        }
        public ActionResult Upgrade(Map q)
        {
            try{if(ReadOnly)return new ActionResult(false,ReadOnlyMessage);if(!D.B(q,"ok"))return new ActionResult(false,"请先预览改装。");var c=UpgradeQuote(D.S(q,"key"));if(!D.B(c,"ok"))return new ActionResult(false,D.S(c,"message"));foreach(string k in new[]{"level","price","port","revision"})if(!D.Equal(c[k],q[k]))return new ActionResult(false,"改装报价已变化。");var n=GameJson.Clone(Data);n["credits"]=D.I(n,"credits")-D.I(c,"price");D.List(D.Map(n,"economy"),"ledger").Add(D.M("kind","upgrade","key",c["key"],"level",c["level"],"delta",-D.I(c,"price"),"port",c["port"]));return Commit(n,D.S(D.Map(Economy.Upgrades,D.S(c,"key")),"name")+" Mk."+D.I(c,"level")+" 已安装。");}catch{return new ActionResult(false,"改装未生效。");}
        }
        public bool Allowed(string action)
        {
            if(ReadOnly)return false;if(action=="replace"&&Stage=="available"&&D.I(Data,"credits")<120)return false;if(ColdChain.Allowed(Data,action))return true;
            switch(action){
                case "accept":return (D.S(Data,"order_key")!="greenhouse"||Greenhouse.Offer(Data))&&Stage=="available"&&Dock!=""&&Economy.Units(EconomyData)+BatchCount*4<=Economy.Capacity(EconomyData);
                case "load":return Stage=="loading"&&D.I(Data,"loaded")<BatchCount;
                case "secure":return Stage=="checks"&&!D.B(Data,"secured");case "life":return Stage=="checks"&&!D.B(Data,"life");case "power":return Stage=="checks"&&!D.B(Data,"power");
                case "spare":return (D.In(Stage,"loading","checks","fault","ready","rendezvous")||(Stage=="available"&&Dock==""))&&!D.B(Data,"spare_issued");
                case "test":return Stage=="checks"&&D.B(Data,"secured")&&D.B(Data,"life")&&D.B(Data,"power")&&(!ColdChain.HasCargo(Data)||D.B(Voyage,"prepared"));
                case "diagnose":return Stage=="fault"&&D.I(Data,"fault_step")==0;case "isolate":return Stage=="fault"&&D.I(Data,"fault_step")==1;case "replace":return Stage=="fault"&&D.I(Data,"fault_step")==2&&D.B(Data,"spare");case "retest":return Stage=="fault"&&D.I(Data,"fault_step")==3;
                case "release":return Stage=="ready";case "deliver":return D.In(Stage,"rendezvous","handover","delivered")&&Dock!=""&&Arrived&&!D.List(Data,"paid").Contains(ContractId);
                case "dispatch":return Stage=="rendezvous"&&Arrived;case "handover":return Stage=="handover"&&Arrived;case "settle":return Stage=="delivered"&&!D.List(Data,"paid").Contains(ContractId);case "next":return Stage=="settled";
            }return false;
        }
        public ActionResult Act(string action)
        {
            if(ReadOnly)return new ActionResult(false,ReadOnlyMessage);if(!Allowed(action))return new ActionResult(false,"当前条件不满足。");var n=GameJson.Clone(Data);string message="";
            if(ColdChain.Allowed(Data,action)){message=ColdChain.Act(n,action);if(action=="replace"&&Stage=="available"){n["credits"]=D.I(n,"credits")-120;D.List(D.Map(n,"economy"),"ledger").Add(D.M("kind","maintenance","part","coolant_pump","delta",-120));}return Commit(n,message);}
            switch(action){
                case "accept":n["stage"]="loading";if(!D.B(Voyage,"legacy"))ResetVoyage(n,D.N(Voyage,"elapsed")>0?D.S(Voyage,"event"):D.S(Voyage,"previous_event"));n["destination"]=Economy.Destination(n);if(D.S(n,"order_key")=="greenhouse"){n["destination"]="meadow";D.Map(D.Map(n,"economy"),"frontier")["booked"]=ContractId;D.List(D.Map(n,"economy"),"ledger").Add(D.M("kind","greenhouse_accept","delta",0,"id",ContractId));}message="委托已接取，可一键装货。";break;
                case "load":n["loaded"]=BatchCount;if(D.B(Voyage,"legacy"))n["stage"]="checks";else PrepareDeparture(n);message="货物已装载并固定。";break;
                case "secure":case "life":case "power":n[action=="secure"?"secured":action]=true;message="检查通过。";break;
                case "spare":n["spare_issued"]=true;n["spare"]=true;message="泵芯已领取，实际使用时计费。";break;
                case "test":n["stage"]=D.B(Voyage,"legacy")?"fault":"ready";message="自检完成。";break;
                case "diagnose":n["fault_step"]=1;message="冷却泵异常，请隔离回路。";break;
                case "isolate":n["fault_step"]=2;message="回路已隔离。";break;
                case "replace":n["spare"]=false;n["fault_step"]=3;message="泵芯已更换。";break;
                case "retest":n["stage"]="ready";message="复测通过。";break;
                case "release":n["stage"]="rendezvous";message="可以出发。";break;
                case "dispatch":n["stage"]="handover";message="接收方已就绪。";break;
                case "handover":n["stage"]="delivered";message="委托货物已交付。";break;
                case "settle":case "deliver":n["stage"]="settled";Economy.Settle(n,ContractId);n["receipt"]=Economy.Invoice(n);D.Map(n,"receipt")["id"]=ContractId;message="交付完成 · +"+D.I(D.Map(n,"receipt"),"net")+" CR";break;
                case "next":n=Fresh();message="本站订单已刷新。";break;
            }return Commit(n,message);
        }
        public static bool Valid(Map d)
        {
            try{
                foreach(string k in Initial().Keys)if(!d.ContainsKey(k))return false;
                if(!(d["order_key"] is string)||!Economy.Orders.ContainsKey(D.S(d,"order_key"))||!ColdChain.Valid(d)||!(d["stage"] is string)||!D.In(D.S(d,"stage"),Stages))return false;
                string stage=D.S(d,"stage"),dest=D.S(d,"destination");var f=D.Map(d,"flight");var v=D.Map(d,"voyage");if(!(d["transport"] is bool)||!Ports.ContainsKey(dest)||!D.Has(f,"dock","pos","yaw","pitch"))return false;
                string dock=D.S(f,"dock");if(dock!=""&&!Ports.ContainsKey(dock))return false;var pos=D.List(f,"pos");if(pos.Count!=3)return false;foreach(object val in new[]{pos[0],pos[1],pos[2],f["yaw"],f["pitch"]})if(!D.Number(val)||Math.Abs(D.N(val))>25000)return false;
                if(Math.Abs(D.N(f,"pitch"))>.81)return false;if(dock!=""){double ds=0;for(int i=0;i<3;i++)ds+=Math.Pow(D.N(pos[i])-Ports[dock][i],2);if(ds>.01)return false;}
                if(D.B(d,"transport")&&D.In(stage,"handover","delivered","settled")&&dock!=dest)return false;
                foreach(string k in new[]{"serial","loaded","fault_step","credits"})if(!Economy.Integer(d[k]))return false;
                int batches=D.List(D.Map(Economy.Orders,D.S(d,"order_key")),"batches").Count;if(D.I(d,"serial")<1||D.I(d,"loaded")<0||D.I(d,"loaded")>batches||D.I(d,"fault_step")<0||D.I(d,"fault_step")>3||D.I(d,"credits")<0)return false;
                foreach(string k in new[]{"secured","life","power","spare_issued","spare"})if(!(d[k] is bool))return false;
                var paid=D.List(d,"paid");var unique=new HashSet<string>();foreach(object p in paid)if(!(p is string)||!unique.Add((string)p))return false;foreach(object j in D.List(d,"journal"))if(!(j is string))return false;
                if(!(d["receipt"] is Map)||!Economy.Valid(d))return false;string id="BR-"+D.I(d,"serial").ToString("D3");
                if(D.S(d,"order_key")=="greenhouse"&&stage!="available"&&(!D.Map(d,"economy").ContainsKey("frontier")||D.S(D.Map(D.Map(d,"economy"),"frontier"),"booked")!=id||dest!="meadow"||D.B(v,"legacy")))return false;
                if(stage=="settled"){if(!paid.Contains(id)||D.S(D.Map(d,"receipt"),"id")!=id)return false;foreach(var item in Economy.Invoice(d))if(!D.Equal(D.Get(D.Map(d,"receipt"),item.Key),item.Value))return false;}else if(paid.Contains(id))return false;
                if(D.In(stage,"checks","fault","ready","rendezvous","handover","delivered","settled")&&D.I(d,"loaded")!=batches)return false;
                if(D.In(stage,"fault","ready","rendezvous","handover","delivered","settled")&&!(D.B(d,"secured")&&D.B(d,"life")&&D.B(d,"power")))return false;
                if(D.B(v,"legacy")&&D.In(stage,"ready","rendezvous","handover","delivered","settled")&&D.I(d,"fault_step")!=3)return false;
                if(!D.B(v,"legacy")){if(stage=="fault"||D.I(d,"fault_step")!=0)return false;if(D.In(stage,"ready","rendezvous","handover")&&ColdChain.HasCargo(d)&&!D.B(v,"prepared"))return false;if(D.I(v,"parts")==120&&(!D.B(d,"spare_issued")||D.B(d,"spare")))return false;}
                if(D.B(d,"spare")&&!D.B(d,"spare_issued"))return false;if(D.I(d,"fault_step")==3&&(!D.B(d,"spare_issued")||D.B(d,"spare")))return false;return true;
            }catch{return false;}
        }
    }
}

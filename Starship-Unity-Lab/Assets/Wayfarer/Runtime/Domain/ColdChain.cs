using System;
using System.Collections.Generic;
using Map = System.Collections.Generic.Dictionary<string, object>;
namespace Wayfarer.Game
{
    // Same game-time thermal model as cold_chain.gd. Never consult wall time.
    public static class ColdChain
    {
        public static Map Initial(bool legacy=false) => D.M("legacy",legacy,"plan","none","previous_event","none","trigger_at",18.0,"elapsed",0.0,"event","none","resolved",false,"step",0,"prepared",false,"temperature",4.0,"quality",100.0,"backup_left",90.0,"backup_on",false,"parts",0,"warned",false);
        public static string UpgradedPlan(int roll,string previous,int grade) => previous!="none"||roll<100-new[]{40,25,10}[grade]?"none":roll%2==0?"fan":"pump";
        public static double FaultRate(Map d)=>new[]{.18,.12,.08}[Economy.Level(D.Map(d,"economy"),"insulation")];
        public static bool HasContract(Map d)=>D.S(d,"order_key")=="medical"&&D.I(d,"loaded")>0&&!D.In(D.S(d,"stage"),"available","delivered","settled");
        public static bool HasCargo(Map d)=>!D.B(D.Map(d,"voyage"),"legacy")&&(HasContract(d)||D.I(D.Map(D.Map(D.Map(d,"economy"),"hold"),"medicine"),"units")>0);
        public static bool Broken(Map d){var v=D.Map(d,"voyage");return !D.B(v,"legacy")&&D.S(v,"event")!="none"&&!D.B(v,"resolved");}
        public static bool Active(Map d)=>HasCargo(d)&&D.In(D.S(d,"stage"),"available","rendezvous")&&D.S(D.Map(d,"flight"),"dock")=="";
        public static bool Valid(Map d)
        {
            try{
                var v=D.Map(d,"voyage");foreach(string key in Initial().Keys)if(!v.ContainsKey(key))return false;
                foreach(string k in new[]{"legacy","resolved","prepared","backup_on","warned"})if(!(v[k] is bool))return false;
                foreach(string k in new[]{"plan","previous_event","event"})if(!(v[k] is string)||!D.In(D.S(v,k),"none","fan","pump"))return false;
                string[] ks={"trigger_at","elapsed","temperature","quality","backup_left","step"};double[] lo={1,0,2,0,0,0},hi={120,10000000,22,100,90,3};
                for(int i=0;i<ks.Length;i++)if(!D.Number(v[ks[i]])||D.N(v,ks[i])<lo[i]||D.N(v,ks[i])>hi[i])return false;
                if(!Economy.Integer(v["step"])||!Economy.Integer(v["parts"])||(D.I(v,"parts")!=0&&D.I(v,"parts")!=120))return false;
                string ev=D.S(v,"event");int step=D.I(v,"step"),parts=D.I(v,"parts");
                if(ev=="none"&&(D.B(v,"resolved")||step!=0||parts!=0))return false;
                if(ev!="none"&&(ev!=D.S(v,"plan")||D.N(v,"elapsed")<D.N(v,"trigger_at")))return false;
                if(D.B(v,"legacy")&&(ev!="none"||D.N(v,"elapsed")!=0))return false;
                if(ev=="fan"&&(step>1||parts!=0))return false;
                if(ev=="pump"&&((step==3)!=(parts==120)))return false;
                if(D.B(v,"resolved")&&((ev=="pump"&&step!=3)||(ev=="fan"&&step!=1)))return false;
                return !D.B(v,"backup_on")||D.N(v,"backup_left")>0;
            }catch{return false;}
        }
        public static List<string> Advance(Map d,double delta)
        {
            var notes=new List<string>();if(!Active(d)||delta<=0||double.IsNaN(delta)||double.IsInfinity(delta))return notes;
            var v=D.Map(d,"voyage");v["elapsed"]=Math.Min(10000000,D.N(v,"elapsed")+delta);
            if(D.S(v,"event")=="none"&&D.S(v,"plan")!="none"&&D.N(v,"elapsed")>=D.N(v,"trigger_at")){v["event"]=v["plan"];notes.Add("冷链警报："+(D.S(v,"event")=="fan"?"风机停转":"冷却泵异常")+"。可离席维修，巡航继续。");}
            bool emergency=D.B(v,"backup_on")&&D.N(v,"backup_left")>0;
            if(emergency){v["backup_left"]=Math.Max(0,D.N(v,"backup_left")-delta);if(D.N(v,"backup_left")<=0){v["backup_on"]=false;notes.Add("应急保冷已耗尽。");}}
            double target=emergency?6:Broken(d)?22:4,rate=emergency?.6:Broken(d)?FaultRate(d):.4;
            v["temperature"]=D.Move(D.N(v,"temperature"),target,rate*delta);
            double damage=Math.Max(0,D.N(v,"temperature")-8)*.08*delta;
            if(HasContract(d))v["quality"]=Math.Max(0,D.N(v,"quality")-damage);
            var med=D.Map(D.Map(D.Map(d,"economy"),"hold"),"medicine");if(D.I(med,"units")>0)med["quality"]=Math.Max(0,D.N(med,"quality")-damage);
            if(D.N(v,"temperature")>8&&!D.B(v,"warned")){v["warned"]=true;notes.Add("柜温超过 8°C，货物品质开始下降。");}return notes;
        }
        public static bool Allowed(Map d,string action)
        {
            var v=D.Map(d,"voyage");if(D.B(v,"legacy"))return false;bool journey=D.In(D.S(d,"stage"),"available","rendezvous");int step=D.I(v,"step");
            switch(action){
                case "cold_prepare":return D.In(D.S(d,"stage"),"loading","checks")&&HasCargo(d)&&!D.B(v,"prepared");
                case "backup":return Active(d)&&(Broken(d)||D.N(v,"temperature")>8)&&!D.B(v,"backup_on")&&D.N(v,"backup_left")>0;
                case "diagnose":return journey&&Broken(d)&&step==0;
                case "restart_fan":return journey&&Broken(d)&&D.S(v,"event")=="fan"&&step==1;
                case "isolate":return journey&&Broken(d)&&D.S(v,"event")=="pump"&&step==1;
                case "replace":return journey&&Broken(d)&&D.S(v,"event")=="pump"&&step==2&&D.B(d,"spare");
                case "retest":return journey&&Broken(d)&&D.S(v,"event")=="pump"&&step==3;
            }return false;
        }
        public static string Act(Map d,string action)
        {
            var v=D.Map(d,"voyage");switch(action){
                case "cold_prepare":v["prepared"]=true;return "冷藏已就绪。";
                case "backup":v["backup_on"]=true;return "应急保冷已开启。";
                case "diagnose":v["step"]=1;return D.S(v,"event")=="fan"?"风机保护开关跳脱，可直接复位。":"泵芯卡滞，请先隔离回路。";
                case "restart_fan":v["resolved"]=true;v["backup_on"]=false;return "风机恢复，货物开始降温。";
                case "isolate":v["step"]=2;return "回路已隔离，可更换泵芯。";
                case "replace":v["step"]=3;v["parts"]=120;d["spare"]=false;return "泵芯已更换，回工程终端复测。";
                case "retest":v["resolved"]=true;v["backup_on"]=false;return "主冷却恢复，货物开始降温。";
            }return "";
        }
        public static string Status(Map d){var v=D.Map(d,"voyage");return !HasCargo(d)?"常温货运":D.S(D.Map(d,"flight"),"dock")!=""?"站点供冷":D.B(v,"backup_on")?"应急保冷":Broken(d)?(D.S(v,"event")=="fan"?"风机停转":"冷却泵异常"):"主冷却正常";}
    }
}

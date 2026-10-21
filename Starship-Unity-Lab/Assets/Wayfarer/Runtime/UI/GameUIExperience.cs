using System;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.UI
{
    // Read-only views over existing rules. No prices, inventory or objectives are saved here.
    public sealed partial class GameUI
    {
        public static Rect ObjectiveBounds=>new Rect(24,132,340,122);
        public Rect CoolingBounds=>new Rect(24,game.Player.External||game.Player.Seated?132:266,340,110);
        public string ObjectiveStation()
        {
            var s=game.Session;
            if(s.Allowed("deliver")||game.Cargo.Busy)return "bridge";
            bool fault=ColdChain.Active(s.Data)&&ColdChain.Broken(s.Data)||s.Stage=="fault";
            if(fault){
                int step=D.I(s.Stage=="fault"?s.Data:s.Voyage,s.Stage=="fault"?"fault_step":"step");
                if(step==2)return D.B(s.Data,"spare")?"pump":"equipment";
                return "engineering";
            }
            if(s.Stage=="checks"){
                if(!D.B(s.Data,"secured")||ColdChain.HasCargo(s.Data)&&!D.B(s.Voyage,"prepared"))return "cargo";
                if(!D.B(s.Data,"life"))return "life";
                if(!D.B(s.Data,"power"))return "engineering";
            }
            return "bridge";
        }
        public string ObjectiveText()
        {
            var s=game.Session;
            if(s.ReadOnly)return "存档受保护 · 只读查看";
            if(game.Cargo.Busy)return game.Cargo.Status;
            if(s.Allowed("deliver"))return "已到站 · V 一键卸货结算";
            if(ColdChain.Active(s.Data)&&ColdChain.Broken(s.Data)||s.Stage=="fault")return RepairHint();
            if(s.Stage=="loading")return "V 一键装货，装齐即可启程";
            if(s.Stage=="checks")return ObjectiveStation()=="bridge"?"V 启动自检":"前往"+StationName(ObjectiveStation())+"完成旧版检查";
            if(s.Stage=="ready")return "V 签发航行许可";
            if(game.Flight.Dock=="")return (game.Flight.Cruise||game.Flight.Docking?"前往":"C 继续前往")+Economy.PortNames[game.Flight.Destination];
            if(s.Stage=="rendezvous")return "货物就绪 · C 前往目的地";
            return s.Stage=="settled"?"已结算 · V 选新单或买卖货物":"V 选航线、接委托或买卖货物";
        }
        public string ObjectiveLocation()
        {
            string station=ObjectiveStation();if(station=="bridge")return "驾驶界面可办理";
            return StationName(station)+" · "+Vector3.Distance(game.Player.transform.position,GameRoot.Stations[station]).ToString("F0")+" m";
        }
        public int ExpectedIncome()
        {
            var s=game.Session;var e=s.EconomyData;
            int contract=D.In(s.Stage,"available","settled")?0:D.I(Economy.Invoice(s.Data),"net");
            int maintenance=s.Stage=="available"&&game.Flight.Dock==""?D.I(s.Voyage,"parts"):0;
            return contract+Economy.Goods(e).Sum(g=>Economy.ProjectedSaleTotal(s.Data,game.Flight.Destination,g))-Economy.Basis(e)-maintenance;
        }
        public double CoolingQuality()
        {
            var s=game.Session;var med=D.Map(D.Map(s.EconomyData,"hold"),"medicine");
            return Math.Min(ColdChain.HasContract(s.Data)?D.N(s.Voyage,"quality"):100,D.I(med,"units")>0?D.N(med,"quality"):100);
        }
        public string CoolingText()
        {
            var s=game.Session;
            return D.N(s.Voyage,"temperature").ToString("F1")+"°C / 2–8°C · 品质 "+CoolingQuality().ToString("F1")+"%\n"+(ColdChain.Broken(s.Data)?"可离席维修 · 货舱可应急保冷":"冷却运行中");
        }
        public string CoolingDecision()
        {
            var s=game.Session;var v=s.Voyage;
            if(!ColdChain.Active(s.Data)||!ColdChain.Broken(s.Data)&&D.N(v,"temperature")<=8)return "";
            string thermal=D.B(v,"backup_on")?"应急保冷剩余 "+Math.Ceiling(D.N(v,"backup_left"))+" 秒":
                !ColdChain.Broken(s.Data)?"冷却恢复中 · 超过 8°C 仍会折价":
                D.N(v,"temperature")<8?"约 "+Math.Ceiling((8-D.N(v,"temperature"))/ColdChain.FaultRate(s.Data))+" 秒后开始货损":"已超过安全柜温";
            string repair=!ColdChain.Broken(s.Data)?"无需再换件":D.S(v,"event")=="fan"?"风机复位免费":
                D.I(v,"parts")>0?"泵芯已计费，复测免费":s.Stage=="available"&&D.I(s.Data,"credits")<120?"余额不足换泵，可先保冷进港":
                "换泵 120 CR · "+(s.Stage=="available"?"立即支付":"交付时扣除");
            return thermal+"\n"+repair+"；到站自动供冷，已损品质不恢复。";
        }
        public string ManifestText()
        {
            var s=game.Session;var e=s.EconomyData;int physical=Enumerable.Range(0,5).Sum(i=>game.Cargo.SeatedUnits(i));
            var lines=new List<string>{"在位 "+physical+" / "+Economy.Capacity(e)+" U · 委托预留 "+Economy.Reserved(s.Data)+" U"};
            if(Economy.Reserved(s.Data)>0)lines.Add(D.S(s.Order,"name")+" · 委托 "+Economy.Reserved(s.Data)+" U");
            foreach(string g in Economy.Goods(e)){var held=D.Map(D.Map(e,"hold"),g);if(D.I(held,"units")>0)lines.Add(Economy.Names[g]+" "+D.I(held,"units")+" U · 成本 "+D.I(held,"cost")+" CR");}
            lines.Add("S-1 · 1 U / 0.54×0.50×0.50 m\nL-4 · 4 U / 1.115×1.035×0.50 m");
            lines.Add(string.Join(" · ",Enumerable.Range(0,5).Where(i=>i!=2||Economy.Level(e,"hold")>=1).Where(i=>i!=4||Economy.Level(e,"hold")>=2).Select(i=>"货位 "+(i+1)+"："+game.Cargo.SeatedUnits(i)+" / "+CargoStandard.BayCapacity[i])));
            return string.Join("\n",lines);
        }
        public string ReceiptText()
        {
            var s=game.Session;var bill=D.Map(s.Data,"receipt");bool paid=bill.Count>0&&D.In(s.Stage,"available","settled");
            if(!paid){if(s.FreeFlight)return "暂无结算单";bill=Economy.Invoice(s.Data);}
            return (paid?"已结算 · "+D.S(bill,"id"):"本单预计结算")+
                "\n报酬 +"+D.I(bill,"gross")+" · 服务费 −"+D.I(bill,"service")+
                "\n泵芯 −"+D.I(bill,"parts")+" · 货损 −"+D.I(bill,"loss")+" · 品质 "+D.I(bill,"quality")+"%"+
                "\n净收入 "+D.I(bill,"net")+" CR · 自营货物另行出售";
        }
        public string LedgerText()
        {
            var e=game.Session.EconomyData;var entries=D.List(e,"ledger").Cast<Map>().ToList();
            int freight=entries.Where(x=>D.S(x,"kind")=="contract").Sum(x=>D.I(x,"delta"));
            int profit=entries.Where(x=>D.S(x,"kind")=="sell").Sum(x=>D.I(x,"profit"));
            int upkeep=-entries.Where(x=>D.S(x,"kind")=="maintenance").Sum(x=>D.I(x,"delta"));
            int investment=-entries.Where(x=>D.S(x,"kind")=="upgrade").Sum(x=>D.I(x,"delta"));
            var lines=new List<string>{"运输净收入 "+freight+" · 已实现贸易利润 "+profit+" CR","维护支出 "+upkeep+" · 改装投入 "+investment+" CR","在船成本 "+Economy.Basis(e)+" CR · 尚未兑现"};
            foreach(var item in entries.AsEnumerable().Reverse().Take(20)){
                string kind=D.S(item,"kind");
                if(kind=="buy"||kind=="sell")lines.Add(Economy.PortNames[D.S(item,"port")]+" · "+(kind=="buy"?"买入 ":"卖出 ")+Economy.Names[D.S(item,"good")]+" "+D.I(item,"qty")+" U · "+D.I(item,"delta")+" CR"+(kind=="sell"?" · 利润 "+D.I(item,"profit"):""));
                else if(kind=="contract")lines.Add(D.S(item,"id")+" · 运输 +"+D.I(item,"delta")+" CR");
                else if(kind=="upgrade")lines.Add(D.S(D.Map(Economy.Upgrades,D.S(item,"key")),"name")+" Mk."+D.I(item,"level")+" · "+D.I(item,"delta")+" CR");
                else if(kind=="maintenance")lines.Add("换泵维护 · "+D.I(item,"delta")+" CR");
                else if(kind=="market_tick")lines.Add("抵达 "+Economy.PortNames[D.S(item,"port")]+" · 行情更新");
            }
            return string.Join("\n",lines);
        }
        void CargoAndLedger(){Label("货物清单",heading);Label(ManifestText(),small);GUILayout.Space(12);Label(ReceiptText());GUILayout.Space(12);Label("经营账目",heading);Label(LedgerText(),small);}
        public string MarketRow(string g)
        {
            var e=game.Session.EconomyData;string port=game.Flight.MarketPort;var held=D.Map(D.Map(e,"hold"),g);
            string row=Economy.Names[g]+" · 买/卖参考 "+Economy.UnitPrice(e,port,g,true)+"/"+Economy.UnitPrice(e,port,g,false)+" CR · 库存 "+D.I(D.Map(D.Map(e,"stocks"),port),g)+" / "+Economy.Availability(e,port,g)+" · 持货 "+D.I(held,"units")+" U";
            if(g=="medicine"){
                row+="\n参考价按完好品质";
                if(D.I(held,"units")>0)row+=" · 在船 "+D.N(held,"quality").ToString("F1")+"% · 当前首件 "+Economy.TradeTotal(e,port,g,1,false,D.N(held,"quality"))+" CR";
            }
            return row;
        }
        void MarketOverview()
        {
            var e=game.Session.EconomyData;string port=game.Flight.Dock;Label(Economy.PortNames[port]+" → "+Economy.PortNames[game.Flight.Destination],heading);
            Label("余舱 "+(Economy.Capacity(e)-Economy.Reserved(game.Session.Data)-Economy.Units(e))+" U · "+Economy.MarketNote(e,port),small);
            foreach(string g in Economy.Goods(e))Label(MarketRow(g),small);
            Label("到站首单位差价："+Economy.RouteMargins(port,e,game.Flight.Destination)+"\n整批价格以报价为准；到站更新行情，货损与维修另计。",small);
        }
        public string QuoteDetail(Map q)
        {
            var s=game.Session;bool buy=D.B(q,"buying");int units=D.I(q,"qty"),total=D.I(q,"total");
            string text="成交后余额 "+(D.I(s.Data,"credits")+(buy?-total:total))+" CR · 余舱 "+(Economy.Capacity(s.EconomyData)-Economy.Reserved(s.Data)-Economy.Units(s.EconomyData)+(buy?-units:units))+" U";
            if(D.S(q,"good")=="medicine"){
                if(buy){double quality=Economy.BreakEven(Economy.ProjectedMarket(s.EconomyData,game.Flight.Destination),game.Flight.Destination,units,total);text+="\n"+(quality<0?"完好品质也预计亏损":"预计回本品质 "+quality.ToString("F1")+"%")+" · 换泵另计 120 CR";
                    var held=D.Map(D.Map(s.EconomyData,"hold"),"medicine");int existing=D.I(held,"units");
                    if(existing>0&&D.N(held,"quality")<100){double mixed=(D.N(held,"quality")*existing+100d*units)/(existing+units);text+="\n混装后品质 "+mixed.ToString("F1")+"% · 实际售价会降低";}
                }
                else text+="\n品质 "+D.N(q,"quality").ToString("F1")+"% · 已计折价";
            }
            return text;
        }
        public string TerminalText(string station)
        {
            var s=game.Session;
            if(station=="bridge")return Economy.PortNames[game.Flight.Destination]+" · "+game.Flight.Status;
            if(station=="observation")return s.Arrived?"接收方已进入通信范围":"尚未抵达交付地点";
            if(station=="contracts")return ObjectiveText()+"\n"+ReceiptText();
            if(station=="life")return "101 kPa · 供氧正常 · 水循环在线";
            if(station=="equipment")return D.B(s.Data,"spare")?"备用泵芯 × 1 · 安装时才计费":"备用泵芯 · 领用免费，实际更换 120 CR";
            if(station=="cargo")return ManifestText();
            if(station=="pump")return ColdChain.Broken(s.Data)||s.Stage=="fault"?RepairHint():"冷却泵组运行正常";
            return ColdChain.Broken(s.Data)||s.Stage=="fault"?RepairHint():"供电 48 V · 储能 92% · 设备正常";
        }
        public static Vector2 DeckPoint(Vector3 position,Rect area)=>new Vector2(area.center.x+position.x*30,area.yMin+(10-position.z)*13);
        void DeckMap()
        {
            Rect area=GUILayoutUtility.GetRect(580,300);
            var saved=GUI.color;
            foreach(var room in new[]{new Rect(-2.3f,4.7f,4.6f,4.7f),new Rect(-3.25f,-.8f,6.5f,5.5f),new Rect(-3.25f,-7.4f,6.5f,6.6f),new Rect(-3.25f,-10,6.5f,2.6f)}){
                var p=DeckPoint(new Vector3(room.xMin,0,room.yMax),area);GUI.color=new Color(.12f,.23f,.27f);GUI.DrawTexture(new Rect(p,new Vector2(room.width*30,room.height*13-3)),Texture2D.whiteTexture);
            }
            GUI.color=saved;int i=0;foreach(float z in new[]{7f,2f,-4f,-8.5f}){var p=DeckPoint(new Vector3(-2,0,z),area);GUI.Label(new Rect(p,new Vector2(150,24)),new[]{"驾驶舱","生活区","货舱","维修区"}[i++],small);}
            string goal=ObjectiveStation();var target=goal=="bridge"?new Vector3(0,0,5.9f):GameRoot.Stations[goal];
            var dot=DeckPoint(target,area);GUI.color=accent;GUI.DrawTexture(new Rect(dot-Vector2.one*5,Vector2.one*10),Texture2D.whiteTexture);
            var player=DeckPoint(game.Player.transform.position,area);player.x=Mathf.Clamp(player.x,area.xMin+8,area.xMax-8);player.y=Mathf.Clamp(player.y,area.yMin+8,area.yMax-8);
            GUI.color=gold;GUI.DrawTexture(new Rect(player-Vector2.one*3,Vector2.one*6),Texture2D.whiteTexture);GUI.color=saved;Label("金色：你的位置 · 青色：当前目标 · 右舷为气闸",small);
        }
    }
}

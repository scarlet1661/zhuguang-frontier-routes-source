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
        // CL-107: waybill, receipt and ledger as tables. The string forms above stay unchanged (checks and terminal screens read them);
        // these draw the same data with fixed columns, Barlow right-aligned figures and an ochre document mark.
        void CargoAndLedger(){Waybill();GUILayout.Space(18);ReceiptTable();GUILayout.Space(18);LedgerTables();}
        static string Signed(int v)=>(v>0?"+":"")+v.ToString("N0");
        Rect TableRow(float[] widths,string[] cells,bool[] numeric,bool header=false,bool selected=false,int index=0,Color[] colors=null)
        {
            float total=widths.Sum();var r=GUILayoutUtility.GetRect(total,header?24:30,GUILayout.Width(total));
            if(selected){Bar(r,new Color(accent.r,accent.g,accent.b,.12f));Bar(new Rect(r.x,r.y,2,r.height),accent);}
            else if(!header&&index%2==1)Bar(r,new Color(1,1,1,.025f));
            float x=r.x;
            for(int i=0;i<widths.Length;i++){
                var style=header?(numeric[i]?tableHeadRight:tableHead):numeric[i]?cellNum:cellText;var old=style.normal.textColor;
                if(colors!=null&&colors[i].a>0)style.normal.textColor=colors[i];
                GUI.Label(new Rect(x+8,r.y,widths[i]-16,r.height),cells[i],style);style.normal.textColor=old;x+=widths[i];
            }
            Bar(new Rect(r.x,r.yMax-1,total,1),new Color(edge.r,edge.g,edge.b,header?1:.5f));return r;
        }
        void DocHeader(string name,string code,string note,Color? mark=null)
        {
            var r=GUILayoutUtility.GetRect(1,34,GUILayout.ExpandWidth(true));Bar(new Rect(r.x,r.y+5,3,24),mark??accent);
            float nw=heading.CalcSize(new GUIContent(name)).x;GUI.Label(new Rect(r.x+12,r.y,nw+4,34),name,heading);
            if(code!="")GUI.Label(new Rect(r.x+24+nw,r.y+8,240,22),code,docCode);
            if(note!="")GUI.Label(new Rect(r.x,r.y+8,r.width,22),note,tableHeadRight);
        }
        bool RectButton(Rect r,string text,bool enabled){bool was=GUI.enabled;GUI.enabled=was&&enabled;bool clicked=GUI.Button(r,text,button);GUI.enabled=was;return clicked;}
        void Waybill()
        {
            var s=game.Session;var e=s.EconomyData;int reserved=Economy.Reserved(s.Data),capacity=Economy.Capacity(e);int level=Economy.Level(e,"hold");
            var bays=Enumerable.Range(0,5).Where(i=>(i!=2||level>=1)&&(i!=4||level>=2)).ToList();int seated=bays.Sum(i=>game.Cargo.SeatedUnits(i));
            string from=Economy.PortNames.TryGetValue(game.Flight.MarketPort,out var a)?a:"—";
            DocHeader("运单","K/01",from+" → "+Economy.PortNames[game.Flight.Destination]+" · 在位 "+seated+" / "+capacity+" U");
            var w=new[]{280f,110,150,260};var num=new[]{false,true,true,false};
            TableRow(w,new[]{"品名","数量 U","成本 CR","状态"},num,true);int row=0;
            if(reserved>0)TableRow(w,new[]{D.S(s.Order,"name"),reserved.ToString(),"—","委托 · "+(ColdChain.HasContract(s.Data)?"冷藏 2–8°C":"常温")},num,false,false,row++);
            foreach(string g in Economy.Goods(e)){var held=D.Map(D.Map(e,"hold"),g);int units=D.I(held,"units");if(units<=0)continue;
                TableRow(w,new[]{Economy.Names[g],units.ToString(),D.I(held,"cost").ToString("N0"),g=="medicine"?"自营 · 品质 "+D.N(held,"quality").ToString("F1")+"%":"自营"},num,false,false,row++);}
            if(row==0)TableRow(w,new[]{"空舱","0","—",""},num,false,false,row++);
            TableRow(w,new[]{"合计",(reserved+Economy.Units(e)).ToString(),Economy.Basis(e).ToString("N0"),"在船成本尚未兑现"},num,false,false,row,new[]{bright,bright,bright,muted});
            // Bay cards: each installed bay with its own count and unit cells, the same rack language as the helm strip.
            GUILayout.Space(10);GUILayout.BeginHorizontal();
            foreach(int i in bays){int n=CargoStandard.BayCapacity[i],full=game.Cargo.SeatedUnits(i);var r=GUILayoutUtility.GetRect(150,54,GUILayout.Width(150));
                GUI.Label(new Rect(r.x,r.y,80,20),"货位 "+(i+1),tableHead);GUI.Label(new Rect(r.x+60,r.y,84,20),full+"/"+n,tableHeadRight);
                float cw=(r.width-6)/n;for(int u=0;u<n;u++){var c=new Rect(r.x+u*cw,r.y+26,cw-2,18);if(u<full)Bar(c,accent);else{Bar(new Rect(c.x,c.y,c.width,1),edge);Bar(new Rect(c.x,c.yMax-1,c.width,1),edge);Bar(new Rect(c.x,c.y,1,c.height),edge);Bar(new Rect(c.xMax-1,c.y,1,c.height),edge);}}
                GUILayout.Space(14);}
            GUILayout.EndHorizontal();Label("S-1 · 1 U / 0.54×0.50×0.50 m　·　L-4 · 4 U / 1.115×1.035×0.50 m",small);
        }
        void ReceiptTable()
        {
            var s=game.Session;var bill=D.Map(s.Data,"receipt");bool paid=bill.Count>0&&D.In(s.Stage,"available","settled");
            if(!paid){if(s.FreeFlight){DocHeader("结算单","","暂无结算单");return;}bill=Economy.Invoice(s.Data);}
            // A settled delivery is one of the "逐光" moments: warm document mark. Estimates keep the ochre mark.
            DocHeader("结算单",paid?D.S(bill,"id"):"",paid?"已结算":"本单预计结算",paid?warm:(Color?)null);
            var w=new[]{280f,170};var num=new[]{false,true};int row=0;
            void Item(string name,int value,bool deduct){TableRow(w,new[]{name,deduct?(value>0?"-"+value.ToString("N0"):"0"):Signed(value)},num,false,false,row++,new[]{default(Color),deduct&&value>0?signal:default(Color)});}
            Item("报酬",D.I(bill,"gross"),false);Item("服务费",D.I(bill,"service"),true);Item("泵芯",D.I(bill,"parts"),true);Item("货损",D.I(bill,"loss"),true);
            TableRow(w,new[]{"品质",D.I(bill,"quality")+"%"},num,false,false,row++);
            int net=D.I(bill,"net");TableRow(w,new[]{"净收入 CR",Signed(net)},num,false,true,row++,new[]{bright,net>=0?teal:signal});
            Label("自营货物另行出售",small);
        }
        void LedgerTables()
        {
            var e=game.Session.EconomyData;var entries=D.List(e,"ledger").Cast<Map>().ToList();
            int freight=entries.Where(x=>D.S(x,"kind")=="contract").Sum(x=>D.I(x,"delta")),profit=entries.Where(x=>D.S(x,"kind")=="sell").Sum(x=>D.I(x,"profit"));
            int upkeep=-entries.Where(x=>D.S(x,"kind")=="maintenance").Sum(x=>D.I(x,"delta")),investment=-entries.Where(x=>D.S(x,"kind")=="upgrade").Sum(x=>D.I(x,"delta"));
            DocHeader("经营账目","","单位 CR");GUILayout.BeginHorizontal();
            foreach(var tile in new[]{("运输净收入",freight),("已实现贸易利润",profit),("维护支出",upkeep),("改装投入",investment),("在船成本 · 未兑现",Economy.Basis(e))}){
                GUILayout.BeginVertical(GUILayout.Width(170));Label(tile.Item1,small);Label(tile.Item2.ToString("N0"),bigNum);GUILayout.EndVertical();}
            GUILayout.EndHorizontal();GUILayout.Space(6);
            var w=new[]{300f,120,90,150,130};var num=new[]{false,false,true,true,true};TableRow(w,new[]{"条目","港口","数量","金额","利润"},num,true);int row=0;
            foreach(var item in entries.AsEnumerable().Reverse().Take(20)){
                string kind=D.S(item,"kind"),port=Economy.PortNames.TryGetValue(D.S(item,"port"),out var p)?p:"";int delta=D.I(item,"delta");string[] cells;
                if(kind=="buy"||kind=="sell")cells=new[]{(kind=="buy"?"买入 ":"卖出 ")+Economy.Names[D.S(item,"good")],port,D.I(item,"qty").ToString(),Signed(delta),kind=="sell"?Signed(D.I(item,"profit")):""};
                else if(kind=="contract")cells=new[]{"运输 · "+D.S(item,"id"),port,"",Signed(delta),""};
                else if(kind=="upgrade")cells=new[]{D.S(D.Map(Economy.Upgrades,D.S(item,"key")),"name")+" Mk."+D.I(item,"level"),port,"",Signed(delta),""};
                else if(kind=="maintenance")cells=new[]{"换泵维护",port,"",Signed(delta),""};
                else if(kind=="market_tick")cells=new[]{"抵达 · 行情更新",port,"","",""};
                else continue;
                TableRow(w,cells,num,false,false,row++,new[]{default(Color),default(Color),default(Color),delta>0?teal:delta<0?signal:default(Color),default(Color)});
            }
            if(row==0)Label("暂无账目",small);
        }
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
            var e=game.Session.EconomyData;string port=game.Flight.Dock;
            DocHeader("行情","",Economy.PortNames[port]+" → "+Economy.PortNames[game.Flight.Destination]+" · 余舱 "+(Economy.Capacity(e)-Economy.Reserved(game.Session.Data)-Economy.Units(e))+" U · "+Economy.MarketNote(e,port));
            MarketTable(port,true);
            Label("点击一行选择货物 · 差价为到站首单位预估 · 整批价格以报价为准；到站更新行情，货损与维修另计。",small);
        }
        // Market as columns: buy/sell/stock/supply/held/margin at destination (same formula as Economy.RouteMargins).
        void MarketTable(string port,bool selectable)
        {
            var e=game.Session.EconomyData;string target=game.Flight.Destination;var projected=Economy.ProjectedMarket(e,target);
            var w=new[]{150f,100,100,100,90,130,140};var num=new[]{false,true,true,true,false,true,true};
            TableRow(w,new[]{"货物","买入","卖出","库存","供应","持货 U","到站差价"},num,true);int row=0;bool medicine=false;
            foreach(string g in Economy.Goods(e)){
                var held=D.Map(D.Map(e,"hold"),g);int units=D.I(held,"units"),margin=Economy.UnitPrice(projected,target,g,false)-Economy.UnitPrice(e,port,g,true);string supply=Economy.Availability(e,port,g);
                var r=TableRow(w,new[]{Economy.Names[g]+(g=="medicine"?" · 冷藏":""),Economy.UnitPrice(e,port,g,true).ToString(),Economy.UnitPrice(e,port,g,false).ToString(),D.I(D.Map(D.Map(e,"stocks"),port),g).ToString(),supply,
                    units>0&&g=="medicine"?units+" · "+D.N(held,"quality").ToString("F0")+"%":units.ToString(),Signed(margin)},num,false,selectable&&g==good,row++,
                    new[]{default(Color),default(Color),default(Color),default(Color),supply=="紧缺"?signal:supply=="富余"?teal:default(Color),default(Color),margin>0?teal:margin<0?signal:default(Color)});
                if(selectable&&GUI.Button(r,GUIContent.none,GUIStyle.none)){good=g;tradeQuote=null;}
                medicine|=g=="medicine";
            }
            if(medicine)Label("药品参考价按完好品质；在船药品按当前品质折价出售。",small);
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
        // CL-110: one uniform scale for both axes (the old map used 30 px/m across and 13 px/m along, squashing the hull),
        // bow up as before, the whole deck fitted and centred into whatever area it is given, capped so it never grows huge.
        // Labels and markers are fixed pixel sizes; only the hull outline scales.
        public const float DeckXMin=-3.4f,DeckXMax=3.4f,DeckZMin=-10.2f,DeckZMax=9.6f,DeckScaleMax=60,MapLabelSize=15,MapMarker=10,MapLegend=28;
        public static readonly (string name,Rect plan)[] DeckRooms={("驾驶舱",new Rect(-2.3f,4.7f,4.6f,4.7f)),("生活区",new Rect(-3.25f,-.8f,6.5f,5.5f)),("货舱",new Rect(-3.25f,-7.4f,6.5f,6.6f)),("维修区",new Rect(-3.25f,-10,6.5f,2.6f))};
        public static float DeckScale(Rect area)=>Mathf.Min(DeckScaleMax,Mathf.Min(area.width/(DeckXMax-DeckXMin),area.height/(DeckZMax-DeckZMin)));
        public static Rect DeckRect(Rect area){float s=DeckScale(area);var size=new Vector2((DeckXMax-DeckXMin)*s,(DeckZMax-DeckZMin)*s);return new Rect(area.center-size*.5f,size);}
        public static Vector2 DeckPoint(Vector3 position,Rect area){var r=DeckRect(area);float s=DeckScale(area);return new Vector2(r.x+(position.x-DeckXMin)*s,r.y+(DeckZMax-position.z)*s);}
        // Map viewport inside the console content area for a given canvas: content width less the scrollbar; height less the
        // console title/rule, the two objective lines above the map and the legend below it (no scrolling needed).
        public static Vector2 MapViewport(Vector2 canvas)=>new Vector2(canvas.x-ConsoleContentX-48-20,canvas.y-80-60-56-24-MapLegend-14);
        public static Rect RoomRect(Rect plan,Rect area){float s=DeckScale(area);var p=DeckPoint(new Vector3(plan.xMin,0,plan.yMax),area);return new Rect(p.x,p.y,plan.width*s,plan.height*s-3);}
        void DeckMap(Rect area)
        {
            var saved=GUI.color;var deck=DeckRect(area);string goal=ObjectiveStation();var target=goal=="bridge"?new Vector3(0,0,5.9f):GameRoot.Stations[goal];
            foreach(var room in DeckRooms){
                var r=RoomRect(room.plan,area);bool hasTarget=target.z>=room.plan.yMin&&target.z<room.plan.yMax;
                Bar(r,hasTarget?new Color(teal.r*.25f,teal.g*.25f,teal.b*.25f,1):new Color(.07f,.10f,.115f,1));
                Bar(new Rect(r.x,r.y,r.width,1),edge);Bar(new Rect(r.x,r.yMax-1,r.width,1),edge);Bar(new Rect(r.x,r.y,1,r.height),edge);Bar(new Rect(r.xMax-1,r.y,1,r.height),edge);
                GUI.Label(r,room.name,mapLabel);
            }
            GUI.Label(new Rect(deck.x,deck.y-22,deck.width,20),"船首 ▲",mapCaption);
            var dot=DeckPoint(target,area);Bar(new Rect(dot-Vector2.one*(MapMarker*.5f+2),Vector2.one*(MapMarker+4)),new Color(0,0,0,.7f));Bar(new Rect(dot-Vector2.one*MapMarker*.5f,Vector2.one*MapMarker),teal);
            var player=DeckPoint(game.Player.transform.position,area);player.x=Mathf.Clamp(player.x,deck.xMin+6,deck.xMax-6);player.y=Mathf.Clamp(player.y,deck.yMin+6,deck.yMax-6);
            Bar(new Rect(player-Vector2.one*(MapMarker*.4f+2),Vector2.one*(MapMarker*.8f+4)),new Color(0,0,0,.7f));Bar(new Rect(player-Vector2.one*MapMarker*.4f,Vector2.one*MapMarker*.8f),warm);
            GUI.color=saved;
        }
        void DrawMapLegend()
        {
            var r=GUILayoutUtility.GetRect(1,MapLegend,GUILayout.ExpandWidth(true));float x=r.x;
            Bar(new Rect(x,r.y+9,9,9),warm);x+=16;GUI.Label(new Rect(x,r.y,200,MapLegend),"暖金色：你的位置",mapCaption);x+=150;
            Bar(new Rect(x,r.y+8,11,11),teal);x+=18;GUI.Label(new Rect(x,r.y,200,MapLegend),"冷链青：当前目标",mapCaption);x+=150;
            GUI.Label(new Rect(x,r.y,360,MapLegend),"船首朝上 · 右舷为气闸 · 高亮舱室含目标",mapCaption);
        }
    }
}

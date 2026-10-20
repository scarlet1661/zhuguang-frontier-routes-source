using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.UI
{
    // User-facing presentation only. Prices and eligibility come from the domain authority.
    public sealed class GameUI:MonoBehaviour
    {
        public Font font;
        public string Panel {get;private set;}="";
        public bool Hovering {get;private set;}
        GameRoot game;GUIStyle body,title,small,button,box,heading;Texture2D fill;bool expanded;
        string tab="orders",good="water",importPath="";int qty=1;Map tradeQuote,upgradeQuote;Vector2 scroll;
        readonly Color ink=new Color(.77f,.87f,.88f),muted=new Color(.44f,.61f,.64f),accent=new Color(.64f,.86f,.80f),gold=new Color(.87f,.70f,.42f);
        static readonly Dictionary<string,string> ActionNames=new Dictionary<string,string>{{"accept","接取委托"},{"load","一键装货"},{"deliver","卸货并结算"},{"next","查看新订单"},{"backup","开启应急保冷"},{"diagnose","诊断设备"},{"isolate","隔离回路"},{"replace","更换泵芯 · 120 CR"},{"retest","恢复供电并复测"},{"restart_fan","复位风机"},{"spare","领取备用泵芯"},{"life","检查生命保障"},{"power","检查供电"},{"secure","固定货物"},{"cold_prepare","准备冷藏"},{"test","启动自检"},{"release","签发许可"}};
        public void Initialize(GameRoot root){game=root;}
        public void RefreshText(){} // Draws live values; never mutates quotes during repaint.
        public void OpenPanel(string panel){Panel=panel;scroll=Vector2.zero;game.Player.InputEnabled=false;game.Player.ApplyCursor();}
        public void ClosePanel(){Panel="";if(game){game.Player.InputEnabled=!game.Paused;game.Player.ApplyCursor();}}
        void Styles()
        {
            if(body!=null)return;
            fill=new Texture2D(1,1);fill.SetPixel(0,0,new Color(.025f,.055f,.069f,.94f));fill.Apply();
            body=new GUIStyle(GUI.skin.label){font=font,fontSize=18,wordWrap=true,richText=false};body.normal.textColor=ink;
            title=new GUIStyle(body){fontSize=34};heading=new GUIStyle(body){fontSize=24};small=new GUIStyle(body){fontSize=14};small.normal.textColor=muted;
            button=new GUIStyle(GUI.skin.button){font=font,fontSize=17,wordWrap=true,padding=new RectOffset(12,12,8,8)};button.normal.textColor=ink;button.hover.textColor=accent;
            box=new GUIStyle(GUI.skin.box){normal={background=fill},padding=new RectOffset(22,22,16,16)};
        }
        void Label(string text,GUIStyle style=null)=>GUILayout.Label(text,style??body);
        bool Button(string text,bool enabled=true,float width=0){bool was=GUI.enabled;GUI.enabled=was&&enabled;bool clicked=width>0?GUILayout.Button(text,button,GUILayout.Width(width),GUILayout.MinHeight(40)):GUILayout.Button(text,button,GUILayout.MinHeight(40));GUI.enabled=was;return clicked;}
        void Rule(){var rect=GUILayoutUtility.GetRect(1,2,GUILayout.ExpandWidth(true));var old=GUI.color;GUI.color=accent;GUI.DrawTexture(rect,Texture2D.whiteTexture);GUI.color=old;GUILayout.Space(12);}
        void OnGUI()
        {
            if(game==null||game.Session==null)return;Styles();float scale=Mathf.Min(Screen.width/1440f,Screen.height/900f);GUI.matrix=Matrix4x4.Scale(new Vector3(scale,scale,1));float width=Screen.width/scale,height=Screen.height/scale;var mouse=Event.current.mousePosition;Hovering=false;
            if(game.Paused){Menu(width,height);return;}
            GUILayout.BeginArea(new Rect(24,22,340,92),box);Label("K / 01 · "+game.Player.Region,small);Label("逐光：边境航线",heading);GUILayout.EndArea();
            GUILayout.BeginArea(new Rect(width-360,22,336,95),box);Label(game.Flight.Dock==""?"边境航线":Economy.PortNames[game.Flight.Dock],heading);Label("账户  "+D.I(game.Session.Data,"credits").ToString("N0")+" CR",small);GUILayout.EndArea();
            if(game.Player.External||game.Player.Seated)Helm(width,height,mouse);else{
                GUILayout.BeginArea(new Rect(24,height-76,630,54),box);Label("WASD 移动   E 交互   V 查看整船   F 手电   Esc 暂停",small);GUILayout.EndArea();
                bool seat=Vector3.Distance(game.Player.transform.position,new Vector3(0,0,5.9f))<1.6f;
                if(seat||game.Interaction!=""){GUILayout.BeginArea(new Rect(width*.5f-200,height*.58f,400,65),box);Label(seat?"E  入座":"E  "+StationName(game.Interaction));GUILayout.EndArea();}
                GUI.Label(new Rect(width*.5f-5,height*.5f-10,20,20),"·",body);
            }
            if(ColdChain.Broken(game.Session.Data)){GUILayout.BeginArea(new Rect(24,132,330,100),box);Label(ColdChain.Status(game.Session.Data),heading);Label("柜温 "+D.N(game.Session.Voyage,"temperature").ToString("F1")+"°C · 可离席维修",small);GUILayout.EndArea();}
            if(Time.unscaledTime<game.MessageUntil){GUILayout.BeginArea(new Rect(width*.5f-320,126,640,68),box);Label(game.Message);GUILayout.EndArea();}
            if(Panel!="")PanelWindow(width,height);
        }
        void Menu(float w,float h)
        {
            GUILayout.BeginArea(new Rect(w*.5f-300,h*.5f-260,600,520),box);Label("逐光",title);Label("边境航线",heading);Label("一艘船，一条通向远方的航线。",small);GUILayout.Space(22);Rule();
            if(Button(game.Started?"继续航程":"启程",!game.Session.ReadOnly))game.Resume();
            if(Button("退出游戏"))game.Quit();
            if(!game.Started){GUILayout.Space(20);Label("导入旧版进度（可选）",small);importPath=GUILayout.TextField(importPath,new GUIStyle(GUI.skin.textField){font=font,fontSize=15},GUILayout.Height(32));if(Button("从所填文件导入",!string.IsNullOrWhiteSpace(importPath)))game.Import(importPath.Trim());Label("仅在你点击导入时读取所选文件；不会覆盖已有 Unity 进度。",small);}
            if(!string.IsNullOrEmpty(game.Save.Warning))Label(game.Save.Warning);if(Time.unscaledTime<game.MessageUntil)Label(game.Message);GUILayout.EndArea();
        }
        void Helm(float w,float h,Vector2 mouse)
        {
            var s=game.Session;var e=s.EconomyData;bool docked=game.Flight.Dock!="";float panelHeight=docked&&expanded?450:146;Rect area=new Rect(w*.5f-610,h-panelHeight-22,1220,panelHeight);Hovering=area.Contains(mouse);
            GUILayout.BeginArea(area,box);GUILayout.BeginHorizontal();
            Column("目的地",Economy.PortNames[game.Flight.Destination],270);Column("货物",Enumerable.Range(0,5).Sum(i=>game.Cargo.SeatedUnits(i))+" / "+Economy.Capacity(e)+" U",210);
            int contract=s.FreeFlight?0:D.I(Economy.Invoice(s.Data),"net");int margin=Economy.Goods(e).Sum(g=>Economy.ProjectedSaleTotal(s.Data,game.Flight.Destination,g))-Economy.Basis(e);Column("预计净收益",(contract+margin).ToString("N0")+" CR",240);Column("航行状态",game.Cargo.Busy?game.Cargo.Status:game.Flight.Status,260);GUILayout.EndHorizontal();
            GUILayout.Space(10);GUILayout.BeginHorizontal();
            if(Button("前往目的地",game.Flight.CanTravel&&!game.Cargo.Busy&&!game.Flight.Cruise&&!game.Flight.Docking,180))game.Travel();
            if(s.Allowed("accept")){if(Button("接取委托",docked&&!game.Cargo.Busy,150))game.Act("accept");}
            else if(s.Allowed("load")){if(Button("一键装货",docked&&!game.Cargo.Busy,150))game.Act("load");}
            else if(s.Allowed("test")){if(Button("启动自检",!game.Cargo.Busy,150))game.Act("test");}
            else if(s.Allowed("release")){if(Button("签发许可",!game.Cargo.Busy,150))game.Act("release");}
            else if(s.Allowed("deliver")){if(Button("卸货并结算",!game.Cargo.Busy,180))game.Act("deliver");}
            else if(s.Allowed("next")){if(Button("查看新单",!game.Cargo.Busy,150))game.Act("next");}
            if(docked&&Button(expanded?"收起站点服务":"站点服务",true,180))expanded=!expanded;
            if(Button(game.Player.External?"进入船内 · V":"查看整船 · V",true,180))game.Player.SetExternal(!game.Player.External);
            GUILayout.FlexibleSpace();if(game.Flight.Dock==""){Label(game.Flight.Speed.ToString("F0")+" m/s · "+(game.Flight.Distance/1000).ToString("F1")+" km",small);if(Button("停车",true,80))game.Flight.Stop();}GUILayout.EndHorizontal();
            if(docked&&expanded){GUILayout.Space(10);Rule();GUILayout.BeginHorizontal();foreach(var entry in new[]{new[]{"orders","委托与航线"},new[]{"market","货物市场"},new[]{"upgrades","飞船改装"}})if(Button(entry[1],true,180)){tab=entry[0];scroll=Vector2.zero;}GUILayout.EndHorizontal();scroll=GUILayout.BeginScrollView(scroll);if(tab=="orders")Orders();else if(tab=="market")Market();else Upgrades();GUILayout.EndScrollView();}
            GUILayout.EndArea();
        }
        void Column(string caption,string text,float width){GUILayout.BeginVertical(GUILayout.Width(width));Label(caption,small);Label(text,heading);GUILayout.EndVertical();}
        void Orders()
        {
            var s=game.Session;GUILayout.BeginHorizontal();foreach(string port in GameSession.Ports.Keys)if(port!=game.Flight.Dock&&Button(Economy.PortNames[port],s.FreeFlight&&!game.Cargo.Busy,180))game.ChooseDestination(port);GUILayout.EndHorizontal();
            foreach(var order in Economy.Orders){if(order.Key=="greenhouse"&&!Greenhouse.Offer(s.Data)&&D.S(s.Data,"order_key")!="greenhouse")continue;var detail=(Map)order.Value;var offer=Economy.Offer(order.Key,Economy.Units(s.EconomyData),Economy.Capacity(s.EconomyData));GUILayout.BeginHorizontal();Label((D.S(s.Data,"order_key")==order.Key?"● ":"")+D.S(detail,"name"));Label(D.I(offer,"units")+" U · 最高净收入 "+D.I(offer,"maximum")+" CR",small);if(Button("选择",s.Stage=="available"&&!game.Cargo.Busy,85))game.SelectOrder(order.Key);GUILayout.EndHorizontal();}
            var frontier=D.Map(s.EconomyData,"frontier");Label("麦穗站 · "+(D.S(frontier,"phase")=="shortage"?"温室减产，缺工程配件":D.S(frontier,"phase")=="restoring"?"补给已到，温室修复中":"温室已恢复生产"),small);
        }
        void Market()
        {
            var s=game.Session;GUILayout.BeginHorizontal();foreach(string g in Economy.Goods(s.EconomyData))if(Button(Economy.Names[g],true,130)){good=g;tradeQuote=null;}GUILayout.EndHorizontal();GUILayout.BeginHorizontal();
            if(Button("−",qty>1,45))qty--;Label(qty+" U",heading);if(Button("+",qty<32,45))qty++;Label("在船 "+D.I(D.Map(D.Map(s.EconomyData,"hold"),good),"units")+" U · "+Economy.Availability(s.EconomyData,game.Flight.Dock,good),small);
            if(Button("预览买入",!game.Cargo.Busy,145))tradeQuote=s.Quote(good,qty,true);if(Button("预览卖出",!game.Cargo.Busy,145))tradeQuote=s.Quote(good,qty,false);GUILayout.EndHorizontal();
            if(tradeQuote!=null){if(D.B(tradeQuote,"ok")){Label((D.B(tradeQuote,"buying")?"买入":"卖出")+D.I(tradeQuote,"qty")+" U "+Economy.Names[D.S(tradeQuote,"good")]+" · "+D.I(tradeQuote,"total")+" CR");Label((D.B(tradeQuote,"buying")?"到站预估差价 ":"已实现利润 ")+D.I(tradeQuote,"profit")+" CR"+(D.S(tradeQuote,"good")=="medicine"?" · 途中需冷藏，损坏不可逆":""),small);if(Button("确认交易",!game.Cargo.Busy,180)){game.Trade(tradeQuote);tradeQuote=null;}}else Label(D.S(tradeQuote,"message"));}
        }
        void Upgrades()
        {
            var s=game.Session;foreach(string key in Economy.Upgrades.Keys){int level=Economy.Level(s.EconomyData,key);GUILayout.BeginHorizontal();Label(D.S(D.Map(Economy.Upgrades,key),"name")+" · Mk."+level);Label(Economy.UpgradeGain(key,level),small);if(Button("预览",!game.Cargo.Busy,85))upgradeQuote=s.UpgradeQuote(key);GUILayout.EndHorizontal();}
            if(upgradeQuote!=null){if(D.B(upgradeQuote,"ok")){Label("安装价格 "+D.I(upgradeQuote,"price")+" CR");if(Button("确认安装",!game.Cargo.Busy,180)){game.Upgrade(upgradeQuote);upgradeQuote=null;}}else Label(D.S(upgradeQuote,"message"));}
        }
        public static string StationName(string id)=>id=="cargo"?"装卸与冷藏":id=="engineering"?"系统诊断":id=="pump"?"冷却泵组":id=="equipment"?"备件柜":id=="life"?"生命保障":id=="crew"?"值班日志":id=="contracts"?"委托终端":id=="map"?"舰内导览":"航行日志";
        void PanelWindow(float w,float h)
        {
            Hovering=true;GUILayout.BeginArea(new Rect(w*.5f-350,h*.5f-260,700,520),box);GUILayout.BeginHorizontal();Label(StationName(Panel),heading);GUILayout.FlexibleSpace();if(Button("关闭",true,90))ClosePanel();GUILayout.EndHorizontal();Rule();scroll=GUILayout.BeginScrollView(scroll);
            if(Panel=="journal"||Panel=="crew"){foreach(string line in D.List(game.Session.Data,"journal"))Label(line);}
            else if(Panel=="map"){Label("船首 → 船尾",small);Label("驾驶舱\n↓\n生活区 · 备件柜 · 侧气闸\n↓\n货舱 · 冷藏与装卸\n↓\n维修区 · 泵组与系统诊断",heading);}
            else if(Panel=="contracts"){Label("停靠服务可在整船驾驶界面办理。",body);if(Button("打开驾驶界面")){ClosePanel();game.Player.SetExternal(true);expanded=true;}}
            else{
                Label(ColdChain.Status(game.Session.Data),heading);if(ColdChain.HasCargo(game.Session.Data))Label("柜温 "+D.N(game.Session.Voyage,"temperature").ToString("F1")+"°C · 品质 "+D.N(game.Session.Voyage,"quality").ToString("F0")+"%\n应急保冷剩余 "+D.N(game.Session.Voyage,"backup_left").ToString("F0")+" 秒",small);
                foreach(var entry in ActionNames){bool station=Panel=="engineering"&&new[]{"diagnose","isolate","retest","restart_fan","power"}.Contains(entry.Key)||Panel=="pump"&&entry.Key=="replace"||Panel=="equipment"&&entry.Key=="spare"||Panel=="cargo"&&new[]{"backup","cold_prepare","load","secure","deliver"}.Contains(entry.Key)||Panel=="life"&&entry.Key=="life";
                    if(station&&game.Session.Allowed(entry.Key)&&Button(entry.Value,!game.Cargo.Busy))game.Act(entry.Key,Panel);
                }
                if(!ColdChain.Broken(game.Session.Data))Label("设备运行正常。",small);
            }
            GUILayout.EndScrollView();GUILayout.EndArea();
        }
        void OnDestroy(){if(fill)Destroy(fill);}
    }
}

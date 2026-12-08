using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
using Wayfarer.Presentation;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.UI
{
    // User-facing presentation only. Prices and eligibility come from the domain authority.
    public sealed partial class GameUI:MonoBehaviour
    {
        public Font font;
        public string Panel {get;private set;}="";
        public bool Hovering=>CapturesPointer(new Vector2(Input.mousePosition.x,Screen.height-Input.mousePosition.y),new Vector2(Screen.width,Screen.height));
        GameRoot game;GUIStyle body,title,small,button,buttonLit,box,consoleTitle,boxWarn,helmBox,heading,field,hudBody,hudSmall,hudSmallRight,keycap,menuTitle,menuItem,menuItemLit;GUISkin skin;readonly List<Texture2D> textures=new List<Texture2D>();bool expanded;
        public const int HelmInsetY=12,HelmRowGap=6;
        string tab="orders",good="water",importPath="",quoteContext="";int qty=1;Map tradeQuote,upgradeQuote;Vector2 scroll,menuScroll,toastScroll,canvasSize;GUIStyle mapLabel,mapCaption;
        // CL-106 palette by meaning: graphite ground, fog text, safety ochre = actionable, cold-chain teal = system data,
        // signal orange-red = fault/loss, warm "逐光" gold = titles and log (round 3). Ochre is the ship's own equipment/guide colour.
        readonly Color ink=new Color(.85f,.89f,.88f),muted=new Color(.47f,.58f,.60f),accent=new Color(.85f,.60f,.24f),edge=new Color(.22f,.28f,.30f),bright=new Color(.94f,.96f,.95f);
        static readonly Color teal=new Color(.50f,.84f,.78f),signal=new Color(.88f,.38f,.23f),warm=new Color(.95f,.77f,.54f),warmDim=new Color(.78f,.66f,.50f),graphite=new Color(.03f,.045f,.055f);
        Font numerals,numeralsBold;GUIStyle hudCode,hudNumRight,hudTemp,helmNum,helmCode,tableHead,tableHeadRight,cellText,cellNum,docCode,bigNum,warmHeading,logEntry;Texture2D glow;
        static readonly Dictionary<string,string> ActionNames=new Dictionary<string,string>{{"accept","接取委托"},{"load","一键装货"},{"deliver","卸货并结算"},{"next","查看新订单"},{"backup","开启应急保冷"},{"diagnose","诊断设备"},{"isolate","隔离回路"},{"replace","更换泵芯 · 120 CR"},{"retest","恢复供电并复测"},{"restart_fan","复位风机"},{"spare","领取备用泵芯"},{"life","检查生命保障"},{"power","检查供电"},{"secure","固定货物"},{"cold_prepare","准备冷藏"},{"test","启动自检"},{"release","签发许可"},{"dispatch","联系接收方"},{"handover","移交货物"},{"settle","结算委托"}};
        public void Initialize(GameRoot root){game=root;}
        public void RefreshText()
        {
            var s=game.Session;string context=game.Flight.Dock+"|"+game.Flight.Destination+"|"+s.Stage+"|"+D.S(s.Data,"order_key")+"|"+D.List(s.EconomyData,"ledger").Count;
            if(context!=quoteContext){tradeQuote=upgradeQuote=null;quoteContext=context;}
        }
        public void SelectTradeQuantity(int value){value=Mathf.Clamp(value,1,32);if(value!=qty){qty=value;tradeQuote=null;}}
        public bool RunHelmAction(Action action){if(game.InputBlocked||Panel!="")return false;action();return true;}
        public static float Scale(Vector2 screen)=>Mathf.Max(.01f,Mathf.Min(screen.x/1440f,screen.y/900f));
        public static Rect HelmBounds(Vector2 canvas)=>new Rect(canvas.x*.5f-610,canvas.y-146-22,1220,146);
        // CL-104 round 3: station services, journal and map use one full-screen ship console.
        public const float RailWidth=300,ConsoleContentX=340;
        public static Rect ConsoleBounds(Vector2 canvas)=>new Rect(0,0,canvas.x,canvas.y);
        public bool ServicesOpen=>expanded&&game.Flight.Dock!=""&&(game.Player.External||game.Player.Seated);
        public void CloseServices(){expanded=false;}
        public Rect ToastBounds(Vector2 canvas)
        {
            var style=body??new GUIStyle{font=font,fontSize=18,wordWrap=true,richText=false};
            return new Rect(canvas.x*.5f-320,242,640,Mathf.Clamp(style.CalcHeight(new GUIContent(game.Message),576)+32,64,160));
        }
        public bool CapturesPointer(Vector2 topLeftPixel,Vector2 screen)
        {
            if(game.InputBlocked||Panel!=""||ServicesOpen)return true;
            float scale=Scale(screen);var canvas=screen/scale;var p=topLeftPixel/scale;
            if(new Rect(24,22,340,92).Contains(p)||new Rect(canvas.x-360,22,336,95).Contains(p))return true;
            if(!game.Player.External&&!game.Player.Seated&&ObjectiveBounds.Contains(p))return true;
            if(ColdChain.HasCargo(game.Session.Data)&&CoolingBounds.Contains(p))return true;
            if(Time.unscaledTime<game.MessageUntil&&ToastBounds(canvas).Contains(p))return true;
            return (game.Player.External||game.Player.Seated)&&HelmBounds(canvas).Contains(p);
        }
        // CL-104 round 2: maintenance terminals keep the same open/held state but draw on their in-ship screen.
        TerminalScreenPresentation screens;int openedFrame=-1;
        TerminalScreenPresentation Screens{get{if(!screens&&game)screens=game.GetComponent<TerminalScreenPresentation>();return screens;}}
        public bool OnScreen=>Panel!=""&&Screens&&Screens.Has(Panel);
        public void OpenPanel(string panel)
        {
            Panel=panel;scroll=Vector2.zero;openedFrame=Time.frameCount;game.Flight.SuspendManual();game.Player.InputEnabled=false;
            bool screen=Screens&&Screens.Has(panel);if(Screens)Screens.Show(screen?panel:"");
            game.Player.Focus(screen?Screens.Center(panel):(Vector3?)null);
        }
        public void TogglePanel(string panel){if(Panel==panel)ClosePanel();else OpenPanel(panel);}
        public void ClosePanel(){Panel="";if(game){if(Screens)Screens.Show("");game.Player.InputEnabled=!game.Paused;game.Player.Focus(null);}}
        public static string ActionLabel(string action)=>ActionNames[action];
        public bool RepairPending=>game.Session!=null&&(ColdChain.Broken(game.Session.Data)||game.Session.Stage=="fault");
        // Number keys map to the listed actions; the page shows at most five.
        public bool RunScreenAction(int number)
        {
            if(game.InputBlocked||!OnScreen||game.Cargo.Busy)return false;var list=StationActions(Panel).Take(5).ToList();
            if(number<1||number>list.Count)return false;game.Act(list[number-1],Panel);Screens.Refresh();return true;
        }
        public string[] TerminalPage(string station)
        {
            var s=game.Session;var page=new string[TerminalScreenPresentation.Rows];var status=TerminalText(station).Split('\n');
            page[0]=StationName(station);page[1]=status[0];page[2]=status.Length>1?status[1]:"";
            if(ColdChain.HasCargo(s.Data))page[2]=CoolingText().Split('\n')[0]+(D.B(s.Voyage,"backup_on")?" · 保冷剩余 "+D.N(s.Voyage,"backup_left").ToString("F0")+" 秒":"");
            var actions=StationActions(station).Take(5).ToList();
            for(int i=0;i<5;i++)page[3+i]=i<actions.Count?(i+1)+"  "+ActionNames[actions[i]]+(game.Cargo.Busy?" · 装卸中":""):i==0?"无待执行操作":"";
            string decision=CoolingDecision();page[8]=decision!=""?decision.Split('\n')[0]:RepairHint();
            return page;
        }
        void Update()
        {
            TickReport();if(ReportOpen)return;
            SampleCooling();
            if(!OnScreen||game.Paused||Time.frameCount==openedFrame)return;
            for(int i=1;i<=5;i++)if(Input.GetKeyDown(KeyCode.Alpha0+i)||Input.GetKeyDown(KeyCode.Keypad0+i)){RunScreenAction(i);return;}
        }
        // CL-103 skin: chamfered 9-slice plates in the ship palette. Sizes, paddings and font sizes are unchanged
        // (UiVerification measures the helm and toast against them); only backgrounds and colours differ.
        Texture2D Plate(int size,int cut,Color face,Color line,Color stripe)
        {
            var t=new Texture2D(size,size,TextureFormat.RGBA32,false){filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.DontSave};int n=size-1;
            for(int y=0;y<size;y++)for(int x=0;x<size;x++){
                int tl=x+n-y,br=n-x+y;
                Color c=tl<cut||br<cut?Color.clear:tl==cut||br==cut||x==0||y==0||x==n||y==n?line:face;
                if(stripe.a>0&&x>=1&&x<=2&&y>cut&&y<n-cut)c=stripe;
                t.SetPixel(x,y,c);
            }
            t.Apply();textures.Add(t);return t;
        }
        // Soft radial light (smoothstep falloff, squared alpha) for the menu's "逐光" glow; tinted at draw time.
        Texture2D Radial(int size,Color c)
        {
            var t=new Texture2D(size,size,TextureFormat.RGBA32,false){filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.DontSave};float r=size*.5f;
            for(int y=0;y<size;y++)for(int x=0;x<size;x++){float a=Mathf.Clamp01(1-Vector2.Distance(new Vector2(x+.5f,y+.5f),new Vector2(r,r))/r);a=a*a*(3-2*a);t.SetPixel(x,y,new Color(c.r,c.g,c.b,a*a));}
            t.Apply();textures.Add(t);return t;
        }
        void Styles()
        {
            if(body!=null)return;
            skin=Instantiate(GUI.skin);skin.hideFlags=HideFlags.DontSave;
            var face=new Color(graphite.r,graphite.g,graphite.b,.93f);
            // Barlow Semi Condensed (OFL, from the Godot build) for numerals and codes only; Noto Sans SC keeps all Chinese.
            numerals=Resources.Load<Font>("Fonts/BarlowSemiCondensed-Regular");numeralsBold=Resources.Load<Font>("Fonts/BarlowSemiCondensed-SemiBold");
            if(!numerals)numerals=font;if(!numeralsBold)numeralsBold=font;
            body=new GUIStyle(skin.label){font=font,fontSize=18,wordWrap=true,richText=false};body.normal.textColor=ink;
            title=new GUIStyle(body){fontSize=34};title.normal.textColor=bright;heading=new GUIStyle(body){fontSize=24};heading.normal.textColor=new Color(.90f,.93f,.92f);small=new GUIStyle(body){fontSize=14};small.normal.textColor=muted;
            button=new GUIStyle(skin.button){font=font,fontSize=17,wordWrap=true,padding=new RectOffset(12,12,8,8),border=new RectOffset(4,4,4,4)};
            button.normal.background=Plate(12,3,new Color(.05f,.072f,.082f,.96f),new Color(.26f,.32f,.33f),Color.clear);button.normal.textColor=ink;
            button.hover.background=Plate(12,3,new Color(.09f,.10f,.10f,.98f),new Color(.78f,.56f,.26f),Color.clear);button.hover.textColor=bright;
            button.active.background=Plate(12,3,new Color(.24f,.17f,.08f),accent,Color.clear);button.active.textColor=Color.white;
            button.focused=button.normal;button.onNormal=button.normal;button.onHover=button.hover;button.onActive=button.active;
            buttonLit=new GUIStyle(button);buttonLit.normal.background=Plate(12,3,new Color(.13f,.10f,.06f,.98f),accent,Color.clear);buttonLit.normal.textColor=accent;buttonLit.focused=buttonLit.normal;
            box=new GUIStyle(skin.box){normal={background=Plate(16,4,face,edge,new Color(.40f,.47f,.48f))},border=new RectOffset(6,6,6,6),padding=new RectOffset(22,22,16,16)};
            consoleTitle=new GUIStyle(title){fontSize=30};
            boxWarn=new GUIStyle(box){normal={background=Plate(16,4,new Color(.06f,.05f,.035f,.93f),new Color(.45f,.34f,.18f),accent)}};
            hudCode=new GUIStyle(body){font=numeralsBold,fontSize=15,wordWrap=false,margin=new RectOffset(),padding=new RectOffset()};
            hudNumRight=new GUIStyle(hudCode){fontSize=28,alignment=TextAnchor.UpperRight};hudTemp=new GUIStyle(hudCode){fontSize=30};
            helmNum=new GUIStyle(heading){font=numeralsBold,fontSize=26,wordWrap=false};helmCode=new GUIStyle(small){font=numerals,fontSize=15,wordWrap=false};
            // CL-107 tables: grey small headers, Noto text cells, Barlow right-aligned figures; document code in ochre Barlow.
            tableHead=new GUIStyle(small){fontSize=13,wordWrap=false,alignment=TextAnchor.MiddleLeft,clipping=TextClipping.Clip,margin=new RectOffset(),padding=new RectOffset()};
            tableHeadRight=new GUIStyle(tableHead){alignment=TextAnchor.MiddleRight};
            // CL-110 deck map: fixed-size room names and captions (they never scale with the hull outline).
            mapLabel=new GUIStyle(body){fontSize=(int)MapLabelSize,wordWrap=false,alignment=TextAnchor.MiddleCenter,clipping=TextClipping.Clip,margin=new RectOffset(),padding=new RectOffset()};mapLabel.normal.textColor=new Color(.72f,.82f,.84f);
            mapCaption=new GUIStyle(tableHead){fontSize=13};
            cellText=new GUIStyle(body){fontSize=16,wordWrap=false,alignment=TextAnchor.MiddleLeft,clipping=TextClipping.Clip,margin=new RectOffset(),padding=new RectOffset()};
            cellNum=new GUIStyle(cellText){font=numeralsBold,fontSize=19,alignment=TextAnchor.MiddleRight};
            docCode=new GUIStyle(hudCode){alignment=TextAnchor.MiddleLeft};docCode.normal.textColor=accent;
            bigNum=new GUIStyle(helmNum){fontSize=34};bigNum.normal.textColor=bright;
            // CL-109 "逐光" warm: titles, journal and settled receipts only; actions stay ochre, data stays teal.
            warmHeading=new GUIStyle(heading);warmHeading.normal.textColor=warmDim;
            logEntry=new GUIStyle(small){fontSize=15,padding=new RectOffset(14,0,4,4)};logEntry.normal.textColor=new Color(.80f,.84f,.82f);
            glow=Radial(128,warm);
            // Same insets as before; no plate background — the strip draws its own translucent band (round 3 intent).
            helmBox=new GUIStyle(box){padding=new RectOffset(22,22,HelmInsetY,HelmInsetY)};helmBox.normal.background=null;
            field=new GUIStyle(skin.textField){font=font,fontSize=15,padding=new RectOffset(10,10,6,6),border=new RectOffset(4,4,4,4)};
            field.normal.background=button.normal.background;field.hover.background=button.normal.background;field.focused.background=button.hover.background;
            field.normal.textColor=field.hover.textColor=field.focused.textColor=ink;
            skin.settings.cursorColor=accent;skin.settings.selectionColor=new Color(accent.r,accent.g,accent.b,.35f);
            // Slider and scrollbars live in the skin because IMGUI resolves their thumbs by skin style name.
            var track=new Texture2D(4,6,TextureFormat.RGBA32,false){filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.DontSave};
            for(int y=0;y<6;y++)for(int x=0;x<4;x++)track.SetPixel(x,y,y==2||y==3?edge:Color.clear);track.Apply();textures.Add(track);
            skin.horizontalSlider.normal.background=track;skin.horizontalSlider.border=new RectOffset(2,2,0,0);skin.horizontalSlider.fixedHeight=16;
            var thumb=Plate(10,2,new Color(.55f,.40f,.18f),accent,Color.clear);
            foreach(var state in new[]{skin.horizontalSliderThumb.normal,skin.horizontalSliderThumb.hover,skin.horizontalSliderThumb.active})state.background=thumb;
            skin.horizontalSliderThumb.border=new RectOffset(3,3,3,3);skin.horizontalSliderThumb.fixedWidth=10;skin.horizontalSliderThumb.fixedHeight=16;
            var gutter=Plate(8,0,new Color(.03f,.045f,.055f,.75f),new Color(.03f,.045f,.055f,.75f),Color.clear);var grip=Plate(8,2,new Color(.26f,.31f,.32f),new Color(.36f,.42f,.43f),Color.clear);
            skin.verticalScrollbar.normal.background=gutter;skin.verticalScrollbar.border=new RectOffset(2,2,2,2);skin.verticalScrollbar.fixedWidth=8;
            skin.verticalScrollbarThumb.normal.background=grip;skin.verticalScrollbarThumb.border=new RectOffset(3,3,3,3);skin.verticalScrollbarThumb.fixedWidth=8;
            skin.horizontalScrollbar.normal.background=gutter;skin.horizontalScrollbar.border=new RectOffset(2,2,2,2);skin.horizontalScrollbar.fixedHeight=8;
            skin.horizontalScrollbarThumb.normal.background=grip;skin.horizontalScrollbarThumb.border=new RectOffset(3,3,3,3);skin.horizontalScrollbarThumb.fixedHeight=8;
            // CL-104 minimal HUD: unboxed shadowed text; menu items are text rows with an accent wash on hover.
            hudBody=new GUIStyle(body){margin=new RectOffset(),padding=new RectOffset()};hudSmall=new GUIStyle(hudBody){fontSize=14};
            hudSmallRight=new GUIStyle(hudSmall){alignment=TextAnchor.UpperRight};
            keycap=new GUIStyle(hudBody){font=numeralsBold,fontSize=17,alignment=TextAnchor.MiddleCenter,border=new RectOffset(4,4,4,4)};keycap.normal.background=button.hover.background;keycap.normal.textColor=accent;
            menuTitle=new GUIStyle(title){fontSize=56};menuTitle.normal.textColor=warm;
            var wash=Plate(16,0,new Color(.85f,.60f,.24f,.11f),new Color(.85f,.60f,.24f,.11f),accent);
            menuItem=new GUIStyle(body){fontSize=20,alignment=TextAnchor.MiddleLeft,padding=new RectOffset(20,12,10,10),margin=new RectOffset(0,0,2,2),border=new RectOffset(6,6,6,6)};
            menuItem.normal.textColor=ink;menuItem.hover.background=wash;menuItem.hover.textColor=bright;menuItem.active.background=wash;menuItem.active.textColor=Color.white;
            menuItemLit=new GUIStyle(menuItem);menuItemLit.normal.background=wash;menuItemLit.normal.textColor=accent;
        }
        // Unboxed HUD text sits on any scene brightness: a two-offset dark shadow and a lighter secondary colour keep it legible.
        static readonly Color hudMuted=new Color(.68f,.80f,.82f);
        void Shadow(Rect r,string text,GUIStyle style,Color color)
        {
            var old=style.normal.textColor;style.normal.textColor=new Color(0,0,0,.8f);
            GUI.Label(new Rect(r.x+1,r.y+1,r.width,r.height),text,style);GUI.Label(new Rect(r.x,r.y+1,r.width,r.height),text,style);GUI.Label(new Rect(r.x+1,r.y,r.width,r.height),text,style);
            style.normal.textColor=color;GUI.Label(r,text,style);style.normal.textColor=old;
        }
        float Line(float x,float y,float w,string text,GUIStyle style,Color color){float h=style.CalcHeight(new GUIContent(text),w);Shadow(new Rect(x,y,w,h),text,style,color);return y+h;}
        void Bar(Rect r,Color color){var old=GUI.color;GUI.color=color;GUI.DrawTexture(r,Texture2D.whiteTexture);GUI.color=old;}
        void Hud(float w,float h)
        {
            bool walking=!game.Player.External&&!game.Player.Seated;
            // Top left: hull mark, then where you are and what to do next; a thin bar anchors each block instead of a panel.
            float mark=hudCode.CalcSize(new GUIContent("K/01")).x;Shadow(new Rect(44,23,mark+4,20),"K/01",hudCode,accent);
            float y=Line(52+mark,24,420,"红隼 · "+game.Player.Region,hudSmall,hudMuted);
            if(walking){float top=y+4;y=Line(44,top,460,ObjectiveText(),hudBody,bright);y=Line(44,y,460,ObjectiveLocation(),hudSmall,hudMuted);Bar(new Rect(32,top+3,2,y-top-3),accent);}
            if(ColdChain.HasCargo(game.Session.Data))y=ColdGauge(y+16);
            // Top right: port and balance; numerals in Barlow, unit small.
            Line(w-484,24,452,game.Flight.Dock==""?"航行中 · 边境航线":"停靠 · "+Economy.PortNames[game.Flight.Dock],hudSmallRight,hudMuted);
            float cr=hudSmall.CalcSize(new GUIContent("CR")).x;Shadow(new Rect(w-32-cr,54,cr+2,20),"CR",hudSmall,hudMuted);
            Shadow(new Rect(w-484,40,452-cr-6,34),D.I(game.Session.Data,"credits").ToString("N0"),hudNumRight,bright);
            if(!walking||Panel!="")return;
            // Center: a dot, and a key-cap prompt only while something is in reach.
            Bar(new Rect(w*.5f-2,h*.5f-2,4,4),new Color(0,0,0,.5f));Bar(new Rect(w*.5f-1.5f,h*.5f-1.5f,3,3),new Color(.92f,.97f,.96f,.85f));
            if(game.Interaction!=""){
                string hint=game.InteractionHint,label=hint.StartsWith("E  ")?hint.Substring(3):hint;
                float lw=hudBody.CalcSize(new GUIContent(label)).x,x=w*.5f-(42+lw)*.5f,cy=h*.5f+48;
                Bar(new Rect(x-10,cy-6,lw+64,42),new Color(.012f,.016f,.02f,.48f));
                GUI.Label(new Rect(x,cy,30,30),"E",keycap);Shadow(new Rect(x+42,cy+3,lw+4,28),label,hudBody,bright);
            }
            Line(w-732,h-44,700,"Esc 菜单 · J 日志 · M 导览 · V 查看整船 · F 手电 · F8 报告问题",hudSmallRight,hudMuted);
        }
        void ScreenHint(float w,float h)
        {
            int count=StationActions(Panel).Take(5).Count();
            string keys=count==0?"E / Esc 离开":(count==1?"1":"1–"+count)+" 执行  ·  E / Esc 离开";
            if(game.Cargo.Busy)keys="装卸进行中，请稍候  ·  "+keys;
            float lw=hudBody.CalcSize(new GUIContent(keys)).x;Bar(new Rect(w*.5f-lw*.5f-16,h-104,lw+32,38),new Color(.012f,.016f,.02f,.48f));
            Shadow(new Rect(w*.5f-lw*.5f,h-98,lw+4,28),keys,hudBody,bright);
        }
        // CL-106 cold-chain instrument: 0–12°C scale with the 2–8°C safe band, live marker, readout and a 60 s trend.
        const float ScaleMax=12;
        readonly float[] temps=new float[60];int tempCount;float tempClock;
        void SampleCooling()
        {
            if(!game||game.Session==null)return;if(!ColdChain.HasCargo(game.Session.Data)){tempCount=0;return;}
            if(game.Paused)return;tempClock+=Time.unscaledDeltaTime;if(tempClock<1)return;tempClock=0;
            Array.Copy(temps,1,temps,0,temps.Length-1);temps[temps.Length-1]=(float)D.N(game.Session.Voyage,"temperature");tempCount=Mathf.Min(tempCount+1,temps.Length);
        }
        float ColdGauge(float top)
        {
            var s=game.Session;bool broken=ColdChain.Broken(s.Data);float t=(float)D.N(s.Voyage,"temperature");bool safe=t>=2&&t<=8;
            Color tone=broken||!safe?signal:teal;
            float y=Line(44,top,300,"冷链 · "+ColdChain.Status(s.Data),hudBody,tone);
            Rect bar=new Rect(44,y+8,300,10);float X(float c)=>bar.x+bar.width*Mathf.Clamp(c,0,ScaleMax)/ScaleMax;
            Bar(bar,new Color(graphite.r,graphite.g,graphite.b,.6f));Bar(new Rect(X(2),bar.y,X(8)-X(2),bar.height),new Color(teal.r,teal.g,teal.b,.28f));
            Bar(new Rect(bar.x,bar.y,bar.width,1),edge);Bar(new Rect(bar.x,bar.yMax-1,bar.width,1),edge);
            foreach(int c in new[]{0,2,4,6,8,10,12})Bar(new Rect(X(c)-.5f,bar.yMax,1,c==2||c==8?6:3),c==2||c==8?teal:muted);
            foreach(int c in new[]{2,8}){var g=new GUIContent(c.ToString());float gw=helmCode.CalcSize(g).x;Shadow(new Rect(X(c)-gw*.5f,bar.yMax+6,gw+2,18),c.ToString(),helmCode,hudMuted);}
            Bar(new Rect(X(t)-1.5f,bar.y-4,3,bar.height+8),new Color(0,0,0,.6f));Bar(new Rect(X(t)-1,bar.y-3,2,bar.height+6),tone);
            Shadow(new Rect(bar.xMax+14,bar.y-12,110,34),t.ToString("F1")+"°C",hudTemp,tone);
            string detail="品质 "+CoolingQuality().ToString("F1")+"%"+(D.B(s.Voyage,"backup_on")?" · 保冷剩余 "+D.N(s.Voyage,"backup_left").ToString("F0")+" 秒":"")+(broken?" · 可离席维修":"");
            y=Line(44,bar.yMax+24,420,detail,hudSmall,hudMuted);
            // Trend: one dot per second, dashed 8°C limit line; samples are UI-only and never saved.
            Rect trend=new Rect(44,y+6,300,24);for(float x=trend.x;x<trend.xMax;x+=8)Bar(new Rect(x,trend.y+trend.height*(1-8/ScaleMax),4,1),new Color(signal.r,signal.g,signal.b,.55f));
            for(int i=0;i<tempCount;i++){float v=temps[temps.Length-tempCount+i];float px=trend.x+trend.width*(temps.Length-tempCount+i)/(temps.Length-1f);float py=trend.y+trend.height*(1-Mathf.Clamp(v,0,ScaleMax)/ScaleMax);Bar(new Rect(px-1,py-1,2.5f,2.5f),v>8||v<2?signal:teal);}
            Bar(new Rect(32,top+3,2,trend.yMax-top-3),tone);
            return trend.yMax;
        }
        bool MenuItem(string text,bool enabled=true,bool lit=false){bool was=GUI.enabled;GUI.enabled=was&&enabled;bool clicked=GUILayout.Button(text,lit?menuItemLit:menuItem,GUILayout.MinHeight(46));GUI.enabled=was;return clicked;}
        void Label(string text,GUIStyle style=null)=>GUILayout.Label(text,style??body);
        bool Button(string text,bool enabled=true,float width=0,bool lit=false){bool was=GUI.enabled;GUI.enabled=was&&enabled;var style=lit?buttonLit:button;bool clicked=width>0?GUILayout.Button(text,style,GUILayout.Width(width),GUILayout.MinHeight(40)):GUILayout.Button(text,style,GUILayout.MinHeight(40));GUI.enabled=was;return clicked;}
        void Rule(){var rect=GUILayoutUtility.GetRect(1,2,GUILayout.ExpandWidth(true));var old=GUI.color;GUI.color=edge;GUI.DrawTexture(new Rect(rect.x,rect.y+1,rect.width,1),Texture2D.whiteTexture);GUI.color=accent;GUI.DrawTexture(new Rect(rect.x,rect.y,Mathf.Min(56,rect.width),2),Texture2D.whiteTexture);GUI.color=old;GUILayout.Space(12);}
        void Shade(float w,float h,float alpha){var old=GUI.color;GUI.color=new Color(.01f,.02f,.03f,alpha);GUI.DrawTexture(new Rect(0,0,w,h),Texture2D.whiteTexture);GUI.color=old;}
        void OnGUI()
        {
            if(game==null||game.Session==null)return;Styles();GUI.skin=skin;RefreshText();float scale=Scale(new Vector2(Screen.width,Screen.height));GUI.matrix=Matrix4x4.Scale(new Vector3(scale,scale,1));float width=Screen.width/scale,height=Screen.height/scale;canvasSize=new Vector2(width,height);
            if(ReportOpen&&!reportCapturePending){ReportWindow(width,height);return;}
            if(game.Paused&&!ReportOpen){Shade(width,height,.55f);Menu(width,height);return;}
            bool enabled=GUI.enabled;GUI.enabled=enabled&&Panel==""&&!ReportOpen;
            Hud(width,height);
            if(ServicesOpen)Services(width,height);else if(game.Player.External||game.Player.Seated)Helm(width,height);
            GUI.enabled=enabled&&!ReportOpen;
            if(OnScreen)ScreenHint(width,height);else if(Panel!="")PanelConsole(width,height);
            // Notices stay on top of every layer, including the full-screen console.
            if(Time.unscaledTime<game.MessageUntil){GUILayout.BeginArea(ToastBounds(new Vector2(width,height)),boxWarn);toastScroll=GUILayout.BeginScrollView(toastScroll);Label(game.Message);GUILayout.EndScrollView();GUILayout.EndArea();}
            GUI.enabled=enabled;
        }
        void Menu(float w,float h)
        {
            // CL-104: left column over the dimmed scene instead of a centred box; same entries and actions.
            Bar(new Rect(0,0,560,h),new Color(.016f,.022f,.027f,.88f));Bar(new Rect(560,0,1,h),new Color(accent.r,accent.g,accent.b,.6f));
            var tint=GUI.color;GUI.color=new Color(1,1,1,.30f);GUI.DrawTexture(new Rect(-90,-150,560,560),glow);GUI.color=tint;
            GUILayout.BeginArea(new Rect(72,64,440,h-128));menuScroll=GUILayout.BeginScrollView(menuScroll);Label("逐光",menuTitle);Label("边境航线",warmHeading);Label("一艘船，一条通向远方的航线。",small);GUILayout.Space(22);Rule();
            if(MenuItem(game.Started?"继续航程":game.Session.ReadOnly?"进入（存档受保护，只读查看）":"启程",true,true))game.Resume();
            if(game.Started&&MenuItem("回到安全位置")){game.Player.ResetSafePosition();game.Flight.SuspendManual();game.Resume();}
            if(MenuItem("报告问题 · F8"))OpenReport();
            if(lastReportSummary!=""&&MenuItem("复制上次报告信息"))GUIUtility.systemCopyBuffer=lastReportSummary;
            if(MenuItem("退出游戏"))game.Quit();
            if(game.ExitSaveFailed){Label("保存失败。放弃后将从上次保存的位置继续。",small);if(MenuItem("重试保存并退出"))game.Quit();if(MenuItem("放弃未保存进度并退出"))game.QuitWithoutSaving();}
            GUILayout.Space(22);Label("鼠标灵敏度  "+game.Player.LookSensitivity.ToString("F1"),small);
            game.Player.LookSensitivity=GUILayout.HorizontalSlider(game.Player.LookSensitivity,.7f,3.5f);
            GUILayout.Space(14);Label("V 双视角 · E 交互 · M 导览 · J 日志 · Esc 暂停",small);
            Label("C / R 自动航行 · X 停船；可选 W/S 调速、A/D 转向、↑↓ 俯仰",small);
            if(!game.Started){GUILayout.Space(20);Label("导入旧版进度（可选）",small);importPath=GUILayout.TextField(importPath,field,GUILayout.Height(32));if(Button("从所填文件导入",!string.IsNullOrWhiteSpace(importPath)))game.Import(importPath.Trim());Label("仅在你点击导入时读取所选文件；不会覆盖已有 Unity 进度。",small);}
            if(!string.IsNullOrEmpty(game.Save.Warning))Label(game.Save.Warning);if(Time.unscaledTime<game.MessageUntil)Label(game.Message);GUILayout.EndScrollView();GUILayout.EndArea();
        }
        void Helm(float w,float h)
        {
            var s=game.Session;var e=s.EconomyData;bool docked=game.Flight.Dock!="";Rect area=HelmBounds(new Vector2(w,h));
            // HUD-style strip (translucent band) with the route line as its top edge; same size, insets and column widths.
            Bar(area,new Color(.016f,.022f,.026f,.62f));RouteLine(area);
            GUILayout.BeginArea(area,helmBox);GUILayout.BeginHorizontal();
            Column("目的地",Economy.PortNames[game.Flight.Destination],270);CargoColumn(210);
            Column("预计净收益",ExpectedIncome().ToString("N0")+" CR",240,helmNum);Column("航行状态",game.Cargo.Busy?game.Cargo.Status:game.Flight.Status,260);GUILayout.EndHorizontal();
            GUILayout.Space(HelmRowGap);GUILayout.BeginHorizontal();
            if(Button("前往目的地",game.Flight.CanTravel&&!game.Cargo.Busy&&!game.Flight.Cruise&&!game.Flight.Docking,180))RunHelmAction(()=>game.Travel());
            if(s.Allowed("accept")){if(Button("接取委托",docked&&!game.Cargo.Busy,150))RunHelmAction(()=>game.Act("accept"));}
            else if(s.Allowed("load")){if(Button("一键装货",docked&&!game.Cargo.Busy,150))RunHelmAction(()=>game.Act("load"));}
            else if(s.Allowed("test")){if(Button("启动自检",!game.Cargo.Busy,150))RunHelmAction(()=>game.Act("test"));}
            else if(s.Allowed("release")){if(Button("签发许可",!game.Cargo.Busy,150))RunHelmAction(()=>game.Act("release"));}
            else if(s.Allowed("deliver")){if(Button("卸货并结算",!game.Cargo.Busy,180))RunHelmAction(()=>game.Act("deliver"));}
            else if(s.Allowed("next")){if(Button("查看新单",!game.Cargo.Busy,150))RunHelmAction(()=>game.Act("next"));}
            if(docked&&Button("站点服务",true,180,true))expanded=true;
            if(Button(game.Player.External?"进入船内 · V":"查看整船 · V",true,180))RunHelmAction(()=>game.Player.SetExternal(!game.Player.External));
            GUILayout.FlexibleSpace();if(game.Flight.Dock==""){Label(game.Flight.Speed.ToString("F0")+" m/s · "+(game.Flight.Distance/1000).ToString("F1")+" km",helmCode);if(Button("停车",true,80))RunHelmAction(()=>game.Flight.Stop());}GUILayout.EndHorizontal();
            GUILayout.EndArea();
        }
        // Route line (planned in the v0.22 helm spec): origin → destination progress in ochre along the strip's top edge.
        public float RouteProgress()
        {
            var f=game.Flight;if(f.Dock!="")return f.Dock==f.Destination?1:0;
            if(!GameSession.Ports.ContainsKey(f.MarketPort)||!GameSession.Ports.ContainsKey(f.Destination))return 0;
            float total=Vector3.Distance(FlightController.Point(f.MarketPort),FlightController.Point(f.Destination));
            return total<1?0:Mathf.Clamp01(1-f.Distance/total);
        }
        void RouteLine(Rect area)
        {
            var f=game.Flight;float p=RouteProgress();
            Bar(new Rect(area.x,area.y,area.width,2),edge);Bar(new Rect(area.x,area.y,area.width*p,2),accent);
            Bar(new Rect(area.x+area.width*p-3,area.y-3,6,8),accent);
            string from=Economy.PortNames.TryGetValue(f.MarketPort,out var a)?a:"",to=Economy.PortNames[f.Destination];
            Line(area.x,area.y-22,300,from,hudSmall,hudMuted);Line(area.xMax-300,area.y-22,300,(p*100).ToString("F0")+"% · "+to,hudSmallRight,hudMuted);
        }
        // Cargo rack: one cell per unit, grouped by installed bay (8/8/4/8/4 → 24/28/32 with upgrades), filled ochre.
        void CargoColumn(float width)
        {
            var e=game.Session.EconomyData;int level=Economy.Level(e,"hold");var bays=Enumerable.Range(0,5).Where(i=>(i!=2||level>=1)&&(i!=4||level>=2)).ToList();
            int seated=bays.Sum(i=>game.Cargo.SeatedUnits(i)),capacity=bays.Sum(i=>CargoStandard.BayCapacity[i]);
            // Count rides in the caption so the rack can use the whole column without touching the next column's figures.
            GUILayout.BeginVertical(GUILayout.Width(width));Label("货物 · "+seated+" / "+capacity+" U",small);
            Rect r=GUILayoutUtility.GetRect(width-12,30);
            float rack=r.width,gap=5,cell=(rack-gap*(bays.Count-1))/capacity,x=r.x;
            foreach(int i in bays){int n=CargoStandard.BayCapacity[i],full=game.Cargo.SeatedUnits(i);
                for(int u=0;u<n;u++){var c=new Rect(x+u*cell+.5f,r.y+8,Mathf.Max(1,cell-1.5f),14);if(u<full)Bar(c,accent);else{Bar(new Rect(c.x,c.y,c.width,1),edge);Bar(new Rect(c.x,c.yMax-1,c.width,1),edge);Bar(new Rect(c.x,c.y,1,c.height),edge);}}
                x+=n*cell+gap;}
            GUILayout.EndVertical();
        }
        static readonly string[][] ServiceTabs={new[]{"orders","委托与航线"},new[]{"market","货物市场"},new[]{"upgrades","飞船改装"},new[]{"ledger","货单与账目"}};
        static readonly string[][] LogTabs={new[]{"journal","航行日志"},new[]{"map","舰内导览"}};
        // Left rail (same text rows as the pause menu, active tab lit, close at the bottom); right title and scrolling body.
        void ShipConsole(float w,float h,string title,string[] facts,string[][] tabs,string active,Action<string> select,string closeLabel,Action close,Action body,bool warmTitle=false)
        {
            var titleColor=consoleTitle.normal.textColor;if(warmTitle)consoleTitle.normal.textColor=warm;
            Bar(new Rect(0,0,w,h),new Color(.014f,.019f,.023f,.95f));Bar(new Rect(0,0,RailWidth,h),new Color(.026f,.034f,.040f,.97f));Bar(new Rect(RailWidth,0,1,h),new Color(accent.r,accent.g,accent.b,.6f));
            GUILayout.BeginArea(new Rect(32,40,RailWidth-56,h-80));Label(title,heading);foreach(string fact in facts)Label(fact,small);GUILayout.Space(16);Rule();
            foreach(var t in tabs)if(MenuItem(t[1],true,t[0]==active))select(t[0]);
            GUILayout.FlexibleSpace();if(MenuItem(closeLabel))close();GUILayout.EndArea();
            var current=tabs.FirstOrDefault(t=>t[0]==active);
            GUILayout.BeginArea(new Rect(ConsoleContentX,40,w-ConsoleContentX-48,h-80));Label(current!=null?current[1]:title,consoleTitle);Rule();
            consoleTitle.normal.textColor=titleColor;
            scroll=GUILayout.BeginScrollView(scroll);body();GUILayout.EndScrollView();GUILayout.EndArea();
        }
        void Services(float w,float h)
        {
            var e=game.Session.EconomyData;
            ShipConsole(w,h,"站点服务",new[]{Economy.PortNames[game.Flight.Dock]+" → "+Economy.PortNames[game.Flight.Destination],"货物 "+Enumerable.Range(0,5).Sum(i=>game.Cargo.SeatedUnits(i))+" / "+Economy.Capacity(e)+" U","账户 "+D.I(game.Session.Data,"credits").ToString("N0")+" CR"},
                ServiceTabs,tab,t=>{tab=t;scroll=Vector2.zero;},"收起站点服务 · Esc",CloseServices,
                ()=>{if(tab=="orders")Orders();else if(tab=="market")Market();else if(tab=="ledger")CargoAndLedger();else Upgrades();});
        }
        void PanelConsole(float w,float h)
        {
            bool log=Panel=="journal"||Panel=="map"||Panel=="crew";
            ShipConsole(w,h,log?"船务记录":StationName(Panel),new[]{game.Player.Region+" · K/01",ObjectiveText()},log?LogTabs:new[]{new[]{Panel,StationName(Panel)}},Panel=="crew"?"journal":Panel,
                t=>{if(t!=Panel)OpenPanel(t);},"关闭 · Esc",ClosePanel,PanelBody,log);
        }
        void Column(string caption,string text,float width,GUIStyle value=null){GUILayout.BeginVertical(GUILayout.Width(width));Label(caption,small);Label(text,value??heading);GUILayout.EndVertical();}
        void Orders()
        {
            var s=game.Session;DocHeader("航线","","自由航次可直接选择目的地");GUILayout.BeginHorizontal();foreach(string port in Economy.Stations(s.EconomyData))if(port!=game.Flight.Dock&&Button(Economy.PortNames[port],s.FreeFlight&&!game.Cargo.Busy,180,port==game.Flight.Destination))RunHelmAction(()=>game.ChooseDestination(port));GUILayout.EndHorizontal();
            // CL-107: contracts as one table row each; the select button sits in its own column. Same eligibility and action as before.
            GUILayout.Space(14);DocHeader("委托","","上限已扣服务费 · 货损与换泵另计");
            var w=new[]{220f,90,110,150,150,130,110};var num=new[]{false,true,false,true,false,false,false};
            TableRow(w,new[]{"委托","货量 U","温控","净收入上限","货位","目的地",""},num,true);int row=0;
            foreach(var order in Economy.Orders){if(order.Key=="greenhouse"&&!Greenhouse.Offer(s.Data)&&D.S(s.Data,"order_key")!="greenhouse")continue;var detail=(Map)order.Value;var offer=Economy.Offer(order.Key,Economy.Units(s.EconomyData),Economy.Capacity(s.EconomyData));
                bool current=D.S(s.Data,"order_key")==order.Key,cold=D.B(offer,"cold");int shortfall=D.I(offer,"shortfall");
                var r=TableRow(w,new[]{D.S(detail,"name"),D.I(offer,"units").ToString(),cold?"冷藏 2–8°C":"常温",D.I(offer,"maximum").ToString("N0")+" CR",shortfall>0?"还缺 "+shortfall+" U":"余舱 "+D.I(offer,"free")+" U",Economy.PortNames[order.Key=="greenhouse"?"meadow":game.Flight.Destination],""},num,false,current,row++,
                    new[]{default(Color),default(Color),cold?teal:default(Color),default(Color),shortfall>0?signal:default(Color),default(Color),default(Color)});
                if(RectButton(new Rect(r.xMax-w[6]+6,r.y+2,w[6]-12,r.height-4),current?"已选":"选择",s.Stage=="available"&&!game.Cargo.Busy&&!s.ReadOnly))RunHelmAction(()=>game.SelectOrder(order.Key));}
            Label("委托无需本金 · 上限已扣服务费，货损与换泵另计",small);
            if(s.EconomyData.ContainsKey("frontier")){var frontier=D.Map(s.EconomyData,"frontier");Label("麦穗站 · "+(D.S(frontier,"phase")=="shortage"?"温室减产，缺工程配件":D.S(frontier,"phase")=="restoring"?"补给已到，温室修复中":"温室已恢复生产"),small);}
        }
        void Market()
        {
            var s=game.Session;MarketOverview();GUILayout.Space(14);
            // Order slip: selected good, quantity stepper, preview buttons; then the quote as a document with the total as the big figure.
            DocHeader("交易","",Economy.Names[good]+" · 在船 "+D.I(D.Map(D.Map(s.EconomyData,"hold"),good),"units")+" U · "+Economy.Availability(s.EconomyData,game.Flight.Dock,good));
            GUILayout.BeginHorizontal();
            if(Button("−",qty>1,45))SelectTradeQuantity(qty-1);GUILayout.Label(qty+" U",helmNum,GUILayout.Width(70));if(Button("+",qty<32,45))SelectTradeQuantity(qty+1);GUILayout.Space(20);
            if(Button("预览买入",!game.Cargo.Busy,145))tradeQuote=s.Quote(good,qty,true);if(Button("预览卖出",!game.Cargo.Busy,145))tradeQuote=s.Quote(good,qty,false);GUILayout.EndHorizontal();
            if(tradeQuote!=null){if(D.B(tradeQuote,"ok")){
                bool buying=D.B(tradeQuote,"buying");int profit=D.I(tradeQuote,"profit");GUILayout.Space(10);
                DocHeader("报价单","",(buying?"买入 ":"卖出 ")+D.I(tradeQuote,"qty")+" U "+Economy.Names[D.S(tradeQuote,"good")]);
                GUILayout.BeginHorizontal();GUILayout.BeginVertical(GUILayout.Width(220));Label(buying?"应付":"应收",small);GUILayout.Label(D.I(tradeQuote,"total").ToString("N0")+" CR",bigNum);GUILayout.EndVertical();
                GUILayout.BeginVertical(GUILayout.Width(260));Label(buying?(D.S(tradeQuote,"good")=="medicine"?"新货预估差价（完好品质）":"到站预估差价"):"成交后利润",small);
                var old=bigNum.normal.textColor;bigNum.normal.textColor=profit>=0?teal:signal;GUILayout.Label(Signed(profit)+" CR",bigNum);bigNum.normal.textColor=old;GUILayout.EndVertical();GUILayout.EndHorizontal();
                Label("维修另计"+(D.S(tradeQuote,"good")=="medicine"?" · 超温会折价":"")+" · "+QuoteDetail(tradeQuote),small);
                if(Button("确认交易",!game.Cargo.Busy,180,true)){RunHelmAction(()=>game.Trade(tradeQuote));tradeQuote=null;}}else Label(D.S(tradeQuote,"message"));}
        }
        void Upgrades()
        {
            var s=game.Session;DocHeader("改装","","升级不恢复已损品质");
            var w=new[]{220f,90,480,110};var num=new[]{false,true,false,false};TableRow(w,new[]{"系统","等级","下一级效果",""},num,true);int row=0;
            foreach(string key in Economy.Upgrades.Keys){int level=Economy.Level(s.EconomyData,key);
                var r=TableRow(w,new[]{D.S(D.Map(Economy.Upgrades,key),"name"),"Mk."+level,Economy.UpgradeGain(key,level),""},num,false,false,row++);
                if(RectButton(new Rect(r.xMax-w[3]+6,r.y+2,w[3]-12,r.height-4),"预览",!game.Cargo.Busy))upgradeQuote=s.UpgradeQuote(key);}
            if(upgradeQuote!=null){if(D.B(upgradeQuote,"ok")){GUILayout.Space(10);DocHeader("改装报价","","");Label("安装价格",small);GUILayout.Label(D.I(upgradeQuote,"price").ToString("N0")+" CR",bigNum);if(Button("确认安装",!game.Cargo.Busy,180,true)){RunHelmAction(()=>game.Upgrade(upgradeQuote));upgradeQuote=null;}}else Label(D.S(upgradeQuote,"message"));}
        }
        public static string StationName(string id)=>id=="cargo"?"装卸与冷藏":id=="engineering"?"系统诊断":id=="pump"?"冷却泵组":id=="equipment"?"备件柜":id=="life"?"生命保障":id=="crew"?"值班日志":id=="contracts"?"委托终端":id=="map"?"舰内导览":id=="bridge"?"驾驶舱":id=="observation"?"接驳通信":"航行日志";
        public IEnumerable<string> StationActions(string station)
        {
            foreach(string action in ActionNames.Keys){
                bool belongs=station=="engineering"&&new[]{"diagnose","isolate","retest","restart_fan","power"}.Contains(action)||station=="pump"&&action=="replace"||station=="equipment"&&action=="spare"||station=="cargo"&&new[]{"backup","cold_prepare","load","secure","deliver"}.Contains(action)||station=="life"&&action=="life";
                if(D.B(game.Session.Voyage,"legacy"))belongs|=station=="bridge"&&new[]{"test","release","deliver"}.Contains(action)||station=="observation"&&new[]{"dispatch","deliver"}.Contains(action)||station=="contracts"&&new[]{"accept","settle","next","deliver"}.Contains(action)||station=="cargo"&&action=="handover";
                if(belongs&&game.Session.Allowed(action))yield return action;
            }
        }
        public string RepairHint()
        {
            var s=game.Session;bool legacy=s.Stage=="fault";
            if(!ColdChain.Broken(s.Data)&&!legacy)return "设备运行正常。";
            int step=D.I(legacy?s.Data:s.Voyage,legacy?"fault_step":"step");
            if(step==0)return "维修区 · 前往系统诊断台。";
            if(D.S(s.Voyage,"event")=="fan")return "系统诊断台 · 复位风机。";
            if(step==1)return "系统诊断台 · 先隔离回路。";
            if(step==2)return D.B(s.Data,"spare")?"冷却泵组 · 更换泵芯。":"生活区备件柜 · 领取泵芯。";
            return "系统诊断台 · 恢复供电并复测。";
        }
        void PanelBody()
        {
            if(Panel=="journal"||Panel=="crew"){Label(ObjectiveText());CargoAndLedger();GUILayout.Space(18);DocHeader(game.Flight.Dock==""?"出发站行情":"本站行情","",game.Flight.Dock==""?"只读":"");MarketTable(game.Flight.MarketPort,false);GUILayout.Space(18);DocHeader("航行记录","K/01","最近 20 条",warm);
                // Logbook entries: a short warm mark per line; the journal text itself is unchanged.
                foreach(string line in D.List(game.Session.Data,"journal").Cast<string>().Reverse().Take(20)){var r=GUILayoutUtility.GetRect(new GUIContent(line),logEntry,GUILayout.ExpandWidth(true));Bar(new Rect(r.x,r.y+6,2,Mathf.Max(4,r.height-12)),new Color(warm.r,warm.g,warm.b,.7f));GUI.Label(r,line,logEntry);}}
            else if(Panel=="map"){Label(ObjectiveText());Label(ObjectiveLocation(),small);GUILayout.Space(24);var view=MapViewport(canvasSize);DeckMap(GUILayoutUtility.GetRect(view.x,view.y,GUILayout.Width(view.x),GUILayout.Height(view.y)));DrawMapLegend();}
            else if(Panel=="contracts"&&!D.B(game.Session.Voyage,"legacy")){Label("停靠服务可在整船驾驶界面办理。",body);if(Button("打开驾驶界面")){ClosePanel();game.Player.SetExternal(true);expanded=true;}}
            else{
                Label(TerminalText(Panel));if(ColdChain.HasCargo(game.Session.Data))Label(CoolingText()+"\n应急保冷剩余 "+D.N(game.Session.Voyage,"backup_left").ToString("F0")+" 秒",small);
                foreach(string action in StationActions(Panel))if(Button(ActionNames[action],!game.Cargo.Busy))game.Act(action,Panel);
                Label(RepairHint(),small);
                string decision=CoolingDecision();if(decision!="")Label(decision,small);
            }
        }
        void OnDestroy(){if(reportImage)Destroy(reportImage);foreach(var t in textures)if(t)Destroy(t);if(skin)Destroy(skin);}
    }
}

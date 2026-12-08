using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.Presentation;
using Wayfarer.UI;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    public sealed class GameRoot:MonoBehaviour
    {
        public Transform Ship,World,Stars,Fixtures;
        public ShipPresentation Mechanism;
        public CargoPresentation Cargo;
        public PlayerController Player;
        public GameUI UI;
        public GameSession Session {get;private set;}
        public FlightController Flight {get;private set;}
        public SaveStore Save {get;private set;}
        public bool Paused {get;private set;}=true;
        public bool InputBlocked=>Paused||(UI&&UI.ReportOpen);
        public bool Started {get;private set;}
        public bool ExitSaveFailed {get;private set;}
        bool discardOnQuit;
        public string Message {get;private set;}="";
        public float MessageUntil;
        public string Interaction {get;private set;}="";
        public bool ManualEmergency {get;private set;}
        public bool EmergencyLocked=>Session.Stage=="fault"||ColdChain.Broken(Session.Data);
        public bool EmergencyLighting=>ManualEmergency||EmergencyLocked&&(D.B(Session.Voyage,"legacy")||Flight.Dock=="");
        public string InteractionHint=>Interaction=="interior"?"E  进入船内":Interaction=="stand"?"E  离开驾驶位":Interaction=="seat"?"E  坐入驾驶位":Interaction=="power"?"E  切换应急 / 正常照明":Interaction==""?"":"E  "+GameUI.StationName(Interaction);
        readonly Dictionary<string,Transform> worldNodes=new Dictionary<string,Transform>();
        readonly Dictionary<string,Vector3> gateRest=new Dictionary<string,Vector3>();
        readonly Dictionary<string,float> apertures=new Dictionary<string,float>();
        float uiClock;
        CabinStatusPresentation cabinStatus;
        // Flight advances at the fixed step; the world is drawn between the last two states.
        Vector3 renderFrom;Quaternion rotationFrom=Quaternion.identity;
        public static readonly Dictionary<string,Vector3> Stations=new Dictionary<string,Vector3>{{"contracts",new Vector3(-1.15f,0,-.65f)},{"cargo",new Vector3(0,0,-3.1f)},{"life",new Vector3(1.5f,0,3)},{"equipment",new Vector3(1.6f,0,-1)},{"engineering",new Vector3(1.05f,0,-8.35f)},{"pump",new Vector3(-1.05f,0,-8.35f)},{"crew",new Vector3(-1.3f,0,2.3f)},{"bridge",new Vector3(1.4f,0,6.2f)},{"observation",new Vector3(0,0,-6.65f)}};
        static readonly Dictionary<string,string[]> Actions=new Dictionary<string,string[]>{{"contracts",new[]{"accept","load","deliver","settle","next"}},{"cargo",new[]{"load","secure","cold_prepare","backup","deliver","handover"}},{"life",new[]{"life"}},{"equipment",new[]{"spare"}},{"engineering",new[]{"power","diagnose","restart_fan","isolate","retest"}},{"pump",new[]{"replace"}},{"bridge",new[]{"test","release","deliver"}},{"observation",new[]{"dispatch","deliver"}}};
        void Start()
        {
            if(UnityEngine.Application.isBatchMode){enabled=false;RuntimeVerification.Begin(this);return;}
            Initialize(Path.Combine(UnityEngine.Application.persistentDataPath,"campaign-unity.json"));
        }
        internal void Initialize(string savePath)
        {
            if(!Ship||!World||!Mechanism||!Cargo||!Player||!UI){enabled=false;Debug.LogError("Game scene is missing migration bindings.");return;}
            RenderSettings.skybox=null;RenderSettings.fog=false;RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor=new Color(.14f,.19f,.23f);RenderSettings.ambientEquatorColor=new Color(.08f,.11f,.13f);RenderSettings.ambientGroundColor=new Color(.035f,.04f,.05f);QualitySettings.shadowDistance=120;
            // Editor play testing uses its own Unity campaign; never searches the Godot data directory.
            Save=new SaveStore(savePath);Session=new GameSession(Save.Load(),Save.Persist,new System.Random()){ReadOnly=Save.ReadOnly};
            Flight=new FlightController(Session);Flight.Notice+=Notify;Session.Notice+=Notify;
            Mechanism.Bind(Ship);Player.Initialize();Mechanism.Player=Player.transform;
            if(Mechanism.Motion.ContainsKey("collisionLayers"))foreach(Map item in D.List(Mechanism.Motion,"collisionLayers")){var t=Mechanism.Resolve(D.S(item,"id"));if(t&&D.I(item,"layer")==16)t.gameObject.layer=8;}
            // The fifth upgraded tray is a runtime fixture, not part of the old base prefab.
            if(Fixtures){var extra=Fixtures.Find("UpperCargoRight");if(extra)extra.gameObject.SetActive(false);}
            Cargo.Bind(Ship,Mechanism);Cargo.Player=Player.transform;Cargo.Sync(Session.Data);Session.Changed+=RefreshUpgrades;
            foreach(var p in World.GetComponentsInChildren<ShipPart>(true))worldNodes[p.sourceId]=p.transform;
            foreach(Map h in D.List(Mechanism.Motion,"hangars")){foreach(string id in D.List(h,"leaves"))gateRest[id]=worldNodes[id].localPosition;apertures[D.S(h,"port")]=0;}
            Mechanism.SetDocked(Flight.Dock!="",true);RefreshUpgrades();HoldInterpolation();UpdateWorld();UI.Initialize(this);Notify(Save.Warning);QualitySettings.vSyncCount=1;UnityEngine.Application.targetFrameRate=60;
            var instruments=gameObject.AddComponent<InstrumentPresentation>();instruments.font=UI.font;instruments.Bind(this);
            cabinStatus=gameObject.AddComponent<CabinStatusPresentation>();cabinStatus.Bind(this);UpdateLanding(true);
            var reflections=gameObject.AddComponent<CabinReflections>();reflections.Bind(this);
            // Before typography binds: terminal screen rows join the depth-tested world-label set.
            var terminals=gameObject.AddComponent<TerminalScreenPresentation>();terminals.font=UI.font;terminals.Bind(this);
            var typography=gameObject.AddComponent<WorldTextPresentation>();typography.Bind(transform);
        }
        void RefreshUpgrades(){Mechanism.SetUpgrades(Economy.Level(Session.EconomyData,"hold"),Economy.Level(Session.EconomyData,"insulation"),Economy.Level(Session.EconomyData,"reliability"));}
        public void Notify(string message){if(string.IsNullOrEmpty(message))return;Message=message;MessageUntil=Time.unscaledTime+8;}
        // A protected (newer or unverifiable) campaign still opens for viewing, as in Godot;
        // every write is refused by the session, and the file itself is never touched.
        public void Resume(){if(UI.ReportOpen)return;Started=true;Paused=false;UI.ClosePanel();Player.InputEnabled=true;Player.ApplyCursor();if(Session.ReadOnly)Notify(Save.Warning+" 当前只能查看，进度不会保存。");}
        public void Pause(){Paused=true;Flight.SuspendManual();HoldInterpolation();Player.InputEnabled=false;Player.ApplyCursor(false);if(Started&&!Session.ReadOnly&&!Flight.Checkpoint())Notify(Save.Warning);}
        public void TogglePause(){if(Paused)Resume();else Pause();}
        public void Import(string path){if(Started)return;var data=Save.ImportLegacy(path);if(data==null){Notify(Save.Warning);return;}Session=new GameSession(data,Save.Persist,new System.Random());Flight=new FlightController(Session);Flight.Notice+=Notify;Session.Notice+=Notify;Session.Changed+=RefreshUpgrades;Cargo.Finish(data);Mechanism.SetDocked(Flight.Dock!="",true);RefreshUpgrades();UpdateLanding(true);cabinStatus.Tick(0);HoldInterpolation();UpdateWorld();Notify("旧版进度已导入 Unity，原文件未改动。");}
        void Update()
        {
            if(Session==null)return;
            if(UI.ReportOpen){if(Input.GetKeyDown(KeyCode.Escape))UI.CloseReport();return;}
            if(Input.GetKeyDown(KeyCode.F8)){UI.OpenReport();return;}
            if(Input.GetKeyDown(KeyCode.Escape)){if(UI.Panel!="")UI.ClosePanel();else if(UI.ServicesOpen)UI.CloseServices();else TogglePause();}
            if(Paused)return;
            if(Input.GetKeyDown(KeyCode.F12))CaptureScreenshot();
            if(Input.GetKeyDown(KeyCode.J))UI.TogglePanel("journal");
            if(Input.GetKeyDown(KeyCode.M))UI.TogglePanel("map");
            Player.InputEnabled=UI.Panel=="";Player.LookEnabled=!UI.Hovering;
            if(UI.Panel==""){
                if(Input.GetKeyDown(KeyCode.V)){Player.SetExternal(!Player.External);UI.ClosePanel();}
                if(Input.GetKeyDown(KeyCode.C)||Input.GetKeyDown(KeyCode.R))Travel();
                if(Input.GetKeyDown(KeyCode.X)&&(Player.External||Player.Seated))Flight.Stop();
            }
            // One owner for E: a terminal close must not be followed by a second listener reopening it.
            if(Input.GetKeyDown(KeyCode.E))HandleInteractKey();
            Player.Tick(Time.deltaTime);UpdateInteraction();
            SimulatePresentation(Time.deltaTime,Mathf.Clamp01((Time.time-Time.fixedTime)/Time.fixedDeltaTime));
            uiClock+=Time.deltaTime;if(uiClock>.2f){uiClock=0;UI.RefreshText();}
        }
        void FixedUpdate()
        {
            var input=Vector3.zero;
            if(Session!=null&&!InputBlocked&&UI.Panel==""&&(Player.External||Player.Seated)){
                input=new Vector3((Input.GetKey(KeyCode.A)?1:0)-(Input.GetKey(KeyCode.D)?1:0),(Input.GetKey(KeyCode.UpArrow)?1:0)-(Input.GetKey(KeyCode.DownArrow)?1:0),(Input.GetKey(KeyCode.W)?1:0)-(Input.GetKey(KeyCode.S)?1:0));
            }
            FixedStep(Time.fixedDeltaTime,input);
        }
        // Like Godot flight.blocked(): an open journal, deck map or station terminal holds the
        // voyage and cold-chain clock; gates and cargo animation keep running in Update.
        internal void FixedStep(float dt,Vector3 manual=default){if(Session==null||InputBlocked)return;if(UI.Panel!=""){Flight.SuspendManual();HoldInterpolation();return;}SimulateFlight(dt,manual);}
        // The same presentation step is used by the client and nographics checks:
        // warehouse gates and receivers must run with the vehicle, not just its timeline.
        // Gates advance here only (once per frame); renderAlpha=1 draws the latest flight state.
        internal void SimulatePresentation(float dt,float renderAlpha=1)
        {
            if(UI.ReportOpen)return;
            dt=Mathf.Min(dt,.1f);Cargo.Tick(dt);Mechanism.SetDocked(Flight.Dock!="");UpdateLanding();Mechanism.Tick(dt);cabinStatus.Tick(dt);UpdateWorld(renderAlpha);UpdateGates(dt);
        }
        internal void SimulateFlight(float dt,Vector3 manual=default){if(UI.ReportOpen)return;HoldInterpolation();Flight.Tick(dt,Mechanism.Stowed,manual,Player.External||Player.Seated);UpdateLanding();UpdateWorld();}
        void UpdateLanding(bool instant=false)=>Mechanism.SetLanding(Flight.Dock!=""||(Flight.Docking&&Flight.Distance<80),instant);
        void HoldInterpolation(){renderFrom=Flight.Position;rotationFrom=Flight.UnityRotation;}
        internal void UpdateWorld(float t=1){Quaternion inverse=Quaternion.Inverse(Quaternion.Slerp(rotationFrom,Flight.UnityRotation,t));World.localRotation=inverse;World.localPosition=-(inverse*FlightController.Reflect(Vector3.Lerp(renderFrom,Flight.Position,t)));if(Stars)Stars.localRotation=inverse;Player.UpdateOrbit();}
        internal float Aperture(string port)=>apertures[port];
        public string NearbyStation()
        {
            string found="";float nearest=1.25f;
            foreach(var station in Stations){
                if((station.Key=="bridge"||station.Key=="observation")&&!D.B(Session.Voyage,"legacy"))continue;
                var delta=Player.transform.position-station.Value;if(Mathf.Abs(delta.y)>.7f)continue;
                float distance=new Vector2(delta.x,delta.z).magnitude;if(distance<nearest){nearest=distance;found=station.Key;}
            }
            return found;
        }
        internal void UpdateInteraction()
        {
            if(Player.External){Interaction="interior";return;}
            if(Player.Seated){Interaction="stand";return;}
            Interaction=NearbyStation();if(Interaction!="")return;
            if(Vector3.Distance(Player.transform.position,new Vector3(0,0,5.9f))<1.25f)Interaction="seat";
            else if(Vector3.Distance(Player.transform.position,new Vector3(0,0,-9.2f))<.6f)Interaction="power";
        }
        internal void HandleInteractKey()
        {
            if(InputBlocked)return;
            if(UI.OnScreen)UI.ClosePanel();else Interact();
        }
        public void Interact()
        {
            if(InputBlocked||UI.Panel!="")return;UpdateInteraction();
            if(Interaction=="interior")Player.SetExternal(false);
            else if(Interaction=="stand"||Interaction=="seat"){Player.ToggleSeat();Flight.SuspendManual();}
            else if(Interaction=="power"){
                if(EmergencyLocked){Notify("故障警示已锁定，请先完成维修。");return;}
                ManualEmergency=!ManualEmergency;cabinStatus.Tick(0);Notify(ManualEmergency?"已切换至应急照明":"正常照明已恢复");
            }else if(Interaction!="")UI.OpenPanel(Interaction);
            UpdateInteraction();
        }
        void UpdateGates(float dt)
        {
            foreach(Map h in D.List(Mechanism.Motion,"hangars")){
                string port=D.S(h,"port");float desired=Flight.Dock!=port&&Vector3.Distance(Flight.Position,FlightController.Point(port))<380?1:0;
                apertures[port]=Mathf.MoveTowards(apertures[port],desired,dt*.8f);int i=0;foreach(string id in D.List(h,"leaves")){var t=worldNodes[id];var rest=gateRest[id];t.localPosition=rest+Vector3.right*(i++%2==0?-1:1)*14.2f*Mathf.SmoothStep(0,1,apertures[port]);}
                var warehouse=worldNodes[D.S(h,"warehouse")];var local=worldNodes[D.S(h,"root")].InverseTransformPoint(Player.transform.position);bool occupied=Flight.Dock==port&&local.x>21.8f&&Mathf.Abs(local.z)<3.65f&&local.y<5;
                var p=warehouse.localPosition;p.y=Mathf.MoveTowards(p.y,(Flight.Dock==port&&Cargo.Busy||occupied)?5.5f:0,dt*9.9f);warehouse.localPosition=p;
            }
        }
        public bool RemoteServices=>!InputBlocked&&UI.Panel==""&&Flight.Dock!=""&&(Player.External||Player.Seated);
        public void Travel(){if(InputBlocked||UI.Panel!=""||!(Player.External||Player.Seated))return;if(Flight.StartJourney(Player.Aboard,Cargo.Busy))Cargo.ClearWarehouse();}
        public void ChooseDestination(string id){if(RemoteServices&&!Cargo.Busy)Notify(Session.ChooseDestination(id).Message);}
        public void SelectOrder(string key){if(RemoteServices&&!Cargo.Busy)Notify(Session.SelectOrder(key).Message);}
        public void Act(string action,string station="")
        {
            bool remote=RemoteServices&&new[]{"accept","load","deliver","next","test","release"}.Contains(action);
            bool nearby=!Player.External&&!Player.Seated&&station!=""&&NearbyStation()==station&&Actions.ContainsKey(station)&&Actions[station].Contains(action);
            if(InputBlocked||Cargo.Busy||(!remote&&!nearby))return;
            // Match Godot's terminal transaction boundary: persist the current voyage before
            // committing repairs, otherwise a reload combines new repairs with an old position.
            // Failure holds navigation and leaves the action/parts/money untouched.
            if(Session.Allowed(action)&&!Flight.Checkpoint()){Notify("航行保存失败，本次操作未生效。");return;}
            var before=GameJson.Clone(Session.Data);var result=Session.Act(action);Notify(result.Message);if(result.Ok){if(action=="load"||action=="deliver"||action=="handover")Cargo.Enqueue(before,Session.Data,action!="load");else if(!Cargo.Busy)Cargo.Sync(Session.Data);}
        }
        public void Trade(Map quote){if(!RemoteServices||Cargo.Busy)return;var before=GameJson.Clone(Session.Data);var result=Session.Trade(quote);Notify(result.Message);if(result.Ok)Cargo.Enqueue(before,Session.Data,!D.B(quote,"buying"));}
        public void Upgrade(Map quote){if(RemoteServices&&!Cargo.Busy){var result=Session.Upgrade(quote);Notify(result.Message);if(result.Ok)Cargo.Sync(Session.Data);}}
        void CaptureScreenshot(){if(UnityEngine.Application.isBatchMode)return;try{string folder=Path.Combine(UnityEngine.Application.persistentDataPath,"screenshots");Directory.CreateDirectory(folder);string file=Path.Combine(folder,"flight-"+DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")+".png");ScreenCapture.CaptureScreenshot(file);Notify("截图已保存至 screenshots。");}catch(IOException){Notify("截图保存失败。");}}
        // Only a started campaign is checkpointed on exit. Opening the menu and closing again
        // must not create campaign-unity.json, or the optional legacy import is locked out.
        internal bool ExitCheckpoint()=>!Started||Session.ReadOnly||Flight.Checkpoint();
        internal bool PrepareExit(bool discard=false)
        {
            if(discard){if(!ExitSaveFailed)return false;discardOnQuit=true;return true;}
            if(ExitCheckpoint()){ExitSaveFailed=false;return true;}
            ExitSaveFailed=true;Notify(Save.Warning+" 可重试保存，或放弃未保存进度退出。");return false;
        }
        public void Quit(){if(PrepareExit())UnityEngine.Application.Quit();}
        public void QuitWithoutSaving(){if(PrepareExit(true))UnityEngine.Application.Quit();}
        internal void HandleFocus(bool focused){if(!focused&&Session!=null){if(UI.ReportOpen){Paused=true;Player.InputEnabled=false;Player.ApplyCursor();}else Pause();}/* Returning focus never captures the mouse; Resume is a player action. */}
        void OnApplicationFocus(bool focused)=>HandleFocus(focused);
        void OnApplicationQuit(){if(Session!=null&&!discardOnQuit)ExitCheckpoint();}
    }
}

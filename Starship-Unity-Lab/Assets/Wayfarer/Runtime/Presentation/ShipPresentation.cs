using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.Presentation
{
    public sealed class ShipPresentation:MonoBehaviour
    {
        public TextAsset motionData;
        readonly Dictionary<string,Transform> nodes=new Dictionary<string,Transform>();
        readonly Dictionary<Collider,bool> originalCollision=new Dictionary<Collider,bool>();
        Map motion,b,f;bool docked;float extension=1,lift=-1.635f,gate,entry;
        readonly string[] landingLegs={"n02137","n02148","n02159","n02170"};
        readonly string[] landingDoors={"n02135","n02136","n02146","n02147","n02157","n02158","n02168","n02169"};
        float landing=1;bool landed=true;
        public float LandingExtension=>landing;
        float[] doors={0,0};bool[] requested={false,false};
        public bool BoardingReady=>docked&&extension>=.9999f;
        public bool Stowed=>extension<=.0001f;
        public float Extension=>extension;
        public Transform Player {get;set;}
        public Map Motion=>motion;
        public Transform Resolve(string id)=>nodes.TryGetValue(id,out var t)?t:null;
        Transform T(Map m,string key)=>Resolve(D.S(m,key));
        static float N(Map m,string key)=>(float)D.N(m,key);
        static float S(float a,float z,float x){float t=Mathf.Clamp01((x-a)/(z-a));return t*t*(3-2*t);}
        static Vector3 V(float x,float y,float z)=>new Vector3(x,y,-z);
        static void Pos(Transform t,Vector3 p){if(t)t.localPosition=p;}
        static void Axis(Transform t,float x=0,float y=0,float z=0){if(t)t.localRotation=Quaternion.Euler(-x*Mathf.Rad2Deg,-y*Mathf.Rad2Deg,z*Mathf.Rad2Deg);}
        static void Y(Transform t,float y){if(t){var p=t.localPosition;p.y=y;t.localPosition=p;}}
        public void Bind(Transform shipRoot)
        {
            InnerHullCollision.Bind(shipRoot);
            nodes.Clear();foreach(var p in shipRoot.GetComponentsInChildren<ShipPart>(true))if(!string.IsNullOrEmpty(p.sourceId))nodes[p.sourceId]=p.transform;
            motion=GameJson.Parse(motionData.text) as Map;b=D.Map(motion,"boarding");f=D.Map(motion,"freight");
            foreach(var c in shipRoot.GetComponentsInChildren<Collider>(true))originalCollision[c]=c.enabled;
            if(!T(b,"drawer")||!T(b,"upper")||!T(f,"platform"))throw new InvalidOperationException("Original mechanism binding missing");Pose();
        }
        public void SetDocked(bool parked,bool instant=false){docked=parked;if(instant){extension=parked?1:0;if(parked){lift=-1.635f;gate=0;}Pose();}}
        public void SetLanding(bool parked,bool instant=false){landed=parked;if(instant){landing=parked?1:0;LandingPose();}}
        void LandingPose()
        {
            float unfold=S(.15f,.95f,landing),open=S(0,.18f,landing);
            for(int i=0;i<4;i++){
                int side=i<2?-1:1;bool front=i%2==0;
                Vector3 hinge=V(side*(front?1.5f:3.4f),front?-.55f:-.90f,front?-5:7.7f);
                var leg=Resolve(landingLegs[i]);if(leg){leg.gameObject.SetActive(landing>.15f);Pos(leg,hinge+Vector3.up*((1-unfold)*.28f));Axis(leg,x:(1-unfold)*Mathf.PI*.46f);}
                for(int j=0;j<2;j++){int panel=j==0?-1:1;bool outer=panel==side;Pos(Resolve(landingDoors[i*2+j]),hinge+V(panel*.26f-side*(outer?1.06f:.54f)*open,-.15f+(outer?.03f*open:0),.32f));}
            }
        }
        public void SetDoor(string door,bool open){requested[door=="cockpit"?0:1]=open;}
        public void SetLift(float floorHeight,float gateOpen){lift=Mathf.Clamp(floorHeight,-1.635f,.01f);gate=Mathf.Clamp(gateOpen,0,1.75f);if(BoardingReady)Pose();}
        public void SetEntryGate(float value){entry=Mathf.Clamp01(value);}
        public void Tick(float delta)
        {
            if(motion==null)return;extension=Mathf.MoveTowards(extension,docked?1:0,delta/3.1f);Pose();landing=Mathf.MoveTowards(landing,landed?1:0,delta*.70f);LandingPose();
            var dd=D.List(motion,"doors");for(int i=0;i<Math.Min(2,dd.Count);i++){
                var door=(Map)dd[i];Transform root=T(door,"id");bool near=false;if(Player&&root){var p=root.InverseTransformPoint(Player.position);near=Mathf.Abs(p.z)<3.4f&&Mathf.Abs(p.x)<2&&Mathf.Abs(p.y)<2.2f;}
                bool open=(requested[i]||near)&&(i==0||BoardingReady);doors[i]=Mathf.MoveTowards(doors[i],open?1:0,delta*1.9f);float half=N(door,"halfWidth");int j=0;foreach(string id in D.List(door,"panels")){var t=Resolve(id);if(t){var p=t.localPosition;p.x=(j==0?-1:1)*(half*.5f+doors[i]*(half+.05f));t.localPosition=p;}j++;}
            }
        }
        void EnableBodies(Map map,bool enable)
        {
            foreach(string id in D.List(map,"colliders")){var root=Resolve(id);if(!root)continue;foreach(var col in root.GetComponentsInChildren<Collider>(true))if(originalCollision.TryGetValue(col,out bool original))col.enabled=original&&enable;}
        }
        public void SetUpgrades(int hold,int insulation,int reliability)
        {
            if(motion==null)return;var upgrades=D.Map(motion,"upgrades");foreach(var pair in new[]{new KeyValuePair<string,int>("hold",hold),new KeyValuePair<string,int>("insulation",insulation),new KeyValuePair<string,int>("reliability",reliability)}){
                if(!upgrades.ContainsKey(pair.Key))continue;var ids=D.List(upgrades,pair.Key);for(int i=0;i<ids.Count;i++){var t=Resolve((string)ids[i]);if(t){bool installed=i<pair.Value;t.gameObject.SetActive(installed);foreach(var renderer in t.GetComponentsInChildren<Renderer>(true))renderer.enabled=installed;foreach(var collider in t.GetComponentsInChildren<Collider>(true))collider.enabled=installed;}}
            }
        }
        void Ram(List<object> ids,Transform parent,Vector3 start,Vector3 end,float length,Vector3 up)
        {
            Vector3 direction=(end-start).normalized;float span=Vector3.Distance(start,end);for(int i=0;i<ids.Count;i++){var t=Resolve((string)ids[i]);if(!t)continue;Pos(t,start+direction*(length*.5f+(span-length)*i/Mathf.Max(1,ids.Count-1)));t.rotation=Quaternion.LookRotation(parent.TransformDirection(direction),parent.TransformDirection(up));}
        }
        void Pose()
        {
            if(motion==null)return;var leaves=D.List(b,"leaves");for(int i=0;i<leaves.Count;i++)Axis(Resolve((string)leaves[i]),z:-34*Mathf.Deg2Rad*S(i==0?0:.035f,i==0?.065f:.10f,extension));
            float p=Mathf.Clamp01((extension-.10f)/.9f),slide=S(0,.18f,p),swing=S(.18f,.34f,p),unfold=S(.34f,.48f,p),guard=S(.48f,.58f,p);const float angle=-.598030921f;
            Transform drawer=T(b,"drawer"),upper=T(b,"upper");Pos(drawer,V(Mathf.Lerp(-3.05f,0,slide),Mathf.Lerp(-.08f,0,S(.18f,.20f,p)),0));
            var upos=V(4.8f,Mathf.Lerp(-.11f,0,S(.65f,1,swing))+.02f*Mathf.Sin(Mathf.PI*swing),-1-.12f*Mathf.Sin(Mathf.PI*swing));Pos(upper,upos);Axis(upper,x:Mathf.Lerp(Mathf.PI,Mathf.PI*2+angle,swing));Axis(T(b,"knee"),x:Mathf.Lerp(Mathf.PI,0,unfold));
            foreach(Map ram in D.List(b,"hingeRams"))Ram(D.List(ram,"ids"),drawer,V(N(ram,"x"),-.12f,-.80f),new Vector3(N(ram,"x"),upos.y,upos.z),.18f,Vector3.right);
            foreach(Map rail in D.List(b,"railSets")){float a=Mathf.Lerp(-Mathf.PI*.5f,-angle,guard);foreach(string id in D.List(rail,"pivots"))Axis(Resolve(id),x:a);Pos(T(rail,"grip"),V(N(rail,"x"),.025f,-.29f)+Quaternion.Euler(-a*Mathf.Rad2Deg,0,0)*Vector3.up*.8f);}
            Axis(T(b,"backRail"),x:Mathf.Lerp(-Mathf.PI*.5f,0,guard));EnableBodies(b,extension>=.9999f);
            float alignment=S(.56f,.64f,p),reach=S(.64f,.76f,p),mast=S(.76f,.84f,p),lower=S(.84f,.93f,p),gf=S(.93f,1,p);var fr=T(f,"root");Pos(fr,V(Mathf.Lerp(-4.35f,0,reach),0,Mathf.Lerp(2.7f,0,alignment)));
            Y(T(f,"platform"),Mathf.Lerp(-.54f,lift,lower));Y(T(f,"gate"),Mathf.Lerp(-.34f,gate,gf));
            foreach(Map pivot in D.List(f,"guards")){var t=T(pivot,"id");float side=N(pivot,"side");if(side!=0)Axis(t,x:Mathf.Lerp(-side*Mathf.PI*.5f,0,gf));else Axis(t,z:Mathf.Lerp(Mathf.PI*.5f,0,gf));}
            Y(T(f,"entryGate"),.12f+.60f*entry*gf);Axis(T(f,"gate"),z:Mathf.Lerp(-Mathf.PI*.5f,0,gf));var frame=T(f,"gateFrame");Y(frame,Mathf.Lerp(-.34f,0,gf));Axis(frame,z:Mathf.Lerp(-Mathf.PI*.5f,0,gf));Y(T(f,"gateBase"),frame.localPosition.y-.13f);Y(T(f,"threshold"),frame.localPosition.y-Mathf.Lerp(.055f,.015f,gf));
            foreach(Map guide in D.List(f,"guides"))Y(T(guide,"id"),.55f+Mathf.Max(0,T(f,"gate").localPosition.y)*N(guide,"stage")*.5f);
            int idx=0;foreach(Map riser in D.List(f,"risers")){var pivot=T(riser,"id");float side=N(riser,"side");Axis(pivot,x:Mathf.Lerp(-side*Mathf.PI*.5f,0,mast));Vector3 start=fr.InverseTransformPoint(pivot.TransformPoint(Vector3.up*.96f)),end=V(6.475f,T(f,"platform").localPosition.y+.08f,side*1.30f);Ram((List<object>)D.List(f,"telescopes")[idx++],fr,start,end,.35f,Vector3.right);}
            foreach(Map shoe in D.List(f,"carriages")){var t=T(shoe,"id");var at=t.localPosition;at.x=N(shoe,"anchor_x")-fr.localPosition.x;t.localPosition=at;}
            foreach(Map rail in D.List(f,"runners"))Pos(T(rail,"id"),V(1.15f+N(rail,"stage")*1.45f*reach-fr.localPosition.x,-.46f,N(rail,"side")*1.30f));
            EnableBodies(f,extension>=.9999f);
        }
    }
}

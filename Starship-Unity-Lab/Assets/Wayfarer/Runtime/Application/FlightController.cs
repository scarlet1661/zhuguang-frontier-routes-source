using System;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    // Positions are in original Godot coordinates; reflect Z only at the presentation boundary.
    public sealed class FlightController
    {
        public Vector3 Position {get;private set;}
        public float Yaw {get;private set;} public float Pitch {get;private set;}
        public float Speed {get;private set;}
        public string Dock {get;private set;}
        public bool Cruise {get;private set;} public bool Docking {get;private set;}
        public bool SaveFailed {get;private set;}
        public string Leg {get;private set;}="transit";
        readonly GameSession session;float clock,manualThrottle;
        public event Action<string> Notice;
        public static Vector3 Reflect(Vector3 p)=>new Vector3(p.x,p.y,-p.z);
        public static Vector3 Point(string id){var p=GameSession.Ports[id];return new Vector3((float)p[0],(float)p[1],(float)p[2]);}
        public Quaternion UnityRotation=>Quaternion.Euler(-Pitch*Mathf.Rad2Deg,-Yaw*Mathf.Rad2Deg,0);
        public Vector3 Forward=>new Vector3(-Mathf.Sin(Yaw)*Mathf.Cos(Pitch),Mathf.Sin(Pitch),-Mathf.Cos(Yaw)*Mathf.Cos(Pitch));
        public string Destination=>session.FreeFlight&&Dock!=""?Economy.Destination(session.Data):D.S(session.Data,"destination");
        public float Distance=>Vector3.Distance(Position,Point(Destination));
        public string Status=>SaveFailed?"保存暂停":Dock!=""?"已停靠":Docking?"自动停靠":Cruise?(Leg=="depart"?"自动离站":Leg=="arrive"?"正在进港":"巡航中"):manualThrottle>.5f?"手动航行":Speed>.5f?"制动中":"等待指令";
        public FlightController(GameSession s){session=s;var f=D.Map(s.Data,"flight");var p=D.List(f,"pos");Position=new Vector3((float)D.N(p[0]),(float)D.N(p[1]),(float)D.N(p[2]));Yaw=(float)D.N(f,"yaw");Pitch=(float)D.N(f,"pitch");Dock=D.S(f,"dock");}
        public Map Snapshot()=>D.M("dock",Dock,"pos",D.A((double)Position.x,(double)Position.y,(double)Position.z),"yaw",(double)Yaw,"pitch",(double)Pitch);
        public bool Checkpoint(){if(session.SaveFlight(Snapshot())){SaveFailed=false;return true;}SaveFailed=true;Cruise=false;Docking=false;Speed=manualThrottle=0;Notice?.Invoke("保存失败，航行已暂停。");return false;}
        public bool CanTravel=>!session.ReadOnly&&D.B(session.Data,"transport")&&(session.Stage=="rendezvous"||session.FreeFlight)&&(Dock==""||Dock!=Destination);
        public bool StartJourney(bool aboard,bool cargoBusy)
        {
            if(Cruise||Docking)return true;if(!aboard||cargoBusy||!CanTravel){Notice?.Invoke(cargoBusy?"装卸进行中，请稍候。":!aboard?"请先登船。":"请先完成装货或选择目的地。");return false;}
            if(Dock!=""){
                string prev=Dock,target=Destination;Dock="";
                bool saved=session.FreeFlight?session.DepartFree(Snapshot(),target):Checkpoint();
                if(!saved){Dock=prev;return false;}Leg="depart";
            }else{
                if(!Checkpoint())return false;Vector3 approach=Position-Point(Destination);Leg=Mathf.Abs(approach.x)<6&&approach.z*(Approach().z-Point(Destination).z)>=0&&Distance<350?"arrive":Vector3.Distance(Position,Origin())<250?"depart":"transit";
            }Cruise=true;manualThrottle=0;SaveFailed=false;Notice?.Invoke("正在前往"+Economy.PortNames[Destination]+"，到站自动停靠。");return true;
        }
        Vector3 Origin()=>Point(MarketPort);
        // Older valid v8 campaigns may retain the original two-port fixed market.
        // Read a fallback without changing their economy or performing a data migration.
        public string MarketPort=>Dock!=""?Dock:session.EconomyData.ContainsKey("market")?D.S(D.Map(session.EconomyData,"market"),"last_port"):Economy.Other(Destination);
        Vector3 Approach()=>Point(Destination)+new Vector3(0,0,Origin().z>=Point(Destination).z?300:-300);
        public void Stop(){Cruise=false;Docking=false;manualThrottle=0;Notice?.Invoke("制动中。");}
        public void SuspendManual(){manualThrottle=0;}
        // Optional helm controls retain Godot's rates. Walking controls never steer the ship.
        // x: yaw, y: pitch, z: throttle; the one-click navigator remains the default.
        public void Tick(float dt,bool boardingStowed,Vector3 manual=default,bool atHelm=false)
        {
            if(dt<=0||Dock!=""||SaveFailed||session.ReadOnly)return;session.AdvanceVoyage(dt);
            if(!atHelm)SuspendManual();
            if(Docking){Position=Vector3.MoveTowards(Position,Point(Destination),24*dt);Yaw=Mathf.LerpAngle(Yaw*Mathf.Rad2Deg,0,Mathf.Min(1,dt*1.6f))*Mathf.Deg2Rad;Pitch=Mathf.MoveTowards(Pitch,0,dt);Speed=Mathf.Min(24,Distance/dt);if(Distance<.1f){Position=Point(Destination);Dock=Destination;Yaw=Pitch=Speed=0;Docking=false;if(!Checkpoint())Dock="";else Notice?.Invoke("已停靠，可一键卸货结算。");}}
            else{
                if(!boardingStowed){Speed=manualThrottle=0;return;}
                if(atHelm&&manual.sqrMagnitude>0){
                    Cruise=false;Yaw=Mathf.DeltaAngle(0,(Yaw+Mathf.Clamp(manual.x,-1,1)*dt*.65f)*Mathf.Rad2Deg)*Mathf.Deg2Rad;
                    Pitch=Mathf.Clamp(Pitch+Mathf.Clamp(manual.y,-1,1)*dt*.45f,-.8f,.8f);
                    manualThrottle=Mathf.Clamp(manualThrottle+Mathf.Clamp(manual.z,-1,1)*dt*60,0,180);
                }
                float throttle=manualThrottle;
                if(Cruise){Vector3 waypoint=Leg=="depart"?Origin()+new Vector3(0,0,-300):Leg=="transit"?Approach():Point(Destination);Vector3 offset=waypoint-Position;
                    if(Leg!="arrive"&&offset.magnitude<30&&Speed<25)Leg=Leg=="depart"?"transit":"arrive";
                    if(offset.magnitude>.1f){float aimYaw=Mathf.Atan2(-offset.x,-offset.z),aimPitch=Mathf.Atan2(offset.y,new Vector2(offset.x,offset.z).magnitude);Yaw=Mathf.MoveTowardsAngle(Yaw*Mathf.Rad2Deg,aimYaw*Mathf.Rad2Deg,dt*.65f*Mathf.Rad2Deg)*Mathf.Deg2Rad;Pitch=Mathf.MoveTowards(Pitch,Mathf.Clamp(aimPitch,-.8f,.8f),dt*.45f);if(Vector3.Dot(Forward,offset.normalized)>.97f)throttle=Mathf.Min(160,Mathf.Sqrt(Mathf.Max(0,offset.magnitude-(Leg=="arrive"?125:15))*20));}
                    if(Leg=="arrive"&&Distance<132&&Speed<1){Cruise=false;Docking=true;throttle=0;Notice?.Invoke("已抵达，正在自动对位。");}
                }
                Speed=Mathf.MoveTowards(Speed,throttle,dt*20);var proposed=Position+Forward*Speed*dt;if(Safe(proposed))Position=proposed;else{Speed=manualThrottle=0;Cruise=false;Docking=false;Notice?.Invoke("防撞系统已停车，按 C 恢复导航。");}
            }
            clock+=dt;if(clock>=5){clock=0;Checkpoint();}
        }
        public static bool Safe(Vector3 p)
        {
            if(p.magnitude>=18000)return false;
            foreach(string id in GameSession.Ports.Keys){var q=p-Point(id);
                if(Mathf.Abs(q.z)<=55&&Mathf.Abs(q.x)<=32&&q.y<=30&&q.y>=-12){if(Mathf.Abs(q.x)>17||q.y>15||q.y<-.3f)return false;if(Mathf.Abs(q.z)>40&&(Mathf.Abs(q.x)>7.8f||q.y>8))return false;}
                if(q.x>=18&&q.x<145&&q.y>=-20&&q.y<36&&q.z>=-90&&q.z<39)return false;
            }
            return true;
        }
    }
}

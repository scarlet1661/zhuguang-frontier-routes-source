using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.Presentation
{
    public sealed class CargoPresentation:MonoBehaviour
    {
        public GameObject palletPrototypes,casePrototypes,roverPrefab;
        public Font font;
        public Transform Player {get;set;}
        public bool Busy=>jobs.Count>0;
        public bool Waiting {get;private set;}
        public string Status=>Waiting?"货运让行":Busy?(returning?"搬运车返回":outbound?"卸货入库":"装货入舱"):"装卸就绪";
        public event Action TransferStarted,TransferCompleted;
        public int SeatedUnits(int bay)=>displayed[bay]&&displayed[bay].activeSelf?visible[bay].Units:0;
        public bool BaySecured(int bay)=>SeatedUnits(bay)>0&&(D.B(state,"secured")||visible[bay].Cases.All(c=>c.Role=="trade"));
        public bool BayMoving(int bay)=>Busy&&jobs.Peek().Slot==bay&&!returning;
        ShipPresentation ship;Transform[] slots=new Transform[5];GameObject[] displayed=new GameObject[5];
        readonly Queue<Job> jobs=new Queue<Job>();readonly Dictionary<string,Transform> roverNodes=new Dictionary<string,Transform>();
        GameObject carrier,rover;Map r;bool outbound,returning,approaching,gripping,originPending;float elapsed,returnClock,travel;Vector3 lastRover;
        readonly List<GameObject> received=new List<GameObject>();
        float returnStart,returnEnd;Vector3 returnHead,returnTail;
        static void Release(GameObject item){if(!item)return;item.SetActive(false);if(UnityEngine.Application.isPlaying)Destroy(item);else DestroyImmediate(item);}
        Vector3[] homes=new Vector3[5];List<CargoBay> visible;Map state;
        sealed class Job{public int Slot;public bool Outbound;public CargoBay Load,After;}
        static Vector3 Ref(Vector3 p)=>new Vector3(p.x,p.y,-p.z);
        public void Bind(Transform shipRoot,ShipPresentation mechanism)
        {
            ship=mechanism;r=D.Map(ship.Motion,"rover");var slotData=D.List(ship.Motion,"cargoSlots");for(int i=0;i<5;i++){
                var item=(Map)slotData[i];var home=D.Map(item,"home");var pos=D.List(home,"position");homes[i]=Ref(new Vector3((float)D.N(pos[0]),(float)D.N(pos[1]),(float)D.N(pos[2])));
                var original=ship.Resolve(D.S(item,"id"));if(original)original.gameObject.SetActive(false);
                slots[i]=new GameObject("Cargo bay "+(i+1)).transform;slots[i].SetParent(shipRoot,false);slots[i].localPosition=homes[i];
            }
            rover=Instantiate(roverPrefab,transform);foreach(var p in rover.GetComponentsInChildren<ShipPart>(true))roverNodes[p.sourceId]=p.transform;
            rover.SetActive(false);
        }
        Transform R(string id)=>roverNodes.TryGetValue(id,out var value)?value:null;
        static void Reveal(GameObject root){root.SetActive(true);foreach(var renderer in root.GetComponentsInChildren<Renderer>(true))renderer.enabled=true;foreach(var c in root.GetComponentsInChildren<Collider>(true))c.enabled=true;}
        GameObject Visual(CargoBay bay,bool secured,Transform parent)
        {
            var root=new GameObject("Pallet "+bay.Index);root.transform.SetParent(parent,false);
            var baseSource=palletPrototypes.transform.Find("supplies_1_loose");for(int i=0;i<Math.Min(4,baseSource.childCount);i++){var copy=Instantiate(baseSource.GetChild(i).gameObject,root.transform);Reveal(copy);}
            float high=.18f;foreach(var box in bay.Cases){string name=box.Kind+"_"+(box.Units==4?"L4":"S1")+((secured||box.Role=="trade")?"_secured":"_loose");var source=casePrototypes.transform.Find(name);if(!source)throw new InvalidOperationException("Original case prototype missing: "+name);var copy=Instantiate(source.gameObject,root.transform);copy.transform.localPosition=new Vector3((float)box.X,(float)box.Y,-(float)box.Z);copy.transform.localRotation=Quaternion.identity;Reveal(copy);high=Mathf.Max(high,(float)(box.Y+box.Height));}
            var collider=root.AddComponent<BoxCollider>();collider.size=new Vector3(1.2f,high+.02f,1.1f);collider.center=Vector3.up*(high+.02f)*.5f;
            var label=new GameObject("Manifest").AddComponent<TextMesh>();label.transform.SetParent(root.transform,false);label.transform.localPosition=new Vector3(0,high+.18f,.56f);label.font=font;label.fontSize=32;label.characterSize=.065f;label.anchor=TextAnchor.MiddleCenter;label.color=new Color(.72f,.85f,.86f);label.text=bay.Units+" U / "+CargoStandard.BayCapacity[bay.Index]+" U";label.GetComponent<Renderer>().sharedMaterial=font.material;
            // Cargo is created after startup too: include every cloned case label, not just Manifest.
            GetComponent<WorldTextPresentation>()?.Register(root.transform);return root;
        }
        void SetBay(int index,CargoBay bay)
        {
            Release(displayed[index]);visible[index]=bay;
            if(bay.Units>0)displayed[index]=Visual(bay,D.B(state,"secured"),slots[index]);else displayed[index]=null;
        }
        public void Sync(Map data)
        {
            state=GameJson.Clone(data);visible=CargoStandard.Plan(data);for(int i=0;i<5;i++)SetBay(i,visible[i]);
        }
        public void Enqueue(Map before,Map after,bool unloading)
        {
            state=GameJson.Clone(after);var a=CargoStandard.Plan(before);var b=CargoStandard.Plan(after);
            bool wasBusy=Busy;
            for(int i=0;i<5;i++){
                int diff=b[i].Units-a[i].Units;if(diff==0)continue;
                bool leaving=diff<0;var full=leaving?a[i]:b[i];var remaining=new List<Map>((leaving?b[i]:a[i]).Contents.Where(c=>c.Count>0));var changed=new List<Map>();
                foreach(var cell in full.Contents.Where(c=>c.Count>0)){int found=remaining.FindIndex(c=>D.Equal(c,cell));if(found>=0)remaining.RemoveAt(found);else changed.Add(cell);}
                while(changed.Count<CargoStandard.BayCapacity[i])changed.Add(new Map());
                jobs.Enqueue(new Job{Slot=i,Outbound=leaving,Load=CargoStandard.Profile(changed,i),After=b[i]});
            }
            if(!wasBusy&&Busy){StartJob();TransferStarted?.Invoke();}else if(!Busy)Sync(after);
        }
        void StartJob()
        {
            var job=jobs.Peek();outbound=job.Outbound;elapsed=0;returnClock=0;returning=false;approaching=outbound;gripping=false;
            Release(carrier);carrier=Visual(job.Load,true,transform);carrier.transform.localPosition=At(outbound?10.9f:0);carrier.SetActive(!outbound);Reveal(rover);lastRover=new Vector3(28,-1.635f,0);rover.transform.localPosition=lastRover;ship.SetDoor("boarding",true);
            if(approaching)BeginReturn(true);
            originPending=true;carrier.SetActive(false);rover.SetActive(false);
        }
        void BeginReturn(bool approach){returnClock=0;returnStart=approach?.7f:outbound?-2:10.9f;returnEnd=approach?8.5f:outbound?.7f:0;returnHead=rover.transform.localPosition;returnTail=approach?new Vector3(0,0,homes[jobs.Peek().Slot].z):new Vector3(28,-1.635f,0);}
        float HeadDuration=>Vector3.Distance(returnHead,Base(returnStart))/2.5f;
        float ReturnDuration=>.55f+HeadDuration+Mathf.Abs(returnEnd-returnStart)/1.7f+Vector3.Distance(Base(returnEnd),returnTail)/2.5f;
        float ReturnTime(float clock)=>Mathf.MoveTowards(returnStart,returnEnd,Mathf.Max(0,clock-.55f-HeadDuration)*1.7f);
        Vector3 ReturnPosition(float clock){if(clock<.55f+HeadDuration)return Vector3.MoveTowards(returnHead,Base(returnStart),Mathf.Max(0,clock-.55f)*2.5f);float tail=Mathf.Max(0,clock-.55f-HeadDuration-Mathf.Abs(returnEnd-returnStart)/1.7f);return Vector3.MoveTowards(Base(ReturnTime(clock)),returnTail,tail*2.5f);}
        Vector3 At(float t)
        {
            int slot=jobs.Peek().Slot;Vector3 home=homes[slot];float z=home.z;
            Vector3[] p={new Vector3(28,-1.635f,0),new Vector3(6.44f,-1.635f,0),new Vector3(6.44f,0,0),new Vector3(6.44f,0,0),new Vector3(4.55f,0,0),new Vector3(2,0,0),Vector3.zero,new Vector3(0,0,z),new Vector3(0,home.y,z),home};
            float[] times={.7f,4.9f,6.1f,6.7f,7.4f,8,8.5f,9.5f,9.8f,10.9f};
            // Base() subtracts the carrying clearance on every segment, including
            // this warehouse branch. Keep it here until the pallet is set down.
            if(t<0){Vector3 receive=new Vector3(25.5f+2*(slot/2),-1.635f,slot%2==0?1.85f:-1.85f);return Vector3.Lerp(receive,p[0],Mathf.Clamp01((t+2)/2))+Vector3.up*.12f*Mathf.Clamp01((t+2)/.5f);}
            for(int i=0;i<p.Length-1;i++)if(t<=times[i+1]||i==p.Length-2)return Vector3.Lerp(p[i],p[i+1],Mathf.Clamp01((t-times[i])/(times[i+1]-times[i])))+Vector3.up*.12f*Mathf.Min(Mathf.Clamp01((outbound?t+2:t)/.5f),Mathf.Clamp01((10.9f-t)/.5f));return home;
        }
        Vector3 Base(float t){var p=At(t);return t>=8.5f?new Vector3(0,0,p.z):p-Vector3.up*.12f*Mathf.Min(Mathf.Clamp01((outbound?t+2:t)/.5f),Mathf.Clamp01((10.9f-t)/.5f));}
        bool Occupied(Vector3 a,Vector3 b)
        {
            if(!Player)return false;var p=Player.position;if(p.y>Mathf.Max(a.y,b.y)+2||p.y+1.8f<Mathf.Min(a.y,b.y))return false;
            return p.x>=Mathf.Min(a.x,b.x)-1.1f&&p.x<=Mathf.Max(a.x,b.x)+1.1f&&p.z>=Mathf.Min(a.z,b.z)-1.05f&&p.z<=Mathf.Max(a.z,b.z)+1.05f;
        }
        void Machinery(float t)
        {
            float height=Mathf.Lerp(-1.635f,0,Mathf.Clamp01((t-4.9f)/1.2f));if(t>8)height=Mathf.Lerp(0,-1.635f,Mathf.Clamp01((t-8)/.5f));
            float opening=Mathf.Min(Mathf.Clamp01((t-6.1f)/.55f),Mathf.Clamp01((7.95f-t)/.55f));ship.SetLift(height,1.3f*opening);ship.SetEntryGate(Mathf.Min(Mathf.SmoothStep(0,1,Mathf.InverseLerp(3.8f,4.25f,t)),1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(4.9f,5.4f,t))));
        }
        void RoverPose(Vector3 baseAt,Vector3 caseAt,bool loaded,float retract=1)
        {
            var movement=baseAt-lastRover;float distance=new Vector2(movement.x,movement.z).magnitude;if(distance>.00001f&&distance<3){travel+=distance/.085f;foreach(string id in D.List(r,"wheels")){var wheel=R(id);wheel.parent.localRotation=Quaternion.Euler(0,Mathf.Atan2(movement.x,movement.z)*Mathf.Rad2Deg,0);wheel.localRotation=Quaternion.Euler(-travel*Mathf.Rad2Deg,0,0);}}lastRover=baseAt;rover.transform.localPosition=baseAt;
            float reach=Mathf.Clamp01((retract-.25f)/.75f);var offset=caseAt-baseAt;offset.x*=reach;offset.y=Mathf.Lerp(.02f,offset.y,Mathf.Clamp01(retract/.25f));R(D.S(r,"tool")).localPosition=offset;
            foreach(Map g in D.List(r,"guides")){var t=R(D.S(g,"id"));float h=Mathf.Max(.06f,offset.y+.055f);t.localPosition=new Vector3((float)D.N(g,"side")*.665f,.04f+h*.5f,-(float)D.N(g,"z"));var s=t.localScale;s.y=h/.1f;t.localScale=s;}
            foreach(Map rail in D.List(r,"reaches")){var t=R(D.S(rail,"id"));float stage=(float)D.N(rail,"stage"),len=.12f+Mathf.Abs(offset.x)/3;var scale=t.localScale;scale.x=len/.12f;t.localScale=scale;t.localPosition=new Vector3((float)D.N(rail,"side")*.665f+offset.x*(stage+.5f)/3,offset.y+.095f,-(float)D.N(rail,"z"));}
            foreach(Map tine in D.List(r,"tines"))R(D.S(tine,"id")).localPosition=new Vector3((float)D.N(tine,"side")*(.665f-.13f*(float)D.N(tine,"stage")*(loaded?reach:retract)),.095f,-(float)D.N(tine,"z"));
        }
        public void Tick(float dt)
        {
            Waiting=false;if(!Busy||!ship.BoardingReady)return;var job=jobs.Peek();
            if(originPending){if(Occupied(rover.transform.position,rover.transform.position)||(!outbound&&Occupied(carrier.transform.position,carrier.transform.position))){Waiting=true;return;}originPending=false;Reveal(rover);carrier.SetActive(!outbound);}
            // Never move the lift under a person, including when the rover is elsewhere.
            if(Player){var p=Player.position;if(p.x>5.4f&&p.x<7.5f&&Mathf.Abs(p.z)<1.35f&&p.y> -1.9f&&p.y<2){Waiting=true;return;}}
            if(gripping){var home=homes[job.Slot];var gripBase=Base(10.9f);if(Occupied(gripBase,home)){Waiting=true;return;}returnClock+=dt;RoverPose(gripBase,home,true,Mathf.Clamp01(returnClock/.65f));if(returnClock>=.65f){gripping=false;returnClock=0;if(displayed[job.Slot])displayed[job.Slot].SetActive(false);carrier.SetActive(true);}return;}
            if(approaching||returning){
                // Only the first .55s withdraws from the old pallet. Afterwards
                // the retracted fork travels with the chassis in all three axes.
                float nextClock=returnClock+dt,t=ReturnTime(nextClock);Vector3 next=ReturnPosition(nextClock);if(Occupied(rover.transform.position,next)){Waiting=true;return;}Machinery(t);RoverPose(next,returning&&nextClock<.55f?At(returnStart):next+Vector3.up*.02f,false,approaching?0:1-Mathf.Clamp01(nextClock/.55f));returnClock=nextClock;
                if(returnClock>=ReturnDuration){if(approaching){approaching=false;gripping=true;returnClock=0;}else{jobs.Dequeue();returning=false;if(Busy)StartJob();else{rover.SetActive(false);ship.SetDoor("boarding",false);ship.SetLift(-1.635f,0);ship.SetEntryGate(0);Sync(state);TransferCompleted?.Invoke();}}}return;
            }
            float timeline=outbound?10.9f-elapsed:elapsed;float nextTime=outbound?timeline-dt:timeline+dt;Vector3 nextAt=At(nextTime),baseAt=Base(nextTime);
            if(Occupied(carrier.transform.position,nextAt)||Occupied(rover.transform.position,baseAt)||Occupied(nextAt,baseAt)){Waiting=true;return;}
            elapsed+=dt;Machinery(nextTime);carrier.transform.localPosition=nextAt;RoverPose(baseAt,nextAt,true);
            if(outbound&&Vector3.Distance(nextAt,homes[job.Slot])>1.3f&&displayed[job.Slot]!=null&&!displayed[job.Slot].activeSelf)SetBay(job.Slot,job.After);
            if(!outbound&&Vector3.Distance(nextAt,homes[job.Slot])<1.3f&&displayed[job.Slot])displayed[job.Slot].SetActive(false);
            if(elapsed>=(outbound?12.9f:10.9f)){
                SetBay(job.Slot,job.After);if(outbound){carrier.name="Warehouse received "+job.Slot;received.Add(carrier);carrier=null;}else{Release(carrier);carrier=null;}returning=true;BeginReturn(false);
            }
        }
        public void ClearWarehouse(){foreach(var item in received)Release(item);received.Clear();}
        public void Finish(Map data){jobs.Clear();Release(carrier);if(rover)rover.SetActive(false);ClearWarehouse();ship.SetDoor("boarding",false);Sync(data);}
    }
}

using UnityEngine;
namespace Wayfarer.ApplicationModel
{
    [RequireComponent(typeof(CharacterController))]
    public sealed class PlayerController:MonoBehaviour
    {
        public Camera InteriorCamera,OrbitCamera;
        public Transform World;
        public bool External {get;private set;}=true;
        public bool Seated {get;private set;}
        public bool InputEnabled;
        internal bool ReportModal;
        public bool LookEnabled=true;
        public float LookSensitivity=2.2f;
        public string Region=>transform.position.x>3.5f?"机库":transform.position.z>4.7f?"驾驶舱":transform.position.z>-.8f?"生活区":transform.position.z> -7.4f?"货舱":"维修区";
        public bool Aboard=>Mathf.Abs(transform.position.x)<3&&transform.position.y>-.8f&&Mathf.Abs(transform.position.z)<11;
        CharacterController body;Vector3 velocity,returnPosition;float yaw,pitch,orbitYaw=-.68f,elevation=.36f,distance=31;
        // CL-104 round 2: an engaged in-ship terminal turns the view to its screen and narrows the field of view.
        Vector3? focus;
        public bool Focused=>focus.HasValue;
        public void Focus(Vector3? point){focus=point;ApplyCursor();}
        Light torch;
        public void Initialize()
        {
            body=GetComponent<CharacterController>();body.radius=.32f;body.height=1.78f;body.center=new Vector3(0,.92f,0);body.slopeLimit=48;body.stepOffset=.30f;body.skinWidth=.025f;body.minMoveDistance=0;
            gameObject.layer=9;Physics.IgnoreLayerCollision(9,8,true);Physics.IgnoreLayerCollision(9,12,true);
            // Same off-aisle spawn as Godot main.reset_player; exterior controls must
            // not leave an unseen crew capsule across the automatic loading lane.
            transform.position=new Vector3(1.3f,.08f,1.4f);
            InteriorCamera.transform.SetParent(transform,false);InteriorCamera.transform.localPosition=Vector3.up*1.68f;InteriorCamera.fieldOfView=76;InteriorCamera.nearClipPlane=.06f;InteriorCamera.farClipPlane=30000;
            torch=new GameObject("Handheld light").AddComponent<Light>();torch.transform.SetParent(InteriorCamera.transform,false);torch.type=LightType.Spot;torch.color=new Color(.78f,.88f,1);torch.intensity=2.5f;torch.range=18;torch.spotAngle=68;torch.enabled=false;
            SetExternal(true,false);
        }
        public void SetExternal(bool value,bool capture=true){External=value;InteriorCamera.enabled=!value;OrbitCamera.enabled=value;velocity=Vector3.zero;if(capture)ApplyCursor();}
        internal bool WantsCursorLock(bool focused,bool allowCapture=true)=>focused&&allowCapture&&!ReportModal&&(InputEnabled||focus.HasValue)&&!External&&!Seated;
        public void ApplyCursor(bool allowCapture=true){if(!UnityEngine.Application.isPlaying||UnityEngine.Application.isBatchMode)return;bool locked=WantsCursorLock(UnityEngine.Application.isFocused,allowCapture);Cursor.lockState=locked?CursorLockMode.Locked:CursorLockMode.None;Cursor.visible=!locked;}
        public void ToggleSeat()
        {
            if(Seated){body.enabled=false;transform.position=returnPosition;body.enabled=true;Seated=false;InteriorCamera.transform.localPosition=Vector3.up*1.68f;}
            else if(Vector3.Distance(transform.position,new Vector3(0,0,5.9f))<2.1f){returnPosition=transform.position;body.enabled=false;transform.position=new Vector3(0,.12f,7.25f);Seated=true;yaw=pitch=0;transform.rotation=Quaternion.identity;InteriorCamera.transform.localPosition=Vector3.up*1.75f;}
            ApplyCursor();
        }
        public void ResetSafePosition()
        {
            body.enabled=false;transform.position=new Vector3(1.3f,.08f,1.4f);transform.rotation=Quaternion.identity;
            body.enabled=true;Seated=false;velocity=Vector3.zero;yaw=pitch=0;focus=null;
            InteriorCamera.transform.localPosition=Vector3.up*1.68f;InteriorCamera.transform.localRotation=Quaternion.identity;
            SetExternal(false);
        }
        public void Tick(float dt)
        {
            if(ReportModal)return;
            InteriorCamera.fieldOfView=Mathf.MoveTowards(InteriorCamera.fieldOfView,focus.HasValue?42:76,170*dt);
            if(focus.HasValue&&!External&&!Seated){
                var d=focus.Value-InteriorCamera.transform.position;if(transform.parent)d=transform.parent.InverseTransformDirection(d);
                float k=1-Mathf.Exp(-10*dt);yaw=Mathf.LerpAngle(yaw,Mathf.Atan2(d.x,d.z)*Mathf.Rad2Deg,k);pitch=Mathf.Lerp(pitch,-Mathf.Atan2(d.y,new Vector2(d.x,d.z).magnitude)*Mathf.Rad2Deg,k);
                transform.localRotation=Quaternion.Euler(0,yaw,0);InteriorCamera.transform.localRotation=Quaternion.Euler(pitch,0,0);
            }
            if(!InputEnabled)return;
            if(Input.GetKeyDown(KeyCode.F))torch.enabled=!torch.enabled;
            if(External){if(LookEnabled&&Input.GetMouseButton(1)){orbitYaw-=Input.GetAxisRaw("Mouse X")*.025f;elevation=Mathf.Clamp(elevation+Input.GetAxisRaw("Mouse Y")*.025f,-1.25f,1.25f);}if(LookEnabled)distance=Mathf.Clamp(distance*(1-Input.mouseScrollDelta.y*.1f),22,160);UpdateOrbit();return;}
            if(LookEnabled&&(!Seated||Input.GetMouseButton(1))){yaw+=Input.GetAxisRaw("Mouse X")*LookSensitivity;pitch=Mathf.Clamp(pitch-Input.GetAxisRaw("Mouse Y")*LookSensitivity,-77,77);transform.localRotation=Quaternion.Euler(0,yaw,0);InteriorCamera.transform.localRotation=Quaternion.Euler(pitch,0,0);}
            if(Seated)return;
            float x=(Input.GetKey(KeyCode.D)?1:0)-(Input.GetKey(KeyCode.A)?1:0),z=(Input.GetKey(KeyCode.W)?1:0)-(Input.GetKey(KeyCode.S)?1:0);var direction=transform.TransformDirection(new Vector3(x,0,z).normalized)*(Input.GetKey(KeyCode.LeftShift)?6.6f:4.1f);
            velocity.x=Mathf.MoveTowards(velocity.x,direction.x,22*dt);velocity.z=Mathf.MoveTowards(velocity.z,direction.z,22*dt);
            if(body.isGrounded&&velocity.y<0)velocity.y=-2;if(body.isGrounded&&Input.GetKeyDown(KeyCode.Space))velocity.y=4.5f;velocity.y-=14*dt;body.Move(velocity*dt);
            if(transform.position.y< -15){body.enabled=false;transform.position=new Vector3(1.3f,.08f,1.4f);body.enabled=true;velocity=Vector3.zero;}
        }
        public void UpdateOrbit()
        {
            Vector3 center=Vector3.up,wanted=center+new Vector3(Mathf.Sin(orbitYaw)*Mathf.Cos(elevation),Mathf.Sin(elevation),Mathf.Cos(orbitYaw)*Mathf.Cos(elevation))*distance;
            Vector3 delta=wanted-center;if(Physics.SphereCast(center,.22f,delta.normalized,out var hit,delta.magnitude,(1<<10)|(1<<12),QueryTriggerInteraction.Ignore))wanted=center+delta.normalized*Mathf.Max(1,hit.distance-.23f);
            OrbitCamera.transform.position=wanted;OrbitCamera.transform.LookAt(center);OrbitCamera.fieldOfView=52;OrbitCamera.nearClipPlane=.15f;OrbitCamera.farClipPlane=30000;
        }
        void OnDisable(){if(UnityEngine.Application.isPlaying&&!UnityEngine.Application.isBatchMode&&Cursor.lockState!=CursorLockMode.None){Cursor.lockState=CursorLockMode.None;Cursor.visible=true;}}
    }
}

using System;
using System.Collections.Generic;
using UnityEngine;
using Wayfarer.ApplicationModel;
using Wayfarer.Game;
namespace Wayfarer.Presentation
{
    // These stable face IDs are from the authored kestrel.tscn, not new console geometry.
    public sealed class InstrumentPresentation:MonoBehaviour
    {
        public Font font;
        GameRoot game;readonly List<TextMesh[]> screens=new List<TextMesh[]>();float clock;
        public void Bind(GameRoot root)
        {
            game=root;foreach(string id in new[]{"n00088","n00130","n00210"}){
                var face=root.Mechanism.Resolve(id);if(!face)throw new InvalidOperationException("Instrument face missing: "+id);
                var bounds=face.GetComponent<MeshFilter>().sharedMesh.bounds;float width=bounds.size.x,height=bounds.size.y;
                var rows=new TextMesh[5];for(int i=0;i<5;i++){var t=new GameObject("Live instrument line "+i).AddComponent<TextMesh>();t.transform.SetParent(face,false);t.transform.localPosition=new Vector3(-width*.46f,height*(.45f-i*.19f),-.006f);t.font=font;t.fontSize=64;t.characterSize=height*(i==1?.27f:.17f);t.anchor=TextAnchor.UpperLeft;t.color=i==1?new Color(.81f,.91f,.87f):i==3?new Color(.79f,.68f,.48f):new Color(.57f,.72f,.75f);t.GetComponent<Renderer>().sharedMaterial=font.material;rows[i]=t;}screens.Add(rows);
                // Keep the imported dark display face and the authored glass/surround materials.
            }Refresh();
        }
        void Update(){if(!game||game.Session==null)return;clock+=Time.unscaledDeltaTime;if(clock>=.4f){clock=0;Refresh();}}
        void Text(int screen,params string[] rows){for(int i=0;i<5;i++)screens[screen][i].text=rows[i];}
        public void Refresh()
        {
            var s=game.Session;var f=game.Flight;int units=Economy.Units(s.EconomyData)+(D.In(s.Stage,"available","settled","delivered")?0:D.I(s.Data,"loaded")*4);int capacity=Economy.Capacity(s.EconomyData);bool cold=ColdChain.HasCargo(s.Data);
            Text(0,"航行 / FLIGHT",f.Speed.ToString("F0")+" m/s · "+f.Status,f.Dock!=""?Economy.PortNames[f.Dock]:"目的地 · "+Economy.PortNames[f.Destination],"货舱 · "+units+" / "+capacity+" U","入座后使用驾驶界面");
            string quality=ColdChain.HasContract(s.Data)?"委托 "+D.N(s.Voyage,"quality").ToString("F0")+"%":"";var med=D.Map(D.Map(s.EconomyData,"hold"),"medicine");if(D.I(med,"units")>0)quality+=" 自营 "+D.N(med,"quality").ToString("F0")+"%";
            Text(1,"船务 / SYSTEMS",cold?ColdChain.Status(s.Data):"常温货运",cold?"柜温 · "+D.N(s.Voyage,"temperature").ToString("F1")+"°C":"无需主动制冷",cold?quality:"常规船务自动运行","实际载货 · "+units+" U");
            Text(2,"值班 / CREW",D.I(s.Data,"credits")+" CR","当前载货 · "+units+" / "+capacity+" U",ColdChain.Broken(s.Data)?"冷链设备待处理":f.Status,"V · 委托与站点服务");
        }
    }
}

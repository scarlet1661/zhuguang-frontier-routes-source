using System;
using System.Linq;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
namespace Wayfarer.Presentation
{
    // Animates the original receivers and instruments. This is read-only presentation;
    // capacity, transactions and cargo identities remain owned by the domain model.
    public sealed class CabinStatusPresentation:MonoBehaviour
    {
        GameRoot game;Transform[] bays=new Transform[5];Transform[][] handles=new Transform[5][];
        Renderer[][] cells=new Renderer[5][];TextMesh[] labels=new TextMesh[5],empty=new TextMesh[5];
        TextMesh overview,capacity,pump,cold;Transform valve,spare;
        Light[] roomLights;Color[] normalColors;
        MaterialPropertyBlock tint;
        static Color ColorOf(string hex){ColorUtility.TryParseHtmlString("#"+hex,out var c);return c;}
        TextMesh Text(string id){var t=game.Mechanism.Resolve(id);return t?t.GetComponentInChildren<TextMesh>(true):null;}
        static void Reveal(Transform root,bool shown){if(!root)return;root.gameObject.SetActive(shown);foreach(var r in root.GetComponentsInChildren<Renderer>(true))r.enabled=shown;foreach(var c in root.GetComponentsInChildren<Collider>(true))c.enabled=shown;}
        void Tint(Renderer r,Color color){if(!r)return;r.GetPropertyBlock(tint);tint.SetColor("_Color",color);tint.SetColor("_BaseColor",color);r.SetPropertyBlock(tint);tint.Clear();}
        public void Bind(GameRoot root)
        {
            game=root;tint=new MaterialPropertyBlock();var fixtures=root.Fixtures.Find("CargoBerths");
            if(!fixtures)throw new InvalidOperationException("Original cargo receivers missing");
            for(int i=0;i<5;i++){
                bays[i]=fixtures.Find("Berth"+i);
                handles[i]=bays[i].GetComponentsInChildren<Transform>(true).Where(t=>t.Find("LatchLever")!=null).ToArray();
                cells[i]=bays[i].GetComponentsInChildren<Renderer>(true).Where(r=>r.name.StartsWith("CapacityCell")).ToArray();
                labels[i]=Text("fixture/_Label3D_"+(86+i));
                empty[i]=bays[i].GetComponentsInChildren<TextMesh>(true).FirstOrDefault(t=>t.text=="空位");
                if(handles[i].Length!=4||cells[i].Length!=CargoStandard.BayCapacity[i]||!labels[i])throw new InvalidOperationException("Cargo receiver binding incomplete: "+i);
            }
            overview=fixtures.GetComponentsInChildren<TextMesh>(true).FirstOrDefault(t=>t.text.StartsWith("货位状态"));
            capacity=Text("n01571");pump=Text("fixture/_Label3D_85");cold=Text("fixture/_Label3D_92");valve=root.Mechanism.Resolve("n01716");spare=root.Mechanism.Resolve("fixture/_MeshInstance3D_81");
            roomLights=new[]{"n00958","n00974","n00990","n01006","n01022","n01261","n01262","n01335","n01362","n01400","n01439","n01572","n01612","n01652","n02177","n02184"}.Select(id=>root.Mechanism.Resolve(id).GetComponent<Light>()).ToArray();normalColors=roomLights.Select(l=>l.color).ToArray();Tick(0);
        }
        public void Tick(float dt)
        {
            if(!game||game.Session==null)return;var d=game.Session.Data;var e=game.Session.EconomyData;var v=game.Session.Voyage;
            int level=Economy.Level(e,"hold"),used=0;
            for(int i=0;i<5;i++){
                bool installed=i!=2&&i!=4||level>=(i==2?1:2);
                if(bays[i].gameObject.activeSelf!=installed||installed&&!cells[i][0].enabled)Reveal(bays[i],installed);
                int units=game.Cargo.SeatedUnits(i);used+=units;bool moving=game.Cargo.BayMoving(i),locked=installed&&!moving&&game.Cargo.BaySecured(i);
                float centerZ=handles[i].Average(t=>t.localPosition.z);
                foreach(var h in handles[i]){float target=locked?0:-Mathf.Sign(h.localPosition.z-centerZ)*90;h.localRotation=Quaternion.RotateTowards(h.localRotation,Quaternion.Euler(0,target,0),dt*5*Mathf.Rad2Deg);}
                for(int j=0;j<cells[i].Length;j++)Tint(cells[i][j],ColorOf(j<units?(moving?"cf9f5c":"97b9ac"):"344449"));
                labels[i].text=units+" / "+CargoStandard.BayCapacity[i]+" U";labels[i].gameObject.SetActive(installed&&units>0);labels[i].GetComponent<Renderer>().enabled=installed&&units>0;
                if(empty[i]){empty[i].text=moving?"转运中":"空位";empty[i].gameObject.SetActive(installed&&units==0);empty[i].GetComponent<Renderer>().enabled=installed&&units==0;}
            }
            foreach(string id in new[]{"n01997","n02085"}){var t=Text(id);if(t)t.gameObject.SetActive(false);}
            int reserved=Economy.Reserved(d),cap=Economy.Capacity(e),free=Math.Max(0,cap-Economy.Units(e)-reserved);
            string summary="在位 "+used+" / "+cap+" U · 可用 "+free+" U";
            if(overview)overview.text="货位状态 / STATUS\n"+summary+"\n主货位 3 × 8 U · 上层 "+level+" × 4 U\n"+(game.Cargo.Busy?"装卸中 · 通道留空":"自动固定 · 通道留空");
            if(capacity)capacity.text="03 货舱 / CARGO · 直行至维修\n"+summary;
            bool broken=game.Session.Stage=="fault"||ColdChain.Broken(d),isolated=D.B(v,"legacy")?D.I(d,"fault_step")>=2:D.S(v,"event")=="pump"&&D.I(v,"step")>=2&&!D.B(v,"resolved");
            if(valve)valve.localRotation=Quaternion.Euler(isolated?-45:0,0,0);
            if(spare)spare.gameObject.SetActive(!D.B(d,"spare_issued"));
            Color signal=ColorOf(broken?"efb571":"96d4da");
            bool emergency=broken&&(D.B(v,"legacy")||game.Flight.Dock=="");for(int i=0;i<roomLights.Length;i++)roomLights[i].color=emergency?ColorOf("ff995e"):normalColors[i];
            if(pump){pump.text="C-02 / "+(isolated?"ISOLATED":broken?"FAULT":"ONLINE");pump.color=signal;}
            if(cold){cold.text=ColdChain.Status(d)+"\n"+D.N(v,"temperature").ToString("F1")+"°C · 应急电池 "+Math.Ceiling(D.N(v,"backup_left"))+"秒";cold.color=D.N(v,"temperature")>8?ColorOf("e48a74"):signal;}
            for(int i=0;i<2;i++){var label=Text(i==0?"n02039":"n02127");if(label)label.text="CTRL / "+(i==0?"A":"B")+" · "+(broken?"CHECK C-02":"LINKED");var light=game.Mechanism.Resolve(i==0?"n02038":"n02126");if(light)Tint(light.GetComponent<Renderer>(),signal);}
        }
    }
}

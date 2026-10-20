using System;
using System.IO;
using System.Linq;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.UI;
namespace Wayfarer.ApplicationModel
{
    // Invoked only by the existing batch verifier with its fresh synthetic directory.
    internal static class MigrationExperienceVerification
    {
        internal static void Run(GameRoot root,string directory,Action<string,bool> check)
        {
            check("desktop package excludes development player connection",!Debug.isDebugBuild);
            var worldMaterials=root.World.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct().ToArray();
            File.WriteAllText(Path.Combine(directory,"emission-materials.txt"),string.Join("\n",worldMaterials.Select(m=>m.name+" | "+m.shader.name+" | keywords="+string.Join(",",m.shaderKeywords)+" | flags="+m.globalIlluminationFlags+" | emission="+(m.HasProperty("_EmissionColor")?m.GetColor("_EmissionColor").ToString():"absent"))));
            // Null graphics omits shader property metadata (HasProperty is false even for
            // Standard). Colors are verified in the editor asset report, not on Null.
            // OrbitalWorld owns these four lights; the other World assets are fixtures.
            foreach(int id in new[]{8,13,16,17}){
                var m=worldMaterials.FirstOrDefault(x=>x.name=="Material_"+id);
                check("authored hangar emission binding survives build "+id,m&&m.IsKeywordEnabled("_EMISSION")&&(m.globalIlluminationFlags&MaterialGlobalIlluminationFlags.EmissiveIsBlack)==0);
            }
            var shipMaterials=root.Ship.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct().ToArray();
            int[] emitterIds={11,14,15,16,22,24,29,30,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,100,101,102,103,104,105,106,107,108,109,110,213,214,228};
            var shipEmission=emitterIds.Select(id=>shipMaterials.FirstOrDefault(m=>m.name.StartsWith(id.ToString("D3")+"_"))).ToArray();
            check("all 38 authored ship emitters retain bindings and nonblack flags",shipEmission.All(m=>m&&m.IsKeywordEnabled("_EMISSION")&&(m.globalIlluminationFlags&MaterialGlobalIlluminationFlags.EmissiveIsBlack)==0));
            string state=GameJson.Serialize(root.Session.Data);
            check("manifest follows physically seated cargo",root.UI.ManifestText().Contains("在位 2 / 28 U")&&root.UI.ManifestText().Contains("矿料 2 U"));
            var bill=D.Map(root.Session.Data,"receipt");
            check("receipt shows saved net and costs",root.UI.ReceiptText().Contains("已结算")&&root.UI.ReceiptText().Contains("净收入 "+D.I(bill,"net")+" CR")&&root.UI.ReceiptText().Contains("服务费 −70"));
            check("ledger exposes investment and realized income",root.UI.LedgerText().Contains("改装投入 900 CR")&&root.UI.LedgerText().Contains("运输净收入 2160"));
            string row=root.UI.MarketRow("parts");var e=root.Session.EconomyData;
            check("market uses live inventory edge prices",row.Contains("买/卖参考 "+Economy.UnitPrice(e,"meadow","parts",true)+"/"+Economy.UnitPrice(e,"meadow","parts",false)));
            check("presentation queries never mutate campaign",GameJson.Serialize(root.Session.Data)==state);
            root.UI.TogglePanel("journal");check("journal shortcut opens modal",root.UI.Panel=="journal"&&!root.Player.InputEnabled);
            root.UI.TogglePanel("journal");check("journal shortcut closes modal",root.UI.Panel==""&&root.Player.InputEnabled);
            root.UI.TogglePanel("map");root.UI.TogglePanel("map");check("map shortcut closes modal",root.UI.Panel=="");
            check("deck map keeps bow and stern orientation",GameUI.DeckPoint(new Vector3(0,0,8),new Rect(0,0,580,300)).y<GameUI.DeckPoint(new Vector3(0,0,-8),new Rect(0,0,580,300)).y);
            root.Player.SetExternal(false,false);root.Player.transform.position=new Vector3(0,0,5.9f);root.Player.ToggleSeat();
            root.Player.ResetSafePosition();check("safe return restores walking capsule and camera",!root.Player.Seated&&!root.Player.External&&root.Player.Aboard&&root.Player.GetComponent<CharacterController>().enabled&&root.Player.InteriorCamera.transform.localRotation==Quaternion.identity);
            check("walking guidance and cooling panels separate",!GameUI.ObjectiveBounds.Overlaps(root.UI.CoolingBounds));
            root.Player.SetExternal(true,false);

            // Exercise original optional controls independently of live input and any personal files.
            var session=new GameSession(GameSession.Initial(),d=>true,new System.Random(89));
            session.Act("accept");session.Act("load");var flight=new FlightController(session);
            flight.Tick(.1f,true,new Vector3(1,1,1),true);
            check("docked manual keys cannot launch",flight.Dock=="haven"&&flight.Position==Vector3.zero&&flight.Yaw==0);
            check("navigator departs once",flight.StartJourney(true,false));
            flight.Tick(.1f,false,new Vector3(1,1,1),true);
            check("stair interlock blocks thrust and steering",flight.Speed==0&&flight.Position==Vector3.zero&&flight.Yaw==0&&flight.Cruise);
            flight.Tick(.1f,true,new Vector3(1,1,1),true);
            check("manual takeover uses original rates",!flight.Cruise&&Mathf.Abs(flight.Yaw-.065f)<.0001f&&Mathf.Abs(flight.Pitch-.045f)<.0001f&&Mathf.Abs(flight.Speed-2)<.0001f&&flight.Status=="手动航行");
            var heading=flight.Yaw;flight.Tick(.1f,true,new Vector3(1,1,1),false);
            check("walking input cannot steer and releases throttle",flight.Yaw==heading&&flight.Speed==0);
            flight.Tick(.1f,true,Vector3.forward,true);flight.SuspendManual();flight.Tick(.1f,true,Vector3.zero,true);
            check("panel release prevents held throttle resuming",flight.Speed==0);
            flight.Tick(.1f,true,Vector3.forward,true);flight.Stop();flight.Tick(.1f,true,Vector3.zero,true);
            check("stop cancels manual throttle",flight.Speed==0&&!flight.Cruise);
            check("one-click navigation resumes after manual takeover",flight.StartJourney(true,false));
            for(int i=0;i<7000&&flight.Dock=="";i++)flight.Tick(.1f,true);
            check("manual takeover still completes automatic destination docking",flight.Dock=="relay");
            session.ReadOnly=true;var position=flight.Position;flight.Tick(1,true,Vector3.one,true);
            check("protected session refuses manual flight",flight.Position==position);
            var old=GameSession.Initial();old["economy"]=Economy.Initial(0,null,false);
            var fixedMarket=new GameSession(old,d=>true,new System.Random(89));fixedMarket.Act("accept");fixedMarket.Act("load");
            var oldFlight=new FlightController(fixedMarket);
            check("fixed-market v8 fixture remains valid",GameSession.Valid(fixedMarket.Data)&&!fixedMarket.EconomyData.ContainsKey("market"));
            check("fixed-market campaign can depart",oldFlight.StartJourney(true,false));
            for(int i=0;i<7000&&oldFlight.Dock=="";i++)oldFlight.Tick(.1f,true);
            check("fixed-market campaign docks without invented market fields",oldFlight.Dock=="relay"&&!fixedMarket.EconomyData.ContainsKey("market")&&GameSession.Valid(fixedMarket.Data));

            // Deliberate transient lock on THIS RUN's own synthetic file; never touches real saves.
            check("cannot bypass save without a failed exit",!root.PrepareExit(true));
            using(var gate=new FileStream(root.Save.PathName+".lock",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
                byte[] before=File.ReadAllBytes(root.Save.PathName);
                check("exit failure stays in game with explicit choice",!root.PrepareExit()&&root.ExitSaveFailed&&File.ReadAllBytes(root.Save.PathName).SequenceEqual(before));
            }
            check("retry exit saves after transient lock clears",root.PrepareExit()&&!root.ExitSaveFailed);
            using(var gate=new FileStream(root.Save.PathName+".lock",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
                byte[] before=File.ReadAllBytes(root.Save.PathName);root.PrepareExit();
                check("explicit discard leaves prior save intact",root.PrepareExit(true)&&File.ReadAllBytes(root.Save.PathName).SequenceEqual(before));
            }
            File.WriteAllText(Path.Combine(directory,"experience-coverage.txt"),"Original Godot optional controls, objective/map, cargo/market/receipt/ledger and explicit exit recovery; synthetic-only. No GPU or OS input.");
        }
    }
}

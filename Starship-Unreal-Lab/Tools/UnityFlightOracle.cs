using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;

// Exact production flight/session code, synthetic in-memory state and writer.
// No GameRoot, SaveStore, real save paths, input, cameras or render calls.
public static class UnityFlightOracle
{
    public static void Run()
    {
        string cwd=Path.GetFullPath(Directory.GetCurrentDirectory()).Replace('\\','/');
        if(!cwd.EndsWith("/Starship-Unreal-Lab/Intermediate/UnityReadOnlyExport",StringComparison.Ordinal))throw new Exception("Isolated project only");
        string output=Path.GetFullPath("../../SourceData/flight-unity-oracle.json");if(File.Exists(output))throw new Exception("Preserve existing oracle");
        var routes=new List<object>();
        foreach(string origin in new[]{"haven","relay","meadow"})foreach(string target in new[]{"haven","relay","meadow"}){
            if(origin==target)continue;
            var d=GameSession.Initial();d["destination"]=target;var p=GameSession.Ports[origin];
            d["flight"]=D.M("dock",origin,"pos",D.A(p[0],p[1],p[2]),"yaw",0d,"pitch",0d);Economy.AdvanceMarket(D.Map(d,"economy"),origin);
            int saves=0;var s=new GameSession(d,n=>{saves++;return true;},new System.Random(114));var f=new FlightController(s);
            bool started=f.StartJourney(true,false);if(!started)throw new Exception("Source route start failed "+origin+" "+target);
            var frames=new List<object>();int step=0;
            for(;step<6000&&f.Dock=="";step++){
                f.Tick(.05f,step>=62,Vector3.zero,step<180);
                if(step%10==0||f.Dock!="")frames.Add(D.M("step",step,"position",D.A(f.Position.x,f.Position.y,f.Position.z),"yaw",f.Yaw,"pitch",f.Pitch,"speed",f.Speed,"dock",f.Dock,"leg",f.Leg,"cruise",f.Cruise,"docking",f.Docking,"saveFailed",f.SaveFailed));
            }
            if(f.Dock!=target)throw new Exception("Source route did not finish "+origin+" "+target);
            routes.Add(D.M("origin",origin,"target",target,"steps",step,"saves",saves,"frames",frames));
        }
        File.WriteAllText(output,GameJson.Serialize(D.M("task","MAIN-131-P2","stepSeconds",.05,"routes",routes,"savesAreSynthetic",true,"saveFilesAccessed",false)));
        Debug.Log("WAYFARER_FLIGHT_ORACLE_OK routes="+routes.Count);
    }
}

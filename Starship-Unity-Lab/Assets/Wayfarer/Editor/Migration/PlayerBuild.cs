using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;
namespace Wayfarer.Editor
{
    public static class PlayerBuild
    {
        public static string Build()
        {
            if(!File.Exists(GameBuild.ScenePath))throw new Exception("Migrated game scene missing");
            string path="Builds/Candidate-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");if(Directory.Exists(path))throw new Exception("Use a fresh build directory");Directory.CreateDirectory(path);
            // Desktop delivery is a normal standalone player. Development builds start
            // the remote PlayerConnection multicast even for our single-player game.
            // Synthetic acceptance is an explicit runtime path and needs no profiler.
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{GameBuild.ScenePath},locationPathName=path+"/Wayfarer.exe",target=BuildTarget.StandaloneWindows64,options=BuildOptions.None});
            File.WriteAllText(path+"/build-result.json",JsonUtility.ToJson(new Result{result=report.summary.result.ToString(),errors=(int)report.summary.totalErrors,warnings=(int)report.summary.totalWarnings,scene=GameBuild.ScenePath},true));
            File.WriteAllLines(path+"/build-messages.txt",report.steps.SelectMany(s=>s.messages.Select(m=>m.type+" | "+s.name+" | "+m.content)));
            if(report.summary.result!=BuildResult.Succeeded)throw new Exception("Player build failed: "+path);return path+"/Wayfarer.exe";
        }
        public static string InspectLatest()
        {
            var report=BuildReport.GetLatestReport();if(report==null)throw new Exception("No build report");
            string dir="Automation/BuildInspection";Directory.CreateDirectory(dir);
            File.WriteAllLines(dir+"/latest-messages.txt",report.steps.SelectMany(s=>s.messages.Select(m=>m.type+" | "+s.name+" | "+m.content)));
            return dir+"/latest-messages.txt";
        }
        [Serializable]class Result{public string result,scene;public int errors,warnings;}
    }
}

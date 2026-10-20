using System;
using System.IO;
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
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{GameBuild.ScenePath},locationPathName=path+"/Wayfarer.exe",target=BuildTarget.StandaloneWindows64,options=BuildOptions.Development});
            File.WriteAllText(path+"/build-result.json",JsonUtility.ToJson(new Result{result=report.summary.result.ToString(),errors=(int)report.summary.totalErrors,warnings=(int)report.summary.totalWarnings,scene=GameBuild.ScenePath},true));
            if(report.summary.result!=BuildResult.Succeeded)throw new Exception("Player build failed: "+path);return path+"/Wayfarer.exe";
        }
        [Serializable]class Result{public string result,scene;public int errors,warnings;}
    }
}

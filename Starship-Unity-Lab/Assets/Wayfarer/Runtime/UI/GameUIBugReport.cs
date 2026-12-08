using System;
using System.Collections;
using UnityEngine;
using Wayfarer.ApplicationModel;
namespace Wayfarer.UI
{
    public sealed partial class GameUI
    {
        public bool ReportOpen=>report!=null;
        internal BugReport CurrentReport=>report;
        internal bool ReportCapturing=>reportCapturePending;
        BugReport report;Texture2D reportImage;Coroutine reportCapture;
        string reportDescription="",reportError="",reportCaptureStatus="",lastReportSummary="";
        bool reportCapturePending,reportFocus;float reportCaptureStarted;
        Vector2 reportScroll;
        public void OpenReport()
        {
            if(ReportOpen||!game||game.Session==null)return;
            // Capture BEFORE the modal changes cursor/input state. Do not Pause(): it checkpoints the save.
            report=new BugReport(game);reportDescription=reportError="";reportScroll=Vector2.zero;reportFocus=true;
            game.Player.ReportModal=true;game.Player.InputEnabled=false;game.Player.ApplyCursor();
            reportCaptureStatus="no-graphics";
            if(Application.isBatchMode||SystemInfo.graphicsDeviceType==UnityEngine.Rendering.GraphicsDeviceType.Null)return;
            reportCapturePending=true;reportCaptureStarted=Time.realtimeSinceStartup;reportCapture=StartCoroutine(CaptureReport());
        }
        IEnumerator CaptureReport()
        {
            yield return null;
            yield return new WaitForEndOfFrame();
            try{
                reportImage=ScreenCapture.CaptureScreenshotAsTexture();
                reportCaptureStatus=reportImage?"captured":"capture-unavailable";
            }catch(Exception e){reportCaptureStatus="capture-failed: "+e.GetType().Name;}
            reportCapturePending=false;reportCapture=null;
        }
        void TickReport()
        {
            // Unity may suspend WaitForEndOfFrame when switching from Game to Scene. Keep Cancel available.
            if(reportCapturePending&&Time.realtimeSinceStartup-reportCaptureStarted>3){
                if(reportCapture!=null)StopCoroutine(reportCapture);reportCapture=null;reportCapturePending=false;reportCaptureStatus="capture-timeout";
            }
        }
        public void CloseReport()
        {
            if(!ReportOpen)return;
            if(reportCapture!=null)StopCoroutine(reportCapture);reportCapture=null;reportCapturePending=false;
            if(reportImage)Destroy(reportImage);reportImage=null;report=null;
            game.Player.ReportModal=false;game.Player.InputEnabled=!game.Paused&&Panel=="";game.Player.ApplyCursor(!game.Paused);
        }
        internal bool SaveReport(string description,string folder=null)
        {
            if(!ReportOpen||reportCapturePending)return false;
            try{
                report.Save(folder??BugReport.DefaultFolder,description,reportImage,reportCaptureStatus);
                lastReportSummary=report.Summary;reportError="";return true;
            }catch(Exception e){
                reportError=e is ArgumentException?"请写一句问题描述。":"报告未保存（"+e.GetType().Name+"），可以重试。";return false;
            }
        }
        internal static Rect ReportBounds(Vector2 canvas)=>new Rect((canvas.x-Mathf.Min(1320,canvas.x-64))*.5f,(canvas.y-820)*.5f,Mathf.Min(1320,canvas.x-64),820);
        void ReportWindow(float w,float h)
        {
            Shade(w,h,.85f);var area=ReportBounds(new Vector2(w,h));GUI.Box(area,GUIContent.none,box);
            GUI.Label(new Rect(area.x+24,area.y+18,900,48),"报告问题",consoleTitle);
            GUI.Label(new Rect(area.x+24,area.y+64,area.width-48,32),game.Player.Region+" · 现场已暂停 · 只保存在本机",small);
            bool saved=report.SavedFolder!="";
            Rect preview=new Rect(area.x+24,area.y+110,area.width-450,area.height-178);
            Bar(preview,graphite);
            if(reportImage){
                float factor=Mathf.Min(preview.width/reportImage.width,preview.height/reportImage.height);
                Rect imageRect=new Rect(preview.center.x-reportImage.width*factor*.5f,preview.center.y-reportImage.height*factor*.5f,reportImage.width*factor,reportImage.height*factor);
                GUI.DrawTexture(imageRect,reportImage,ScaleMode.StretchToFill);
                if(!saved&&Event.current.type==EventType.MouseDown&&Event.current.button==0&&imageRect.Contains(Event.current.mousePosition)){
                    var p=Event.current.mousePosition;report.Select(new Vector2((p.x-imageRect.x)/imageRect.width,1-(p.y-imageRect.y)/imageRect.height));Event.current.Use();
                }
                if(report.Marked){
                    var p=new Vector2(imageRect.x+report.Mark.x*imageRect.width,imageRect.yMax-report.Mark.y*imageRect.height);
                    Bar(new Rect(p.x-12,p.y-1,24,2),accent);Bar(new Rect(p.x-1,p.y-12,2,24),accent);
                }
            }else GUI.Label(new Rect(preview.x+24,preview.center.y-40,preview.width-48,100),"未取得截图，位置和视角仍已记录。\n可先保存报告，或返回 Game 画面后重新按 F8。",body);
            GUI.Label(new Rect(preview.x,preview.yMax+10,preview.width,42),saved?"已保留这次现场。":"点击截图标出问题；不标记时记录画面中心。",small);
            GUILayout.BeginArea(new Rect(area.xMax-402,area.y+110,378,area.height-138));
            reportScroll=GUILayout.BeginScrollView(reportScroll);
            if(saved){
                Label("报告已保存",heading);GUILayout.Space(12);Label(report.Id,body);GUILayout.Space(12);
                Label("把下面的信息复制给 Codex 或 Claude 即可。",body);GUILayout.Space(12);
                GUILayout.TextArea(report.SavedFolder,field,GUILayout.MinHeight(110));
                if(Button("复制报告信息",true,0,true)){GUIUtility.systemCopyBuffer=lastReportSummary;reportError="已复制，可直接粘贴到聊天。";}
                Label("报告包含截图和定位信息，没有复制存档，也没有自动发送。",small);
            }else{
                Label("哪里不对？",heading);GUILayout.Space(12);GUI.SetNextControlName("BugDescription");
                reportDescription=GUILayout.TextArea(reportDescription,2000,field,GUILayout.Height(190));
                if(reportFocus&&Event.current.type==EventType.Repaint){GUI.FocusControl("BugDescription");reportFocus=false;}
                Label("例如：喷口底座悬空；向左看时出现。",small);GUILayout.Space(16);
                if(Button("保存报告",!string.IsNullOrWhiteSpace(reportDescription),0,true))SaveReport(reportDescription);
            }
            if(reportError!="")Label(reportError,small);GUILayout.Space(14);
            if(Button(saved?(game.Paused?"返回菜单":"返回游戏"):"取消"))CloseReport();
            GUILayout.EndScrollView();GUILayout.EndArea();
        }
    }
}

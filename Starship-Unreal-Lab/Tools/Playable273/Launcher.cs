using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
internal static class Launcher {
    [STAThread] static int Main() {
        try {
            string root=AppDomain.CurrentDomain.BaseDirectory;
            string game=Path.Combine(root,"WayfarerCandidate","Binaries","Win64","WayfarerCandidate-Win64-Shipping.exe");
            if(!File.Exists(game)) throw new FileNotFoundException("请保留完整游戏文件夹，不要只移动逐光.exe。",game);
            Process.Start(new ProcessStartInfo { FileName=game, WorkingDirectory=root,
                Arguments="-NoEpicPortal -notraceserver -UserDir=\""+Path.Combine(root,"WayfarerCandidate","PlayerData","Engine")+"\"", UseShellExecute=false });
            return 0;
        } catch(Exception e) { MessageBox.Show(e.Message,"逐光启动失败",MessageBoxButtons.OK,MessageBoxIcon.Error);return 1; }
    }
}

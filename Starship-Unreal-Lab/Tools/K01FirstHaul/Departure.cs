using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("逐光：边境航线")]
[assembly: AssemblyProduct("逐光：边境航线")]
[assembly: AssemblyVersion("0.1.0.0")]

public static class Departure
{
    public static ProcessStartInfo Prepare(string directory)
    {
        string root = Path.Combine(directory, "Windows");
        string game = Path.Combine(root, @"WayfarerCandidate\Binaries\Win64\WayfarerCandidate-Win64-Shipping.exe");
        if (!File.Exists(game)) throw new FileNotFoundException("游戏文件不完整。请先将试玩包全部解压，再从解压后的文件夹启动。");
        string data = Path.Combine(directory, "PlayerData");
        return new ProcessStartInfo(game, "-NoEpicPortal -notraceserver -UserDir=\"" + data + "\" -WayfarerDesktopProfile")
        {
            WorkingDirectory = root,
            UseShellExecute = false
        };
    }

    [STAThread]
    private static int Main()
    {
        try
        {
            string folder = AppDomain.CurrentDomain.BaseDirectory;
            var launch = Prepare(folder);
            Directory.CreateDirectory(Path.Combine(folder, "PlayerData"));
            Process.Start(launch);
            return 0;
        }
        catch (Exception e)
        {
            MessageBox.Show(e.Message, "逐光：边境航线", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
    }
}

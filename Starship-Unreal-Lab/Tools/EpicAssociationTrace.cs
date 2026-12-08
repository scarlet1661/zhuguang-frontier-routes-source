// MAIN-130. Association-repair windows authorized by the user; no UI input.
// No raw ETL, registry values, stacks, network, or application file contents are saved.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Principal;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Diagnostics.Tracing.Parsers;
using Microsoft.Diagnostics.Tracing.Parsers.Kernel;
using Microsoft.Diagnostics.Tracing.Session;

public sealed class EpicAssociationTraceRow {
    public int Pid { get; set; }
    public string RawKey { get; set; }
    public string Resolution { get; set; }
    public string TimeUtc { get; set; }
    public string Operation { get; set; }
    public string Key { get; set; }
    public string Status { get; set; }
    public int EventVersion { get; set; }
}
public sealed class EpicAssociationTraceResult {
    public string Session { get; set; }
    public string Stage { get; set; }
    public int SelectorPid { get; set; }
    public int LauncherPid { get; set; }
    public List<string> Observations { get; } = new List<string>();
    public int? ExitCode { get; set; }
    public bool SelectorStillRunning { get; set; }
    public bool TimedOut { get; set; }
    public long EventsLost { get; set; }
    public bool RowLimitReached { get; set; }
    public string Error { get; set; }
    public string CleanupError { get; set; }
    public List<EpicAssociationTraceRow> Rows { get; } = new List<EpicAssociationTraceRow>();
}
public static class EpicAssociationTrace {
    // TraceEvent 3.2.8 RegistryTraceData.Status discards GetInt32At(8) and
    // returns zero. Decode only the documented v2+ status field in memory.
    public static string DecodeStatus(byte[] payload, int version) {
        if (version < 2 || payload == null || payload.Length < 12) return "unavailable";
        return "0x" + BitConverter.ToUInt32(payload, 8).ToString("X8");
    }
    // Exclude other processes and similarly named extensions/classes.
    public static bool IsRelevant(int actualPid, int selectorPid, string key) {
        return selectorPid > 0 && actualPid == selectorPid && key != null &&
            Regex.IsMatch(key, @"(?:^|\\)(?:\.uproject|Unreal\.ProjectFile)(?:\\|$)", RegexOptions.IgnoreCase);
    }
    public static string RedactUserSid(string key) {
        return Regex.Replace(key, @"(?i)(\\USER\\)S-1-[0-9-]+(?=_Classes(?:\\|$)|\\|$)", "$1<USER>");
    }
    public static string SelfTest() {
        var failurePayload = new byte[24];
        Array.Copy(BitConverter.GetBytes(0xC0000022u), 0, failurePayload, 8, 4);
        if (DecodeStatus(failurePayload, 2) != "0xC0000022" ||
            DecodeStatus(failurePayload, 1) != "unavailable" ||
            DecodeStatus(new byte[4], 2) != "unavailable")
            throw new Exception("Registry status decoding fixture failed.");
        if (!IsRelevant(123,123,@"\REGISTRY\MACHINE\Software\Classes\.uproject") ||
            !IsRelevant(123,123,@"\REGISTRY\USER\S-1-5-21-123\Software\Classes\Unreal.ProjectFile\shell\open") ||
            IsRelevant(124,123,@"\REGISTRY\MACHINE\Software\Classes\.uproject") ||
            IsRelevant(123,123,@"\REGISTRY\USER\S-1-5-21-123\Software\OtherApp") ||
            IsRelevant(123,123,@"\REGISTRY\MACHINE\Software\Classes\.uprojectExtra") ||
            IsRelevant(123,0,@"\REGISTRY\MACHINE\Software\Classes\.uproject") ||
            IsRelevant(123,123,null) ||
            RedactUserSid(@"\REGISTRY\USER\S-1-5-21-123_Classes\Unreal.ProjectFile") != @"\REGISTRY\USER\<USER>_Classes\Unreal.ProjectFile")
            throw new Exception("Diagnostic privacy filter failed.");
        return "Privacy-filter fixtures passed; no ETW session or executable was started.";
    }
    // Observe a fresh launcher startup: the user reports one warning per startup.
    // Never starts/stops Epic or a selector. Bounded wait; no registry writes.
    public static EpicAssociationTraceResult RunStartup(string launcher, string selector, string readyPath) {
        if (!new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator))
            throw new InvalidOperationException("Administrator diagnostic token required.");
        var result = new EpicAssociationTraceResult { Session = "Wayfarer-Assoc-" + Guid.NewGuid().ToString("N") };
        var beganAt = DateTime.UtcNow;
        var verified = new HashSet<int>();
        var handles = new Dictionary<ulong, string>();
        var gate = new object();
        DateTime? selectedAt = null;
        TraceEventSession session = null;
        Task watchdog = null;
        using (var cancellation = new CancellationTokenSource()) {
            Func<int, bool> select = pid => {
                lock (gate) {
                    if (verified.Contains(pid)) return true;
                    try {
                        using (var p = Process.GetProcessById(pid)) {
                            if (p.StartTime.ToUniversalTime() < beganAt) return false;
                            var image = p.MainModule.FileName;
                            bool epic = String.Equals(image, launcher, StringComparison.OrdinalIgnoreCase);
                            bool repairer = String.Equals(image, selector, StringComparison.OrdinalIgnoreCase);
                            if (!epic && !repairer) return false;
                            if (epic && result.LauncherPid != 0) return false;
                            if (epic) { result.LauncherPid = pid; selectedAt = DateTime.UtcNow; }
                            else { if (result.LauncherPid == 0) return false; result.SelectorPid = pid; }
                            verified.Add(pid);
                            result.Observations.Add((epic ? "Launcher" : "Selector") + " exact image verified, pid=" + pid);
                            return true;
                        }
                    } catch { return false; }
                }
            };
            try {
                session = new TraceEventSession(result.Session, TraceEventSessionOptions.NoRestartOnCreate);
                session.StopOnDispose = true;
                session.BufferSizeMB = 8;
                session.EnableKernelProvider(KernelTraceEventParser.Keywords.Registry);
                var source = session.Source;
                source.Kernel.ProcessStart += data => {
                    var name = Path.GetFileName(data.ImageFileName);
                    if (String.Equals(name, Path.GetFileName(launcher), StringComparison.OrdinalIgnoreCase) ||
                        String.Equals(name, Path.GetFileName(selector), StringComparison.OrdinalIgnoreCase)) {
                        if (select(data.ProcessID)) {
                            var mode = (data.CommandLine ?? "").IndexOf("fileassociations", StringComparison.OrdinalIgnoreCase) >= 0 ? "fileassociations" : "other";
                            lock (gate) result.Observations.Add("Start pid=" + data.ProcessID + ", parent=" + data.ParentID + ", mode=" + mode);
                        }
                    }
                };
                source.Kernel.ProcessStop += data => {
                    lock (gate) if (verified.Contains(data.ProcessID)) {
                        result.Observations.Add("Stop pid=" + data.ProcessID + ", exit=" + data.ExitStatus);
                        if (data.ProcessID == result.SelectorPid) result.ExitCode = data.ExitStatus;
                    }
                };
                // Only authoritative KCB metadata can populate the handle map.
                // Do not let relative names or failed opens overwrite it.
                Action<RegistryTraceData> remember = data => {
                    if (data.KeyHandle == 0) return;
                    if (IsRelevant(1,1,data.KeyName)) handles[data.KeyHandle] = data.KeyName;
                    else handles.Remove(data.KeyHandle);
                };
                source.Kernel.RegistryKCBCreate += remember;
                source.Kernel.RegistryKCBRundownBegin += remember;
                source.Kernel.RegistryKCBRundownEnd += remember;
                source.Kernel.RegistryKCBDelete += data => handles.Remove(data.KeyHandle);
                Action<RegistryTraceData> capture = data => {
                    string raw = data.KeyName;
                    string key = raw;
                    string resolution = "event-name";
                    if (data.KeyHandle != 0 && handles.TryGetValue(data.KeyHandle, out var resolved)) {
                        key = resolved; resolution = "kcb";
                    }
                    if (!IsRelevant(1,1,key)) return;
                    if (!select(data.ProcessID)) return;
                    if (result.Rows.Count >= 3000) { result.RowLimitReached = true; return; }
                    result.Rows.Add(new EpicAssociationTraceRow {
                        Pid = data.ProcessID, TimeUtc = data.TimeStamp.ToUniversalTime().ToString("o"),
                        Operation = data.EventName, Key = RedactUserSid(key),
                        // Persist raw names only when they themselves match our association scope.
                        RawKey = IsRelevant(1,1,raw) ? RedactUserSid(raw) : "<relative-or-empty>",
                        Resolution = resolution, Status = DecodeStatus(data.EventData(),data.Version), EventVersion = data.Version
                    });
                };
                source.Kernel.RegistryCreate += capture;
                source.Kernel.RegistryOpen += capture;
                source.Kernel.RegistryDelete += capture;
                source.Kernel.RegistrySetValue += capture;
                source.Kernel.RegistryDeleteValue += capture;
                source.Kernel.RegistryQuery += capture;
                source.Kernel.RegistryQueryValue += capture;
                source.Kernel.RegistryEnumerateKey += capture;
                source.Kernel.RegistryEnumerateValueKey += capture;
                result.Stage = "waiting-for-new-epic-startup";
                File.WriteAllText(readyPath, "{\"state\":\"ready\",\"session\":\"" + result.Session + "\",\"maxWaitSeconds\":180,\"captureSeconds\":30}");
                watchdog = Task.Run(() => {
                    try {
                        var elapsed = Stopwatch.StartNew();
                        while (!cancellation.IsCancellationRequested && elapsed.Elapsed.TotalSeconds < 210) {
                            lock (gate) {
                                if (selectedAt.HasValue && (DateTime.UtcNow-selectedAt.Value).TotalSeconds >= 30) break;
                                if (!selectedAt.HasValue && elapsed.Elapsed.TotalSeconds >= 180) { result.TimedOut=true; break; }
                            }
                            foreach (var p in Process.GetProcessesByName("EpicGamesLauncher")) {
                                try { select(p.Id); } finally { p.Dispose(); }
                            }
                            Thread.Sleep(100);
                        }
                    } catch(Exception e) { result.Error=e.GetType().Name+": "+e.Message; }
                    finally {
                        try { session.Flush(); session.Stop(); }
                        catch(Exception e) { result.CleanupError=e.GetType().Name+": "+e.Message; }
                        finally { source.StopProcessing(); }
                    }
                });
                source.Process();
                result.EventsLost = source.EventsLost;
                result.Stage = "startup-capture-ended";
            } catch(Exception e) { result.Error=e.GetType().Name+": "+e.Message; }
            finally {
                cancellation.Cancel();
                if (watchdog!=null) watchdog.Wait(TimeSpan.FromSeconds(3));
                try { if(session!=null) session.Dispose(); }
                catch(Exception e) { result.CleanupError=e.GetType().Name+": "+e.Message; }
            }
        }
        return result;
    }
    public static EpicAssociationTraceResult Run(string selector, string workingDirectory, bool watchEpicButton = false, string readyPath = null) {
        if (!new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator))
            throw new InvalidOperationException("Requires separate explicit administrator diagnostic approval.");
        var result = new EpicAssociationTraceResult { Session = "Wayfarer-Assoc-" + Guid.NewGuid().ToString("N") };
        TraceEventSession session = null;
        Process child = null;
        Task watchdog = null;
        var selectLock = new object();
        var beganAt = DateTime.UtcNow;
        var relevantHandles = new Dictionary<ulong, string>();
        Func<int, bool> trySelect = pid => {
            lock (selectLock) {
                if (child != null) return result.SelectorPid == pid;
                Process candidate = null;
                try {
                    candidate = Process.GetProcessById(pid);
                    if (!String.Equals(candidate.MainModule.FileName, selector, StringComparison.OrdinalIgnoreCase) ||
                        candidate.StartTime.ToUniversalTime() < beganAt) return false;
                    child = candidate; candidate = null;
                    result.SelectorPid = pid;
                    result.Stage = "capture-epic-button-child";
                    return true;
                } catch { return false; }
                finally { if (candidate != null) candidate.Dispose(); }
            }
        };
        using (var cancellation = new CancellationTokenSource()) {
            try {
                // A GUID session name ensures existing diagnostic sessions are not attached/stopped.
                result.Stage = "create-session";
                session = new TraceEventSession(result.Session, TraceEventSessionOptions.NoRestartOnCreate);
                session.StopOnDispose = true;
                session.BufferSizeMB = 8;
                // Source's getter starts an unconfigured session. Kernel events must be
                // enabled before accessing it (TraceEventSession.EnableKernelProvider).
                result.Stage = "enable-kernel-provider";
                session.EnableKernelProvider(KernelTraceEventParser.Keywords.Registry);
                result.Stage = "open-event-source";
                var source = session.Source;
                if (watchEpicButton) source.Kernel.ProcessStart += data => {
                    if (String.Equals(Path.GetFileName(data.ImageFileName), Path.GetFileName(selector), StringComparison.OrdinalIgnoreCase))
                        trySelect(data.ProcessID);
                };
                // KCB metadata resolves relative child/value event names. Keep only
                // association handles in memory; only the selected PID is recorded.
                Action<RegistryTraceData> rememberKey = data => {
                    if (IsRelevant(1, 1, data.KeyName) && data.KeyHandle != 0)
                        relevantHandles[data.KeyHandle] = data.KeyName;
                };
                source.Kernel.RegistryKCBCreate += rememberKey;
                source.Kernel.RegistryKCBRundownBegin += rememberKey;
                source.Kernel.RegistryKCBRundownEnd += rememberKey;
                source.Kernel.RegistryKCBDelete += data => relevantHandles.Remove(data.KeyHandle);
                Action<RegistryTraceData> capture = data => {
                    string key = data.KeyName;
                    if (!IsRelevant(1, 1, key) && !relevantHandles.TryGetValue(data.KeyHandle, out key)) return;
                    if (watchEpicButton && result.SelectorPid == 0) trySelect(data.ProcessID);
                    if (!IsRelevant(data.ProcessID, result.SelectorPid, key)) return;
                    if (data.KeyHandle != 0) relevantHandles[data.KeyHandle] = key;
                    if (result.Rows.Count >= 1000) { result.RowLimitReached = true; return; }
                    result.Rows.Add(new EpicAssociationTraceRow {
                        TimeUtc = data.TimeStamp.ToUniversalTime().ToString("o"),
                        Operation = data.EventName,
                        Key = RedactUserSid(key),
                        Status = DecodeStatus(data.EventData(), data.Version),
                        EventVersion = data.Version
                    });
                };
                source.Kernel.RegistryCreate += capture;
                source.Kernel.RegistryOpen += capture;
                source.Kernel.RegistryDelete += capture;
                source.Kernel.RegistrySetValue += capture;
                source.Kernel.RegistryDeleteValue += capture;
                source.Kernel.RegistryQuery += capture;
                source.Kernel.RegistryQueryValue += capture;
                source.Kernel.RegistryEnumerateKey += capture;
                source.Kernel.RegistryEnumerateValueKey += capture;
                // Kernel registry events are transient/system-wide. Only the selected process's
                // association paths reach Rows; no raw trace file or registry value is collected.
                if (!watchEpicButton) {
                  result.Stage = "launch-official-selector";
                  child = Process.Start(new ProcessStartInfo(selector, "/fileassociations") {
                    UseShellExecute = false, CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden, WorkingDirectory = workingDirectory
                });
                  if (child == null) throw new Exception("Official selector did not start.");
                  result.SelectorPid = child.Id;
                  result.Stage = "capture";
                } else {
                    result.Stage = "waiting-for-user-epic-button";
                    File.WriteAllText(readyPath, "{\"state\":\"ready\",\"session\":\"" + result.Session + "\",\"maxWaitSeconds\":180}");
                }
                // Process the buffered trace only after its PID is known, avoiding a startup race.
                watchdog = Task.Run(() => {
                    try {
                        var deadline = Stopwatch.StartNew();
                        Stopwatch selectedTime = child == null ? null : Stopwatch.StartNew();
                        while (!cancellation.IsCancellationRequested && deadline.Elapsed.TotalSeconds < (watchEpicButton ? 180 : 30)) {
                            if (child == null) {
                                foreach (var candidate in Process.GetProcessesByName("UnrealVersionSelector")) {
                                    try { trySelect(candidate.Id); } finally { candidate.Dispose(); }
                                }
                                Thread.Sleep(100);
                                continue;
                            }
                            if (selectedTime == null) selectedTime = Stopwatch.StartNew();
                            if (child.WaitForExit(100)) {
                                result.ExitCode = child.ExitCode;
                                Thread.Sleep(1000); // allow the final buffered registry events to arrive
                                break;
                            }
                            if (selectedTime.Elapsed.TotalSeconds >= 30) break;
                        }
                        if (child == null) { result.TimedOut = true; }
                        else if (!child.HasExited) { result.SelectorStillRunning = true; result.TimedOut = true; }
                        session.Flush();
                        session.Stop();
                    } catch (Exception e) { result.CleanupError = e.GetType().Name + ": " + e.Message; }
                    finally { source.StopProcessing(); }
                });
                source.Process();
                result.EventsLost = source.EventsLost;
                result.Stage = "capture-ended";
            } catch (Exception e) {
                result.Error = e.GetType().Name + ": " + e.Message;
            } finally {
                cancellation.Cancel();
                if (watchdog != null) watchdog.Wait(TimeSpan.FromSeconds(3));
                try { if (session != null) session.Dispose(); }
                catch (Exception e) { result.CleanupError = e.GetType().Name + ": " + e.Message; }
                // Never kill the official process or dismiss its possible error dialog.
                if (child != null) child.Dispose();
            }
        }
        return result;
    }
}

"""Run two independent Shipping profiles against a loopback-only freight host."""
from contextlib import ExitStack
import ctypes
from ctypes import wintypes
from http.server import ThreadingHTTPServer
from pathlib import Path
import subprocess
import threading
from uuid import UUID, uuid5

from entry_gateway import EntryHandler
from freight_lane import FreightLane


class LocalHost(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = False


class LocalRequests(EntryHandler):
    def log_request(self, code="-", size="-"):
        if isinstance(code, int) and code >= 400:
            super().log_request(code, size)


def window_positions():
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    area = wintypes.RECT()
    if not user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(area), 0):
        raise ctypes.WinError()
    half = (area.right - area.left) // 2
    width = min(1280, half - 24, (area.bottom - area.top - 80) * 16 // 9)
    height = width * 9 // 16
    top = area.top + (area.bottom - area.top - height) // 2 - 16
    return [(area.left + (half - width) // 2 + side * half, top, width, height)
            for side in range(2)]


def launch_client(exe, root, profile, port, window, extra=()):
    x, y, width, height = window
    args = [str(exe), "-WayfarerSharedLane", "-WayfarerGatewayHost=127.0.0.1",
            f"-WayfarerGatewayPort={port}", "-NoEpicPortal", "-notraceserver",
            "-windowed", "-ForceRes", f"-ResX={width}", f"-ResY={height}",
            f"-WinX={x}", f"-WinY={y}", *extra]
    # Unreal reads -UserDir from the raw command line, including paths with spaces.
    command = subprocess.list2cmdline(args) + f' -UserDir="{profile}"'
    return subprocess.Popen(command, cwd=root, stdin=subprocess.DEVNULL)


def voyage_fixture(root, recording, pilot):
    ident = uuid5(recording, pilot).hex
    return root / "WayfarerCandidate/Automation/Verification" / ("save_package_" + ident)


def run(root, recording=None):
    exe = root / "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
    if not exe.is_file():
        raise FileNotFoundError(exe)
    home = root / "LocalPilots"
    home.mkdir(exist_ok=True)
    if recording:
        home = home / ("replay-" + recording.hex)
        home.mkdir()
    windows = window_positions()
    with ExitStack() as stack:
        # One host owns both profiles until both games exit. Bind before opening the database.
        server = LocalHost(("127.0.0.1", 18746), LocalRequests, bind_and_activate=False)
        try:
            server.server_bind()
            server.server_activate()
        except OSError:
            server.server_close()
            raise
        server.lane = FreightLane(home / "lane.sqlite")
        stack.callback(server.lane.db.close)
        stack.callback(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        stack.callback(thread.join)
        stack.callback(server.shutdown)
        print("左窗为飞行员 A，右窗为飞行员 B。关闭两艘船后，本机服务自动退出。", flush=True)
        clients = []
        try:
            for pilot, window in zip(("Pilot-A", "Pilot-B"), windows):
                profile = home / pilot
                extra = []
                if recording:
                    fixture = voyage_fixture(root, recording, pilot)
                    profile = fixture / "UserData"
                    config = profile / "Saved/Config/Windows"
                    config.mkdir(parents=True)
                    (config / "Engine.ini").write_text("[SystemSettings]\nt.MaxFPS=30\n", encoding="ascii")
                    extra = ["-WayfarerPackageAudit", "-WayfarerAuditPhase=69", "-WayfarerLaneVoyage",
                             "-WayfarerLaneFocus", "-WayfarerAuditId=" + fixture.name.removeprefix("save_package_"),
                             "-RenderOffScreen", "-unattended", "-nosplash", "-NoAudio", "-NoCrashDialog"]
                    if pilot == "Pilot-B":
                        extra.append("-WayfarerLaneOre")
                    window = (0, 0, 1280, 720)
                profile.mkdir(exist_ok=True)
                clients.append(launch_client(exe, root, profile, server.server_port, window, extra))
        finally:
            for client in clients:
                client.wait()
        return next((c.returncode for c in clients if c.returncode), 0)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-voyage", type=UUID, help=argparse.SUPPRESS)
    try:
        raise SystemExit(run(Path(__file__).resolve().parent.parent, parser.parse_args().record_voyage))
    except OSError as exc:
        if getattr(exc, "winerror", 0) == 10048:
            raise SystemExit("本机 18746 端口正被使用。请先结束已有货运主机，再启动同机双人。")
        raise

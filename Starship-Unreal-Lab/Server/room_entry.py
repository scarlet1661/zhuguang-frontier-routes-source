"""Two computers, one ordinary client each. The launcher owns our two pipes."""
from contextlib import contextmanager
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from private_room import ID, GuestState, RoomError, hosting, visiting, pilot

GAME = Path("WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe")


def check_path(path, parent):
    if (path.resolve()!=path or path.parent!=parent or path.is_symlink() or
            path.is_junction() or (path.is_file() and path.stat().st_nlink!=1)):
        raise RoomError("location")


@contextmanager
def exclusive(root, name):
    directory = root/"LanPilots"
    profile = directory/name
    if root.resolve()!=root or (name not in ("Host","Sector") and not ID.fullmatch(name)):
        raise RoomError("location")
    for folder in (directory, profile):
        check_path(folder, folder.parent)
        folder.mkdir(exist_ok=True)
    for file in ("Saved", "Saved/WayfarerRuntime", "lane-pilot.key", "open.sqlite",
                 "open.sqlite-wal", "open.sqlite-shm", "open.sqlite-journal",
                 "market.sqlite", "market.sqlite-wal", "market.sqlite-shm", "market.sqlite-journal"):
        check_path(profile/file, (profile/file).parent)
    guard=sqlite3.connect(profile/"open.sqlite", timeout=0, isolation_level=None)
    try:
        try:
            guard.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            raise RoomError("used") from error
        key=profile/"lane-pilot.key"
        if not key.exists():
            with key.open("x", encoding="ascii") as f:
                f.write(secrets.token_hex(16))
        owner=key.read_text("ascii").lower()
        if not ID.fullmatch(owner):
            raise RoomError("profile")
        yield profile,owner
    finally:
        guard.close()


@contextmanager
def guest_room(root, version, value, *, local=False, presence=None):
    with visiting(value,version,local) as visitor:
        with exclusive(root,visitor.world) as (profile,owner):
            visitor.hello(owner)
            if visitor.pinned and presence:
                presence.note("returning")
            with pilot(visitor,owner) as port:
                yield visitor,port,profile


@contextmanager
def room(root, version, role, value, *, local=False, presence=None):
    if role=="host":
        from private_room import address
        address(value,local)
        with exclusive(root,"Host") as (profile,owner):
            with hosting(profile/"market.sqlite",value,version,local,presence=presence) as (lane,code):
                with pilot(lane,owner) as port:
                    yield code,port,profile
    elif role=="join":
        with guest_room(root,version,value,local=local,presence=presence) as (_,port,profile):
            yield None,port,profile
    else:
        raise RoomError("address")


def game(root,port,profile):
    if profile.parent!=root/"LanPilots" or profile!=profile.resolve() or not (root/GAME).is_file():
        raise RoomError("location")
    args=[str(root/GAME),"-WayfarerSharedLane","-WayfarerGatewayHost=127.0.0.1",
          "-WayfarerGatewayPort="+str(port),"-WayfarerDesktopProfile","-NoEpicPortal","-notraceserver"]
    return subprocess.list2cmdline(args)+' -UserDir="'+str(profile)+'"'


@contextmanager
def notify(signal, send, *, interval=.25):
    """Only report changes to this launcher's own pipe. No HTTP polling."""
    quit=threading.Event()
    def update():
        previous=None
        while not quit.is_set():
            current=signal.read()
            if current!=previous:
                try:send("PEER "+current)
                except (OSError,ValueError):return  # The controlling pipe went away.
                previous=current
            quit.wait(interval)
    if signal is None:
        yield
        return
    thread=threading.Thread(target=update,daemon=True)
    thread.start()
    try:yield
    finally:
        quit.set()
        thread.join(1)


def start_game(root,port,profile):
    return subprocess.Popen(game(root,port,profile),cwd=root,stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


def launch_game(root,port,profile):
    with start_game(root,port,profile) as child:
        return child.wait()


def pending_command(control):
    """The Windows launcher writes complete lines on our private redirected pipe."""
    import _winapi, msvcrt
    # A zero-size peek returns (bytes_available, bytes_left_in_message).
    available, _ = _winapi.PeekNamedPipe(msvcrt.get_osfhandle(control.fileno()),0)
    return control.readline(100).strip() if available else None


def keep_guest(child, visitor, control, report, read=pending_command, *, receiving=None):
    # Keep the same UE child, local port and profile even across a change of host port.
    # No probe traffic, launcher window activation or extra reader surviving game exit.
    last = "UP"
    while True:
        try:
            return child.wait(timeout=.25)
        except subprocess.TimeoutExpired:
            pass
        try:
            state = visitor.link
            if receiving:
                visit=visitor.last_dock
                if visit and visit["voyage"]==receiving["voyage"]:
                    report("RESTORED "+receiving["berth"])
                    receiving=None
            if state != last:
                report("LINK "+state)
                last = state
            line = read(control)
            if line is None:
                continue
            if not line:
                return child.wait()
            if visitor.link != "DOWN":
                report("LINK "+visitor.link)
                continue
            try:
                verb, _, code = line.partition(" ")
                if verb != "REJOIN":
                    raise RoomError("invite")
                visitor.reconnect(code)
            except RoomError as exc:
                if visitor.link == "DOWN":
                    report("RETRY "+str(exc))
                    continue
            last = visitor.link
            report("LINK "+last)
        except (BrokenPipeError, OSError, ValueError):
            # Loss of the launcher's pipe must not tear down the player's running game.
            return child.wait()


from private_room import decode

def district_invite(value):
    if not value.startswith("ZG2-"):
        raise RoomError("invite")
    raw="ZG1-"+value[4:]
    try:
        decode(raw, True)
        return raw,True
    except RoomError:
        decode(raw, False)
        return raw,False


@contextmanager
def district_pilot(root,version,value,slot):
    """Same protocol for every pilot. Distinct scoped saves for local playtests."""
    import hashlib
    if slot not in ("1","2","3","4"):
        raise RoomError("profile")
    raw,local=district_invite(value)
    with visiting(raw,version,local,district=True) as visitor:
        folder=hashlib.sha256(("sector/"+visitor.world+"/"+slot).encode('ascii')).hexdigest()[:32]
        with exclusive(root,folder) as (profile,owner):
            visitor.hello(owner)
            with pilot(visitor,owner) as port:
                yield visitor,port,profile


def run_district(root,version,value,control,report):
    """Stop only when the standalone sector window ends its service."""
    from district_host import running
    with exclusive(root,"Sector") as (profile,_):
        with running(profile/"market.sqlite",value,version,local=value=="127.0.0.1") as (_,code):
            report("WORLD ZG2-"+code[4:])
            while True:
                line=control.readline(16)
                if not line or line.strip()=="STOP":return


def initial_renderer(profile):
    # Only a first, isolated sector launch may supply the initial renderer defaults.
    # Defer unused global compute pipelines. Do not disable material precaching.
    saved=profile/"Saved"
    check_path(saved,profile)
    if saved.exists():
        return False
    parent=profile
    for part in ("Saved","Config","Windows"):
        folder=parent/part
        check_path(folder,parent)
        folder.mkdir()
        parent=folder
    config=parent/"Engine.ini"
    check_path(config,parent)
    with config.open("x",encoding="ascii") as f:
        f.write("[SystemSettings]\nr.PSOPrecache.GlobalShaders=0\n")
    return True


def request_pad(visitor,control,report):
    """Check, wait or cancel without joining, renewing protection or starting UE."""
    while True:
        view=visitor.inspect_pad()
        if not view:return True,None
        state,pad=view["state"],view["berth"]
        report("PAD "+state.upper()+" "+pad)
        reply=control.readline(12).strip()
        if reply in ("","BACK"):return False,None
        if reply=="CHECK":continue
        if reply!="BOARD" or state=="busy":return False,None
        if state!="ready":
            if view!=visitor.inspect_pad():continue
            return True,None
        try:
            visitor.before_play(view)
        except RoomError as exc:
            if str(exc) in ("busy-01","busy-02","visit-replaced"):continue
            raise
        return True,view


def manage_guest(root, version, value, control, report, *, local=False, start=start_game, slot=None):
    target=district_pilot(root,version,value,slot) if slot is not None else guest_room(root,version,value,local=local)
    with target as (visitor,port,profile):
        report("READY "+("RETURN" if visitor.pinned else "-"))
        cmd=control.readline(12).strip()
        check=slot is not None and cmd=="CHECK"
        if not check and cmd!="PLAY":return
        status=None
        claimed=None
        try:
            if check:
                approved,claimed=request_pad(visitor,control,report)
                if not approved:
                    report("BACK")
                    return
            if slot is not None:
                initial_renderer(profile)
                if not claimed:visitor.before_play()
            if check:report("BOARD "+(claimed["berth"] if claimed else "-"))
            with start(root,port,profile) as child:
                status = keep_guest(child,visitor,control,report,receiving=claimed)
        except OSError as exc:
            raise RoomError("client") from exc
        finally:
            if slot is not None:
                result=visitor.after_play(status==0)
                if result and status==0:report("PARK "+result)
        if status:
            raise RoomError("client")


def manage_games(root,port,profile,state,role,control,report,launch=launch_game):
    # The front end owns the lifetime of the room. Returning to the lobby
    # never launches anything until the pilot explicitly presses Play again.
    while control.readline(12).strip()=="PLAY":
        try:
            status=launch(root,port,profile)
        except OSError as failure:
            if role!="host" or state.read() not in ("ACTIVE","CHECKED"):
                raise RoomError("client") from failure
            status=-1
        if role!="host" or state.read() not in ("ACTIVE","CHECKED"):
            if status:raise RoomError("client")
            return
        report("LOBBY ERROR" if status else "LOBBY")


def main():
    root=HERE.parent
    if not (root/GAME).is_file():
        raise RoomError("location")
    version=(HERE/"room-build.txt").read_text("ascii").strip()
    if len(version)!=64 or not ID.fullmatch(version[:32]) or not ID.fullmatch(version[32:]):
        raise RoomError("version")
    role,_,value=sys.stdin.readline(100).strip().partition(' ')
    def report(line):
        print(line,flush=True)
    if role=="sector":
        run_district(root,version,value,sys.stdin,report)
    elif role=="resident":
        slot,_,code=value.partition(' ')
        manage_guest(root,version,code,sys.stdin,report,slot=slot)
    elif role=="join":
        manage_guest(root,version,value,sys.stdin,report)
    else:
        state=GuestState()
        with room(root,version,role,value,presence=state) as (code,port,profile):
            report("READY "+code)
            with notify(state,report):
                manage_games(root,port,profile,state,role,sys.stdin,report)
    print("DONE",flush=True)


if __name__=="__main__":
    try:
        main()
    except RoomError as error:
        print("ERROR "+str(error),flush=True)
        sys.exit(2)
    except (OSError,sqlite3.Error,UnicodeError):
        print("ERROR storage",flush=True)
        sys.exit(3)

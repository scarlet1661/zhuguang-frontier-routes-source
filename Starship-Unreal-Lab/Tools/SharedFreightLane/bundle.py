"""Build a portable LAN kit from the pinned runtime only; exclude personal and audit data."""
import hashlib
import json
from pathlib import Path
import zipfile
from build import BASE, HERE, LAB, OUT


def launcher_files():
    return {"LAN-Join.cmd":HERE/"join.cmd","LAN-Host.cmd":HERE/"host.cmd","server/host.py":HERE/"host.py",
            "Local-Two-Pilots.cmd":HERE/"local_pilots.cmd","server/local_pilots.py":HERE/"local_pilots.py",
            **{"server/"+name: LAB/"Server"/name for name in
               ("entry_gateway.py","freight_lane.py","freight_receipts.py","lane_order_api.py","lane_berths.py")}}

def make_bundle():
    spec=json.loads((OUT/"isolated.json").read_bytes())
    base=json.loads((BASE/"isolated.json").read_bytes())
    root=Path(spec["root"]);exe=Path(spec["exe"])
    out=OUT/"LAN";out.mkdir(exist_ok=True)
    kit=out/"Wayfarer-Freight-LAN.zip"
    with zipfile.ZipFile(kit.with_suffix(".partial"),"w",allowZip64=True) as archive:
        for name,expected in base["hashes"].items():
            rel=Path(name)
            if rel.parts[0] not in ("Engine","WayfarerCandidate") and name!="NOTICES.txt":continue
            if rel.suffix==".pdb":continue
            assert not {"playerdata","saved","automation","laneuser"}.intersection(s.lower() for s in rel.parts)
            src=root/rel
            with src.open("rb") as f:
                assert hashlib.file_digest(f,"sha256").hexdigest()==(spec["sha256"] if src==exe else expected),name
            archive.write(src,name)
        for name,src in launcher_files().items():
            data=src.read_bytes()
            if name.endswith(".cmd"):data=data.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
            target=root/name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.is_file() or target.read_bytes()!=data:
                temp=target.with_suffix(".installing")
                temp.write_bytes(data)
                temp.replace(target)
            archive.writestr(name,data)
        archive.writestr("双机接入.txt",(
            "一台电脑：解压到可写目录，双击 Local-Two-Pilots.cmd（需要 Python 3）。左右两窗各点「继续游戏」。"
            "设好自动航线后可切到另一个窗口，后台船会继续航行。手动暂停仍然有效。"
            "下次从同一目录启动，两名飞行员各自续档。退出时先在两个游戏里分别保存并退出。\r\n"
            "两台电脑：在同一局域网各自解压。主机需要 Python 3，运行 LAN-Host.cmd，输入自己的局域网 IPv4 并保留窗口。"
            "两端各运行 LAN-Join.cmd，填主机显示的地址。服务用 TCP 18746。\r\n"
            "会船：两艘红隼均从启明港接备件运单。一人先运到石脊，接返程矿料，等另一人进近时再离港。\r\n"
        ).encode("utf-8-sig"))
    kit.with_suffix(".partial").replace(kit)
    with zipfile.ZipFile(kit) as archive:assert archive.testzip() is None
    return kit

if __name__=="__main__":print(make_bundle())

"""Double-click LAN-Host.cmd on the host and use the printed address on both computers."""
import ipaddress
from pathlib import Path
import socket
from http.server import ThreadingHTTPServer
from entry_gateway import EntryHandler
from freight_lane import FreightLane

if __name__=="__main__":
    print("Host interfaces:",", ".join(socket.gethostbyname_ex(socket.gethostname())[2]))
    host=ipaddress.IPv4Address(input("LAN IPv4 of this computer: ").strip())
    if not any(host in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
        raise SystemExit("Choose one of this host's private LAN addresses.")
    with ThreadingHTTPServer((str(host),18746),EntryHandler) as server:
        server.lane=FreightLane(Path(__file__).resolve().parent/"lane.sqlite")
        print(f"Both pilots: open LAN-Join.cmd and enter {host}. Keep this window open.")
        try: server.serve_forever()
        except KeyboardInterrupt: pass
        finally: server.lane.db.close()

"""Publish the current project source tree to the private GitHub repo through the REST API.

The workstation has no git binary, so this writes blobs/trees/commits directly with the
same file selection rules as backup_project_sources.py and moves refs/heads/main only
after every blob is uploaded.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

R = Path(__file__).resolve().parents[3]
REPO = "scarlet1661/zhuguang-frontier-routes-source"
API = "https://api.github.com/repos/" + REPO

# Track only the project-level entry points. Per-user overrides and conversation
# caches stay on this computer.
entry_points = ("AGENTS.md", "Starship-Unreal-Lab/.claude/settings.json", "Starship-Unreal-Lab/.mcp.json")

bases = {
    "Starship-Unreal-Lab": ["Plugins/WayfarerRuntime/Source", "Plugins/WayfarerRuntime/Config",
                            "Config", "Server", "Tools", "Docs", "SourceData"],
    "Starship-Interior": ["scripts", "src", "scenes", "script_templates", "feature_profiles",
                          "docs", "tools", "collaboration", "artifacts/gameplay-art"],
    "Starship-Unity-Lab": ["Assets", "Packages", "ProjectSettings", "Tools", "Docs"],
}
exts = set("cpp h hpp c cs inl gd gdshader tscn csproj sln py ps1 psd1 psm1 sh bat cmd js "
           "cjs mjs ts css html sql ini cfg toml uplugin uproject godot asmdef asmref md yml "
           "yaml usf ush".split())
skip = {"artifacts", "build", "builds", "binaries", "obj", "bin", "logs", "node_modules",
        "private", "saved", "savedgames", "saves", "backups", "__pycache__", ".git",
        ".local-secrets", "fixtures-private", "site-packages", "verification", "evidence",
        "thirdparty", "third_party", "vendor", "local-secrets", "credentials", "playerdata",
        "userconfig", "drafts", "submissions", "orders", "workrelay", "userdata"}
unsafe = re.compile(r"(^|[-_.])(credentials?|secrets?|passwords?|tokens?|private[-_]?key|"
                    r"access[-_]?key|auth[-_]?cache)([-_.]|$)", re.I)
secret = re.compile(rb"-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|"
                    rb"(?:gh[pousr]_[A-Za-z0-9]{26,}|github_pat_[A-Za-z0-9_]{35,}|"
                    rb"AIza[0-9A-Za-z_-]{35}|AKIA[A-Z0-9]{16}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{32,})")


def allowed(path):
    if path in entry_points:
        return True
    # Both are first-haul build inputs. Keep other TSV and external shaders out.
    if path in ("Starship-Unreal-Lab/Tools/K01FirstHaul/legacy59.tsv",
                "Starship-Unreal-Lab/Tools/K01FirstHaul/ValleyAir.hlsl"):
        return True
    a = path.split("/")
    name = a[-1]
    ext = name.rpartition(".")[2].lower()
    if a[:2] == ["Starship-Interior", "artifacts"] and len(a) > 3 and a[2] == "gameplay-art":
        # These include units are compiled directly into FirstHaul.
        # Restrict them to the top of the matching artwork candidate.
        unit = (len(a) == 6 and a[3] == "ART-SHIP-K01-interior-detail-v1"
                and any(name == fn and re.fullmatch("candidate-firsthaul-" + stem + r"-[0-9]{2}", a[4])
                        for stem, fn in (("yard", "yard.inl"), ("uplink", "relay_work.inl"),
                                         ("lighter", "lighter.inl"), ("aquifer", "glasshouse.inl"))))
        # Source of the oblique dry dock, read by the station generator.
        unit = unit or a[3:] == ["ART-SHIP-K01-interior-detail-v1",
                                 "candidate-firsthaul-dawn-11", "dawn.inl"]
        return ((unit or ext in ("py", "gd", "ps1", "js", "cs", "cpp", "h", "sh"))
                and not any(x.lower() in skip for x in a[2:]) and not unsafe.search(name))
    if len(a) < 2 or a[0] not in bases or any(x.lower() in skip for x in a) or unsafe.search(name):
        return False
    if len(a) == 2:
        return (name in ("AGENTS.md", "CLAUDE.md", "README.md", ".gitignore", "project.godot")
                or ext == "uproject" or path == "Starship-Unreal-Lab/opencode.json")
    if not any(path.startswith(a[0] + "/" + b + "/") for b in bases[a[0]]) \
            and not path.endswith("/WayfarerRuntime.uplugin"):
        return False
    if a[1] == "artifacts":
        return ext in ("py", "gd", "ps1", "js", "cs", "cpp", "h", "sh")
    if ext == "json":
        return name in ("manifest.json", "packages-lock.json", "package.json", "tsconfig.json") \
            or (a[1] in ("SourceData", "Config") and len(a) <= 4)
    return ext in exts


def local_tree():
    current = {}
    for rel in entry_points:
        source = R / rel
        if source.is_file() and not source.is_symlink():
            current[rel] = source
    for base, subs in bases.items():
        root = R / base
        if root.is_dir():
            for p in root.iterdir():
                if p.is_file() and allowed(p.relative_to(R).as_posix()):
                    current[p.relative_to(R).as_posix()] = p
        for sub in subs + (["Plugins/WayfarerRuntime"] if base == "Starship-Unreal-Lab" else []):
            for dr, ds, fs in os.walk(root / sub):
                ds[:] = [d for d in ds if d.lower() not in skip
                         and not (Path(dr) / d).is_symlink()]
                for n in fs:
                    p = Path(dr) / n
                    rel = p.relative_to(R).as_posix()
                    if allowed(rel) and not p.is_symlink() and p.stat().st_size < 16 * 1024 ** 2:
                        current[rel] = p
    return current


def token():
    import ctypes
    from ctypes import wintypes
    adv = ctypes.windll.advapi32

    class CRED(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
                    ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
                    ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
                    ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
                    ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD),
                    ("Attributes", ctypes.c_void_p), ("TargetAlias", wintypes.LPWSTR),
                    ("UserName", wintypes.LPWSTR)]
    p = ctypes.POINTER(CRED)()
    if not adv.CredReadW("git:https://github.com", 1, 0, ctypes.byref(p)):
        raise SystemExit("no stored GitHub credential")
    try:
        raw = ctypes.string_at(p.contents.CredentialBlob, p.contents.CredentialBlobSize)
    finally:
        adv.CredFree(p)
    blob = raw.decode("utf-16le").strip()
    if not re.fullmatch(r"gh[pousr]_[A-Za-z0-9]{36}", blob):
        raise SystemExit("stored credential is not a GitHub token")
    return blob


def call(url, body=None, method=None, token_value=None, tries=4):
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Authorization": "token " + token_value,
                                              "User-Agent": "zg-source-publish",
                                              "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf8", "replace")[:400]
            if e.code == 429 or (e.code == 403 and (
                    'rate limit' in detail.lower() or e.headers.get("Retry-After")
                    or e.headers.get("X-RateLimit-Remaining") == "0")):
                retry = int(e.headers.get("Retry-After") or 60)
                if e.headers.get("X-RateLimit-Remaining") == "0":
                    retry = max(retry, int(e.headers.get("X-RateLimit-Reset") or 0) - int(time.time()) + 1)
                if attempt + 1 == tries:
                    raise SystemExit(f"GitHub rate limit, wait at least {retry} seconds")
                time.sleep(max(retry, 60 * 2 ** attempt))
                continue
            if e.code in (500, 502, 503) and attempt + 1 < tries:
                time.sleep(2 + 3 * attempt)
                continue
            raise SystemExit(f"HTTP {e.code} {url} {detail}")
    raise SystemExit("gave up on " + url)


def build_entries(changed, payload, upload):
    # Keep a normal source checkpoint in one Git tree request. Decoding UTF-8
    # without newline conversion preserves CRLF and BOM in the resulting blobs.
    paths = sorted(changed)
    total = sum(len(payload[p]) for p in paths)
    if total <= 4 * 1024**2 and len(paths) <= 2000:
        try:
            rows = [{"path": p, "mode": "100644", "type": "blob",
                     "content": payload[p].decode("utf8")} for p in paths]
            if len(json.dumps(rows)) <= 6 * 1024**2:
                return rows
        except UnicodeDecodeError:
            pass  # Non-UTF8 source requires a byte-preserving Git blob.
    for done, rel in enumerate(paths, 1):
        upload(rel)
        if done % 25 == 0:
            print("uploaded", done, "/", len(paths), flush=True)
    return [{"path": p, "mode": "100644", "type": "blob", "sha": changed[p]}
            for p in paths]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true")
    parser.add_argument("--paths", nargs="+", help="Update only the listed repository paths; never remove other entries")
    parser.add_argument("--message", default="逐光：当前源码工作树快照（含 R26 细节件与工具）")
    args = parser.parse_args()
    tok = token()

    if args.paths:
        files = {}
        for rel in args.paths:
            path = R / rel
            if (not allowed(rel) or not path.is_file() or not path.resolve().is_relative_to(R)
                    or path.resolve().relative_to(R).as_posix() != rel):
                raise SystemExit("Path outside project source selection: " + rel)
            files[rel] = path
    else:
        files = local_tree()
    payload = {}
    withheld = []
    for rel, path in files.items():
        data = path.read_bytes()
        if rel in entry_points and rel.endswith(".json"):
            config = json.loads(data)
            if rel.endswith(".mcp.json"):
                servers = config.get("mcpServers", {})
                if (set(config) != {"mcpServers"} or set(servers) != {"zhuguang-history"}
                        or set(servers["zhuguang-history"]) != {"type","command","args"}):
                    raise SystemExit("Review changed project MCP configuration before publishing")
            elif set(config) != {"hooks"}:
                raise SystemExit("Review changed project hook configuration before publishing")
        if len(data) >= 16 * 1024 ** 2 or b"\0" in data[:2048] or secret.search(data):
            withheld.append(rel)
            continue
        payload[rel] = data
    head = call(f"{API}/git/ref/heads/main", token_value=tok)["object"]["sha"]
    commit = call(f"{API}/commits/{head}", token_value=tok)
    tree = call(f"{API}/git/trees/{commit['commit']['tree']['sha']}?recursive=1", token_value=tok)
    remote = {e["path"]: e for e in tree["tree"] if e["type"] == "blob"}
    if tree.get("truncated"):
        raise SystemExit("remote tree listing truncated")

    def blob_sha(data):
        return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

    desired = {rel: blob_sha(data) for rel, data in payload.items()}
    changed = {rel: sha for rel, sha in desired.items()
               if rel not in remote or remote[rel]["sha"] != sha}
    removed = [] if args.paths else sorted(p for p in remote if p not in desired)
    print(json.dumps(dict(files=len(desired), changed=len(changed), removed=len(removed),
                          withheld=len(withheld), head=head,
                          budgetBytes=sum(len(payload[p]) for p in changed)), indent=1))
    if removed:
        print("REMOVED", removed[:40])
    if args.paths and withheld:
        raise SystemExit("A selected file did not pass the source filter")
    if args.push is False:
        print("dry run; pass --push to upload")
        return
    if not changed and not removed:
        print("Already up to date", head)
        return

    def upload(rel):
        body = {"content": base64.b64encode(payload[rel]).decode(), "encoding": "base64"}
        got = call(f"{API}/git/blobs", body, method="POST", token_value=tok)
        if got["sha"] != desired[rel]:
            raise SystemExit("blob mismatch " + rel)
        return rel

    entries = build_entries(changed, payload, upload)
    entries += [{"path": p, "mode": "100644", "type": "blob", "sha": None} for p in removed]
    new_tree = call(f"{API}/git/trees", {"base_tree": commit["commit"]["tree"]["sha"],
                                         "tree": entries}, method="POST", token_value=tok)
    check_tree = call(f"{API}/git/trees/{new_tree['sha']}?recursive=1", token_value=tok)
    observed = {e['path']: e['sha'] for e in check_tree['tree'] if e['type'] == 'blob'}
    expected = {p: e['sha'] for p, e in remote.items() if p not in removed}
    expected.update(changed)
    if check_tree.get('truncated') or observed != expected:
        raise SystemExit("New tree did not match source hashes; main unchanged")
    new_commit = call(f"{API}/git/commits",
                      {"message": args.message, "tree": new_tree["sha"], "parents": [head]},
                      method="POST", token_value=tok)
    call(f"{API}/git/refs/heads/main", {"sha": new_commit["sha"], "force": False},
         method="PATCH", token_value=tok)
    check = call(f"{API}/git/ref/heads/main", token_value=tok)["object"]["sha"]
    # The Git ref endpoint can briefly serve the old head immediately after PATCH.
    # Only retry that stale read. Never replay a write or advance over another author.
    for delay in (1,2,4,8):
        if check != head:
            break
        time.sleep(delay)
        check = call(f"{API}/git/ref/heads/main", token_value=tok)["object"]["sha"]
    if check != new_commit["sha"]:
        raise SystemExit(f"remote main {check} differs from the verified snapshot {new_commit['sha']}")
    receipt = dict(repo=REPO, main=check, previous=head, files=len(remote)+len(desired.keys()-remote.keys())-len(removed), changed=len(changed),
                   removed=removed, withheld=sorted(withheld))
    if args.paths:
        receipt["selected"] = sorted(files)
    out = Path(__file__).resolve().parents[2] / "Automation/Evidence/SourcePublish/github-main.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(json.dumps(receipt, ensure_ascii=False, indent=1).encode())
    print("PUSHED", check, out)


if __name__ == "__main__":
    main()

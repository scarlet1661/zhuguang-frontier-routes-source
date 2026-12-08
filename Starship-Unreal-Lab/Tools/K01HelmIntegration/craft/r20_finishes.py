"""Apply the transferred route print and the two revised footplate roughness maps."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import sys

from r20_dispatch_card import prepare as route_print
from r20_foot_finish import prepare as heel_grain


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


def main():
    p = ArgumentParser()
    p.add_argument("native", type=Path)
    p.add_argument("--prepare-only", type=Path)
    args = p.parse_args()
    out = args.native.resolve()
    if out.name != "native-r20":
        raise ValueError("Select the isolated R20 host")
    base = out.with_name("native-r19")
    target = (args.prepare_only or out / "textures").resolve()
    plan = route_print(base, target) | heel_grain(base, target)
    write((target if args.prepare_only else out) / "whole-cabin-surfaces.json", plan)
    if args.prepare_only:
        return
    os.environ["K01_NATIVE_OUT"] = str(out)
    native = Path(__file__).resolve().parents[1] / "native"
    sys.path.insert(0, str(native))
    import build_native as host
    host.run("r20-paper-and-footplate-maps", [
        host.engine, host.project, "-run=pythonscript", f"-script={native/'ue_finish_cabin_r9.py'}",
        "-NoShaderCompile", *host.flags])
    bound = read(out / "whole-cabin-finish-readback.json")
    expected = {name: {key: spec["after"] for key, spec in r["maps"].items()} for name,r in plan.items()}
    if bound != expected:
        raise ValueError(("Native material readback mismatch", bound, expected))
    bindings = read(out / "native-surface-bindings.json")
    for name, channels in bound.items():
        bindings[name].update(channels)
    write(out / "native-surface-bindings.json", bindings)


if __name__ == "__main__":
    main()

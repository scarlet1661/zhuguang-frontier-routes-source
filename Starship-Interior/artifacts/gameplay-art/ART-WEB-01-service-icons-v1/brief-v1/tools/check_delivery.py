"""WEB-ART-01 output-format checks; does not certify aesthetics or in-game use."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image


def check(task_file, root):
    task = json.loads(task_file.read_text(encoding="utf-8"))
    rows = []

    def record(name, run):
        try:
            run()
            rows.append({"check": name, "passed": True})
        except (AssertionError, ValueError, OSError, ET.ParseError, KeyError, TypeError) as exc:
            rows.append({"check": name, "passed": False, "reason": str(exc)})

    def require(ok, why):
        if not ok:
            raise AssertionError(why)

    bindings = json.loads((root / "bindings.json").read_text(encoding="utf-8"))
    icons = bindings["icons"]
    require(isinstance(icons, list), "icons must be a list")
    entries = {i["id"]: i for i in icons}
    require(len(entries) == len(icons), "duplicate id")
    permitted = {i["id"]: i for i in task["icons"]}
    require(set(entries) <= set(permitted), "out-of-scope icon id")
    required = {k for k, i in permitted.items() if i["priority"] == "main"}
    require(required <= entries.keys(), "missing main icons: " + str(sorted(required - entries.keys())))
    for flag in ("installed", "unrealVerified", "gpuVerified"):
        require(bindings.get(flag) is False, flag + " must be false")

    allowed = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "title", "desc"}
    for icon_id, binding in entries.items():
        def validate_svg():
            src = root / "source" / "svg" / (icon_id + ".svg")
            doc = ET.fromstring(src.read_bytes())
            require(doc.tag.split("}")[-1] == "svg", "root is not svg")
            viewbox = [float(n) for n in doc.get("viewBox", "").replace(",", " ").split()]
            require(viewbox == [0, 0, 64, 64], "viewBox must be 0 0 64 64")
            require(doc.get("width") == "64" and doc.get("height") == "64", "SVG width/height must be 64")
            for node in doc.iter():
                require(node.tag.split("}")[-1] in allowed, "unsupported SVG element " + node.tag)
                for key, value in node.attrib.items():
                    key = key.split("}")[-1].lower()
                    require(key not in {"href", "style", "filter", "class"} and not key.startswith("on"), "unsupported SVG attribute " + key)
                    require("url(" not in value.lower(), "external or linked paint")
                    if key in {"fill", "stroke"}:
                        require(value.lower() in {"#ffffff", "none"}, "paint must be #FFFFFF or none")
            require(binding["source"] == f"source/svg/{icon_id}.svg", "source path mismatch")
            require(binding["uiTarget"] == permitted[icon_id]["uiTarget"], "UI target mismatch")
            require(binding.get("label") == permitted[icon_id]["label"], "label mismatch")
            require(binding.get("tintable") is True and binding.get("alpha") == "straight", "tint/alpha contract mismatch")
        record(icon_id + ":svg-and-binding", validate_svg)
        for size in task["exportSizes"]:
            def validate_png(size=size):
                rel = f"textures/{size}/{icon_id}.png"
                require(binding["textures"][str(size)] == rel, "texture path mismatch")
                with Image.open(root / rel) as image:
                    require(image.format == "PNG" and image.mode == "RGBA", "must be PNG RGBA8")
                    require(image.size == (size, size), "incorrect dimensions")
                    for channel in image.split()[:3]:
                        require(channel.getextrema() == (255, 255), "RGB must stay white; use straight alpha")
                    alpha = image.getchannel("A")
                    bounds = alpha.getbbox()
                    require(bounds is not None and alpha.getextrema()[1] >= 240, "empty/faint glyph")
                    margin = math.ceil(size / 32)
                    require(bounds[0] >= margin and bounds[1] >= margin and bounds[2] <= size-margin and bounds[3] <= size-margin, "transparent outer margin missing")
            record(f"{icon_id}:png-{size}", validate_png)

    def validate_delivery():
        for rel in ("preview/contact-sheet.png", "preview/states.png", "preview/index.html", "REPORT.md"):
            require((root / rel).is_file(), "missing " + rel)
        require((root / "source/export.py").is_file() or (root / "source/export.js").is_file(), "export entry missing")
        for rel in ("preview/contact-sheet.png", "preview/states.png"):
            with Image.open(root / rel) as image:
                image.verify()
        for size in (16, 24):
            hashes = [hashlib.sha256((root / f"textures/{size}/{k}.png").read_bytes()).hexdigest() for k in entries]
            require(len(set(hashes)) == len(hashes), f"duplicate glyph images at {size}px")
    record("delivery-files-and-duplicates", validate_delivery)
    return {"task": task["task"], "passed": all(r["passed"] for r in rows), "scope": "resource structure only; visual review and engine integration not verified", "completedIcons": sorted(entries), "optionalMissing": sorted(set(permitted) - entries.keys()), "results": rows}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", type=Path, required=True)
    ap.add_argument("--delivery", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()
    try:
        report = check(args.task, args.delivery)
    except (AssertionError, ValueError, OSError, KeyError, TypeError) as exc:
        report = {"passed": False, "reason": str(exc)}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("passed", "optionalMissing", "reason") if k in report}, ensure_ascii=False))
    raise SystemExit(0 if report["passed"] else 1)

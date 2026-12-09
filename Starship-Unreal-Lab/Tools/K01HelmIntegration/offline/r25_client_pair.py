"""Pair the accepted R24 and R25 isolated Shipping frames only when their camera and file receipts agree."""
import json
from hashlib import file_digest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01HelmIntegration"
R24 = ROOT / "native-r24"
R25 = ROOT / "native-r25"
LABELS = {"whole": "整舱", "rear": "后门", "wall": "右壁风口", "overhead": "顶棚",
          "windscreen": "风挡上梁", "feet": "脚舱", "pilot-workspace-clean": "驾驶位正向"}
NAMES = ("whole", "rear", "wall", "overhead", "windscreen", "feet", "pilot-workspace-clean")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def pair(folder24, folder25, names, out):
    for native in (R24, R25):
        report = read(native / "isolated-shipping.json")
        if not report["passed"] or report["desktopInstalled"]:
            raise ValueError("An input capture was not an isolated ordinary client run")
    a_report, b_report = read(R24 / "isolated-shipping.json"), read(R25 / "isolated-shipping.json")
    if a_report["referenceSHA256"] != b_report["referenceSHA256"]:
        raise ValueError("The two runs used different offline camera references")
    a_camera = read(folder24 / "player-camera.json")
    b_camera = read(folder25 / "player-camera.json")
    if a_camera["clientSHA256"] != b_camera["clientSHA256"]:
        raise ValueError("Different ordinary client executable between R24 and R25")
    a_samples = {s["view"]: s for s in read(folder24 / "phase-108.json")["presentationMetrics"]["samples"]}
    b_samples = {s["view"]: s for s in read(folder25 / "phase-108.json")["presentationMetrics"]["samples"]}
    for name in names:
        a, b = a_samples[name], b_samples[name]
        if (a["eye"], a["rotation"], a["fov"]) != (b["eye"], b["rotation"], b["fov"]):
            raise ValueError("Different camera pose between R24 and R25: " + name)
    w, h, caption = 960, 540, 38
    canvas = Image.new("RGB", (2 * w, len(names) * (h + caption)), (24, 29, 31))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, name in enumerate(names):
        for j, (folder, tag, report) in enumerate((
                (folder24, "R24 已验实拍", a_report), (folder25, "R25 材质归族+新件", b_report))):
            image = folder / (name + ".png")
            images = report["captures"][folder.name]["images"]
            expected = images[name + ".png"]
            if digest(image) != expected:
                raise ValueError(("Frame identity differs from its run receipt", name, str(image)))
            x, y = j * w, i * (h + caption)
            with Image.open(image) as source:
                if source.size != (1920, 1080):
                    raise ValueError("Expected a full 1080p frame")
                canvas.paste(source.convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y + caption))
            draw.text((x + 12, y + 5), f"{tag}　{LABELS.get(name, name)}　·　普通客户端隔离实拍",
                      font=font, fill=(224, 230, 225))
    canvas.save(out, quality=94, subsampling=0)
    print(out)


if __name__ == "__main__":
    pair(R24 / "shipping/haven/1080", R25 / "shipping/haven/1080", NAMES,
         R25 / "r24-r25-shipping.jpg")

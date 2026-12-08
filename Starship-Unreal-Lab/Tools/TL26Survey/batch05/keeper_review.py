"""Run a single front locker change through isolated import and ordinary Shipping."""
import os
import shutil
import sys
from pathlib import Path

revision = {"--port-suit": "b6", "--suit-drape": "b6-r1"}[sys.argv[1]] if len(sys.argv) > 1 else "r2"
os.environ["WF_TL26_ENTRY_REVISION"] = revision
from entry_review import OUT, capture, read, sha, stage_mesh


def compare_port_suit():
    from PIL import Image, ImageDraw, ImageFont

    pair = read(OUT / "client-review.json")["originals"]["r2-entry-locker.png"]
    # One pixel per pixel; the empty outer wall stays visible in the linked full frames.
    crop = (408, 0, 904, 720)
    width = crop[2] - crop[0]
    board = Image.new("RGB", (width * 2 + 4, 760), "#232527")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("msyh.ttc", 21)
    labels = ("改前 · B6 挂装勘探服", "改后 · B6 R1 双袖自然垂挂") if revision == "b6-r1" else ("改前 · B5 R2", "改后 · B6 挂装勘探服")
    for index, (state, label) in enumerate(zip(("before", "after"), labels)):
        raw = Path(pair[state]["path"])
        assert sha(raw) == pair[state]["sha256"]
        x = index * (width + 4)
        with Image.open(raw) as frame:
            assert frame.size == (1280, 720)
            board.paste(frame.convert("RGB").crop(crop), (x, 40))
        draw.text((x + 12, 4), label + "　普通客户端", font=font, fill="white")
    directory = OUT / "review"
    directory.mkdir(exist_ok=True)
    board.save(directory / "locker-pair.png")


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "K01Bedding"))
    from galley_upper_client import use_host_shell
    from service_wall_b3_client import background_scope

    shell = shutil.which("pwsh.exe")
    if shell:
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task=OUT.name + " isolated entry inspection"):
        if not (OUT/"mounted/files.json").exists():
            stage_mesh()
        # The isolated-host and older TL26 observer scripts each import a local "scope".
        sys.modules.pop("scope", None)
        capture()
        if revision in ("b6", "b6-r1"):
            compare_port_suit()


if __name__ == "__main__":
    main()

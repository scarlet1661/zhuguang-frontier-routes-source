"""Index the original refrigerator and oven captures and pair the matched galley views."""
from PIL import Image, ImageDraw, ImageFont

from galley_open_client import IMAGES, OUT, game


def review():
    folder = OUT / "review"
    folder.mkdir(exist_ok=True)
    originals = {}
    for height in (720, 1080):
        client = OUT / "shipping" / str(height)
        ledger = game.read(client / "captures.json")
        rows = game.read(client / "phase-110.json")["presentationMetrics"]["samples"]
        shots = {}
        for filename in IMAGES:
            path = client / filename
            digest = ledger["images"][filename]
            assert game.digest(path) == digest
            with Image.open(path) as frame:
                assert frame.size == (height * 16 // 9, height)
            pose = next(row for row in rows if row["file"] == filename)
            shots[filename] = dict(pose, sha256=digest, original=str(path))
        for key in ("cameraLocal", "targetLocal", "fov"):
            assert shots[IMAGES[0]][key] == shots[IMAGES[1]][key]
        originals[str(height)] = shots

    board = Image.new("RGB", (1280, 1512), "#202627")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 23)
    for i, (name, label) in enumerate(zip(IMAGES[:2], ("双门关闭", "双门打开"))):
        y = 756 * i
        draw.text((16, y + 1), label + "    红隼厨房通道 · 隔离客户端 720p", font=font, fill="white")
        with Image.open(originals["720"][name]["original"]) as frame:
            board.paste(frame.convert("RGB"), (0, y + 36))
    board.save(folder / "galley-closed-open.jpg", quality=94, subsampling=0)
    # Keep a full-resolution crop of the narrow refrigerator and both racks together.
    # The complete, uncropped client photo stays in the ledger alongside it.
    with Image.open(originals["1080"]["fridge-open.png"]["original"]) as fridge:
        crop = (752, 12, 1218, 949)
        fridge.crop(crop).save(folder / "fridge-detail-1080.png")
    game.write(folder / "originals.json", dict(base="MAIN809", desktopInstalled=False,
                                                shots=originals, fridgeDetailCrop=crop))


if __name__ == "__main__":
    review()

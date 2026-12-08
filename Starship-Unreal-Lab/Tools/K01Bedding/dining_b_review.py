"""Make contact sheets from the original Shipping frames and index their hashes."""
from PIL import Image, ImageDraw, ImageFont

from dining_b_camera import OUT, game


def review():
    output = OUT / "review"
    output.mkdir(exist_ok=True)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 27)
    records = {}
    for name, label in (("galley.png", "厨房通道"), ("meal.png", "船员桌"), ("hob.png", "灶台斜侧")):
        record = {}
        board = Image.new("RGB",(1280,1524),"#202627")
        titles = ImageDraw.Draw(board)
        for i, (state, title) in enumerate((("before","原厨房与船员桌"),("finish","B · 高柜厨房与餐位"))):
            folder = OUT / "shipping" / state / "720"
            receipt = game.read(folder / "captures.json")
            source = folder / name
            assert game.digest(source) == receipt["images"][name]
            sample = next(s for s in receipt["samples"] if s["file"] == name)
            record[state] = {"file": str(source), "sha256": receipt["images"][name],
                             "eye": sample["cameraLocal"],"rotation": sample["rotation"],"fov": sample["fov"]}
            with Image.open(source) as img:
                assert img.size == (1280,720)
                board.paste(img.convert("RGB"), (0, i*762+42))
            titles.text((15,i*762+2), f"{label}    {title}    720p 客户端实拍",font=font,fill="white")
        assert all(record["before"][key] == record["finish"][key] for key in ("eye","rotation","fov"))
        comparison = output / (name.removesuffix(".png") + "-comparison.jpg")
        board.save(comparison, quality=93, subsampling=0)
        record["comparison"] = str(comparison)
        records[name] = record
    meshes = game.read(OUT / "native-reopen.json")
    meshes.update(game.read(OUT / "finish/native-reopen.json"))
    shots = {}
    for height in (720,1080):
        for state in ("before","finish"):
            folder = OUT / "shipping" / state / str(height)
            ledger = game.read(folder / "captures.json")
            for sample in ledger["samples"]:
                filename = sample["file"]
                with Image.open(folder / filename) as frame:
                    assert frame.size == (height*16//9,height)
                assert game.digest(folder / filename) == ledger["images"][filename]
                if state == "finish":
                    for key, count in sample["lockerParts"].items():
                        assert sample["visible"][key] and count == sum(meshes[key]["lods"][0]["counts"]), key
            shots[f"{state}-{height}"] = ledger["images"]
    game.write(output / "matched.json", dict(baseVersion=809,desktopInstalled=False,images=records,
                                             shipping=shots,visibleMeshesMatchReopenedGeometry=True))


if __name__ == "__main__":
    review()

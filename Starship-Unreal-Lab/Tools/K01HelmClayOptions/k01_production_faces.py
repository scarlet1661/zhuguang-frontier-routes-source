"""Redraw the two flight tapes, retaining the registered K-01 horizon and port state."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def draw(source, destination):
    image = Image.open(source).convert("RGB")
    if image.size != (1760, 864):
        raise ValueError("Expected the native bonded display raster")
    pen = ImageDraw.Draw(image)
    field = image.getpixel((30, 148))
    ink, sub, cyan, index = "#e1e9db", "#9eafb0", "#89bdc2", "#e1b675"
    pen.rectangle((30, 126, 756, 711), fill=field)
    def write(x, y, label, size, colour, anchor="lm", mono=False):
        font = ImageFont.truetype("C:/Windows/Fonts/" + ("consola.ttf" if mono else "msyh.ttc"), size)
        pen.text((x, y), label, font=font, fill=colour, anchor=anchor)
    for x, signed in ((53, False), (422, True)):
        write(x, 182, "垂直速度" if signed else "相对速度", 37, cyan)
        rail = x + 159
        yzero = 392 if signed else 498
        count = range(-5, 6) if signed else range(9)
        step = 29 if signed else 34
        low, high = yzero - max(count)*step, yzero - min(count)*step
        pen.rectangle((rail-1, low-3, rail+89, high+3), fill="#15252a")
        pen.line((rail, low, rail, high), fill="#51656a", width=3)
        for tick in count:
            y = yzero - tick*step
            major = tick % 2 == 0
            pen.line((rail, y, rail + (19 if major else 10), y), fill=sub, width=3)
            if major:
                label = f"{tick:+d}" if signed and tick else str(tick if signed else tick*5)
                write(rail+31, y, label, 27, sub, mono=True)
        x1 = x+145
        pen.polygon([(x-3,yzero-26),(x1-18,yzero-26),(x1,yzero),
                     (x1-18,yzero+26),(x-3,yzero+26)], fill="#1d3033", outline=cyan, width=2)
        pen.polygon([(rail-12,yzero),(rail-3,yzero-6),(rail-3,yzero+6)],fill=index)
        write(x+106, yzero, "0.0", 48, ink, "rm", True)
        write(x+45, yzero+53, "m/s", 29, sub, "mm", True)
        pen.line((x,590,x+291,590), fill="#3c4e53", width=2)
        write(x, 645, "起落架" if signed else "推力", 31, sub)
        write(x+288, 645, "锁定" if signed else "0 %", 37, "#b4dbcf", "rm")
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination)


if __name__ == "__main__":
    import sys
    draw(Path(sys.argv[1]), Path(sys.argv[2]))

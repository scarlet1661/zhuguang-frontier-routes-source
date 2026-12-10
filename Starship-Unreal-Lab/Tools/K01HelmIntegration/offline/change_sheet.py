"""Before/after sheet for the player with every changed area boxed and numbered on both sides.

The boxes come from the difference of the two client photographs, never from memory: pixels more than THRESHOLD
grey levels apart are pooled into CELL-pixel cells, cells with enough changed pixels are merged with their
neighbours, and each group becomes one box. Some cameras drift between two captures of the same build (overhead,
sill-port, windscreen, visor-edge: lit upper wall and ceiling); list those under --ignore or judge them by eye.

Usage:
  change_sheet.py OLD_DIR NEW_DIR OUT.jpg --old-label "改前（R32）" --new-label "改后（R33）" \
      --view "feet|低头看脚舱|脚垫亮斑消失" --view "whole|舱后看整舱|" [--crop "pilot=0,480,1920,1080"]
OLD_DIR and NEW_DIR hold the same-named PNGs (e.g. native-r32/shipping/haven/1080).
A view whose note is empty and that has no box is titled as unchanged.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

THRESHOLD, CELL, FRACTION, PAD = 8, 40, .18, 12
RED, GREEN, TEXT = (255, 70, 60), (150, 220, 160), (225, 225, 225)


def changed_boxes(old, new):
    mask = ImageChops.difference(old.convert("L"), new.convert("L")).point(lambda v: 255 if v > THRESHOLD else 0)
    width, height = mask.width // CELL, mask.height // CELL
    pixels = mask.resize((width, height), Image.Resampling.BOX).load()
    cells = {(x, y) for x in range(width) for y in range(height) if pixels[x, y] > 255 * FRACTION}
    boxes = []
    while cells:
        stack = [cells.pop()]
        group = list(stack)
        while stack:
            x, y = stack.pop()
            for near in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if near in cells:
                    cells.remove(near)
                    stack.append(near)
                    group.append(near)
        if len(group) >= 2:
            xs, ys = [c[0] for c in group], [c[1] for c in group]
            boxes.append((min(xs) * CELL - PAD, min(ys) * CELL - PAD,
                          (max(xs) + 1) * CELL + PAD, (max(ys) + 1) * CELL + PAD))
    return sorted(boxes)


def build(old_dir, new_dir, out, views, old_label, new_label, crops=None, column=1100, source="普通客户端隔离实拍"):
    bold = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 26)
    plain = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
    rows, report = [], {}
    for name, title, note in views:
        old = Image.open(Path(old_dir) / (name + ".png")).convert("RGB")
        new = Image.open(Path(new_dir) / (name + ".png")).convert("RGB")
        if old.size != new.size:
            raise ValueError(("Photographs differ in size", name))
        boxes = changed_boxes(old, new)
        report[name] = boxes
        pair = []
        for image in (old, new):
            image = image.copy()
            draw = ImageDraw.Draw(image)
            for index, box in enumerate(boxes, 1):
                draw.rectangle(box, outline=RED, width=6)
                draw.text((box[0] + 8, max(0, box[1] - 36)), str(index), font=bold, fill=RED,
                          stroke_width=3, stroke_fill=(0, 0, 0))
            if crops and name in crops:
                image = image.crop(crops[name])
            pair.append(image.resize((column, round(image.height * column / image.width)), Image.Resampling.LANCZOS))
        rows.append((title, note, len(boxes), pair, old.height))
    sheet = Image.new("RGB", (2 * column, sum(r[3][0].height + 70 for r in rows)), (20, 24, 26))
    draw = ImageDraw.Draw(sheet)
    y = 0
    for title, note, count, pair, height in rows:
        if count:
            head = f"{title}　红框 = 改动处（共 {count} 处）" + ("：" + note if note else "")
        else:
            head = f"{title}　" + (note or "这个机位没有变化")
        draw.text((10, y + 4), head, font=bold, fill=(255, 120, 110) if count else GREEN)
        for side, image in enumerate(pair):
            draw.text((side * column + 10, y + 40), f"{(old_label, new_label)[side]}　{source} {height}p",
                      font=plain, fill=TEXT)
            sheet.paste(image, (side * column, y + 70))
        y += pair[0].height + 70
    sheet.save(out, quality=92)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("old_dir")
    parser.add_argument("new_dir")
    parser.add_argument("out")
    parser.add_argument("--old-label", required=True)
    parser.add_argument("--new-label", required=True)
    parser.add_argument("--view", action="append", required=True, help="name|title|note")
    parser.add_argument("--crop", action="append", default=[], help="name=left,top,right,bottom")
    args = parser.parse_args()
    views = [tuple((v.split("|") + ["", ""])[:3]) for v in args.view]
    crops = {c.split("=")[0]: tuple(int(n) for n in c.split("=")[1].split(",")) for c in args.crop}
    for name, boxes in build(args.old_dir, args.new_dir, args.out, views, args.old_label, args.new_label, crops).items():
        print(name, len(boxes), boxes)


if __name__ == "__main__":
    main()

# ART-GP-002 / 005B formal cargo labels (Claude): MOCK runtime text for the preview renders ONLY - transparent images covering
# exactly the contract's text-safe rectangles (P2 16.05 x 8.3 cm, P3 28.3 x 7.8 cm). Codex draws the real text at runtime with
# the installed font; nothing here is delivered as a texture. Layout per contract: P2 name left-aligned at the text area's left
# edge, em 2.6 (<= 3.0), units em 2.2; P3 centred, name em 3.6, units em 2.6. A name wider than the area is cut and ends in an
# ellipsis (Codex's MAIN-163 rule; the full name stays in the HUD) instead of shrinking the type.
# Usage: python preview_text.py <contract.json> <font dir> <out dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
C = json.load(open(sys.argv[1], encoding="utf-8")); FONTS, OUT = sys.argv[2:4]; os.makedirs(OUT, exist_ok=True); PX = 40
def F(cm, w): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), int(round(cm * PX)))
NAME, UNITS = (226, 238, 234, 255), (169, 188, 186, 255)
SAMPLES = {"food_S1": ("青禾食品 A", "1 U"), "medicine_S1": ("医疗物资", "1 U"), "ore_S1": ("封装矿料 A", "1 U"),
           "parts_L4": ("配套管路与备件", "4 U"), "neutral_S1": ("混合生活补给", "1 U")}
def fit(d, text, font, width):
    if d.textlength(text, font=font) <= width: return text, False
    while text and d.textlength(text + "…", font=font) > width: text = text[:-1]
    return text + "…", True
rows = {}
for kind, (em_n, em_u) in (("P2", (2.6, 2.2)), ("P3", (3.6, 2.6))):
    t = C["layouts"][kind]["textSafe"]; w, h = t["u"][1] - t["u"][0], t["v"][1] - t["v"][0]
    for key, (name, units) in SAMPLES.items():
        im = Image.new("RGBA", (int(round(w * PX)), int(round(h * PX))), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        fn, fu = F(em_n, "Medium"), F(em_u, "Regular"); shown, cut = fit(d, name, fn, im.width - 2)
        if kind == "P2":
            d.text((0, im.height * .36), shown, font=fn, fill=NAME, anchor="lm"); d.text((0, im.height * .80), units, font=fu, fill=UNITS, anchor="lm")
        else:
            d.text((im.width / 2, im.height * .36), shown, font=fn, fill=NAME, anchor="mm"); d.text((im.width / 2, im.height * .80), units, font=fu, fill=UNITS, anchor="mm")
        p = os.path.join(OUT, "mocktext_%s_%s.png" % (kind, key)); im.save(p); rows["%s_%s" % (kind, key)] = {"name": name, "shown": shown, "truncated": cut, "units": units}
json.dump(rows, open(os.path.join(OUT, "mocktext.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("MOCKTEXT_OK", json.dumps(rows, ensure_ascii=False))

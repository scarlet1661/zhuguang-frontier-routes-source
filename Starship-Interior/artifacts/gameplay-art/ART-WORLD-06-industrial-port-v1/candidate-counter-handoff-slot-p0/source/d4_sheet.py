import sys, os
sys.dont_write_bytecode = True
from PIL import Image
V = sys.argv[1]
a = Image.open(os.path.join(V, 'industrial-hall-counter_before_720.png')); b = Image.open(os.path.join(V, 'industrial-hall-counter_after_720.png'))
c = Image.new('RGB', (1280, 730), (40, 40, 40)); c.paste(a.crop((320, 250, 960, 600)).resize((640, 350)), (0, 0)); c.paste(b.crop((320, 250, 960, 600)).resize((640, 350)), (640, 0))
e1 = Image.open(os.path.join(V, 'industrial-hall-entry_before_720.png')); e2 = Image.open(os.path.join(V, 'industrial-hall-entry_after_720.png'))
box = (780, 420, 1020, 500); c.paste(e1.crop(box).resize((640, 213), Image.NEAREST), (0, 360)); c.paste(e2.crop(box).resize((640, 213), Image.NEAREST), (640, 360))
c.paste(e2.crop((640, 380, 1280, 540)).resize((640, 160)), (320, 575)) if False else None
c.save(os.path.join(V, 'cmp.png'))

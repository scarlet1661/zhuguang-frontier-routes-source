# ART-UI-12 motion stage (Claude): builds the clickable increment work-motion/motion.html from the frozen P0 page (read only; its SHA is
# checked against staging-p0/SHA256SUMS.txt, whose own SHA is the registered 26c531fa...). Only three edits: the title, the base image
# paths (../staging-p0/bases/, so no image is copied) and the injected motion layer (u12m_motion.js). Model, layout, copy and commands are
# P0's own code.
# Usage: python u12m_html.py <ART-UI-12 dir>
import sys, os, hashlib
K = sys.argv[1]; P0 = os.path.join(K, "staging-p0"); SRC = os.path.join(K, "source-motion"); OUT = os.path.join(K, "work-motion")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
assert sha(os.path.join(P0, "SHA256SUMS.txt")) == "26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462", "P0 package changed"
sums = {l[66:]: l[:64] for l in open(os.path.join(P0, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines()}
assert sums["session.html"] == sha(os.path.join(P0, "session.html")), "P0 session.html changed"
h = open(os.path.join(P0, "session.html"), encoding="utf-8").read(); mo = open(os.path.join(SRC, "u12m_motion.js"), encoding="utf-8").read()
T0, T1 = "推进舱抢修演练 · 紧凑 HUD 样板", "推进舱抢修演练 · 紧凑 HUD 动效增量"
assert h.count(T0) == 2 and h.count('"bases/') == 16 and h.count("</script></body></html>") == 1
h = h.replace(T0, T1).replace('"bases/', '"../staging-p0/bases/').replace("</script></body></html>", "</script>\n<script>\n" + mo + "\n</script></body></html>")
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, "motion.html"), "w", encoding="utf-8", newline="\n").write(h)
print("U12M_HTML", len(h), "P0 session", sums["session.html"][:8])

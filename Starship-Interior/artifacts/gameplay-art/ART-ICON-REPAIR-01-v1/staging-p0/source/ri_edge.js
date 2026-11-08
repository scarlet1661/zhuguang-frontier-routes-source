// ART-ICON-REPAIR-01 (Claude, MAIN398): independent SVG check - rasterise each delivered SVG with headless Edge (Chromium SVG renderer,
// --disable-gpu, device scale 1, transparent page) at 64 / 48 / 32 px, so ri_check.py can compare those alphas with the delivered PNGs.
// Usage: node ri_edge.js <config.json>   config = {"playwright": <playwright-core dir>, "edge": <msedge.exe>, "svgDir": ..., "outDir": ..., "names": [...], "sizes": [...]}
const fs = require('fs'), path = require('path');
const C = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const { chromium } = require(C.playwright);
(async () => {
  const browser = await chromium.launch({ executablePath: C.edge, headless: true, args: ['--disable-gpu', '--force-color-profile=srgb'] });
  const page = await browser.newPage({ deviceScaleFactor: 1, viewport: { width: 128, height: 128 } });
  fs.mkdirSync(C.outDir, { recursive: true });
  for (const name of C.names) {
    const b64 = fs.readFileSync(path.join(C.svgDir, name + '.svg')).toString('base64');
    for (const n of C.sizes) {
      await page.setContent(`<html><body style="margin:0;background:transparent"><img id="i" src="data:image/svg+xml;base64,${b64}" width="${n}" height="${n}" style="display:block"></body></html>`);
      await page.waitForFunction(() => document.getElementById('i').complete);
      const out = path.join(C.outDir, `${name}_${n}.png`);
      await page.locator('#i').screenshot({ path: out, omitBackground: true });
      console.log('RI_EDGE', name, n);
    }
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });

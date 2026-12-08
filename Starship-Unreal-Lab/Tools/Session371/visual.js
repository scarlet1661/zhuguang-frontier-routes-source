// Representative CPU prototype frames; these are not Shipping captures.
const [PW, EDGE, PKG, OUT] = process.argv.slice(2);
const {chromium} = require(PW), fs = require('fs'), path = require('path');
const {pathToFileURL} = require('url');
const crypto = require('crypto');
(async () => {
  fs.mkdirSync(OUT, {recursive:true});
  const browser = await chromium.launch({executablePath:EDGE, headless:true,
    args:['--disable-gpu','--disable-gpu-compositing']});
  const frames = [], errors = [];
  try {
    for (const height of [720,1080]) {
      const page = await browser.newPage({viewport:{width:height*16/9,height}});
      page.on('pageerror', e => errors.push(String(e)));
      page.on('requestfailed', r => errors.push(r.url()));
      for (const step of ['c-arrived-cancel-fk','t-c-crew-s0-fc','r-send-first']) {
        await page.goto(pathToFileURL(path.resolve(PKG,'session.html')).href+`?r=${height}&card=1&step=${step}`);
        await page.waitForFunction(() => window.__ready && (document.querySelector('#card .tcard') ||
          [...document.querySelectorAll('#card img')].every(i => i.complete && i.naturalWidth)));
        const file = path.resolve(OUT,`${step}-${height}.png`);
        await page.screenshot({path:file});
        frames.push({step,height,file,sha256:crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex'),
          state:await page.evaluate(() => __state())});
      }
      await page.close();
    }
  } finally { await browser.close(); }
  fs.writeFileSync(path.join(OUT,'frames.json'),JSON.stringify({task:'MAIN371',kind:'CPU HTML prototype',
    gpuVerified:false,osInput:false,frames,errors},null,2));
  console.log(JSON.stringify({frames:frames.length,errors}));
  if(errors.length) process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1;});

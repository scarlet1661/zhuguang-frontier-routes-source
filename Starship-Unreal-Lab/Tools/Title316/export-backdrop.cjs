// Export only the original art and CSS shade. L1-shade in the frozen author package is opaque.
// node export-backdrop.cjs <playwright-core> <Edge executable> <output PNG>
const { chromium } = require(process.argv[2]);
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { pathToFileURL } = require('node:url');

async function main() {
    const html = path.join(__dirname, '../../../Starship-Interior/artifacts/gameplay-art/ART-UI-08-title-v1/staging-p0/title-sample.html');
    if (crypto.createHash('sha256').update(fs.readFileSync(html)).digest('hex') !== '5c34c6f0dc7f97a80bdfeba7b1c39d23685f4b0fad271e058709151c5fabba3c')
        throw new Error('Title source revision changed');
    const output = path.resolve(process.argv[4]);
    const project = path.resolve(__dirname, '../..');
    if (output !== path.join(project, 'Content/Slate/Wayfarer298/title-hangar.png') &&
        !output.startsWith(path.join(project,'Automation/Evidence/Title316') + path.sep)) throw new Error('Unexpected output');
    const browser = await chromium.launch({executablePath:process.argv[3], headless:true, args:['--disable-gpu','--disable-background-networking','--disable-extensions']});
    try {
        const page = await browser.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1});
        await page.route(/^https?:/, route => route.abort());
        await page.goto(pathToFileURL(html).href + '?card=1&r=1080&state=new&reduced=1');
        await page.waitForFunction(() => window.__ready);
        await page.addStyleTag({content:'.card .name,.card .menu,.card .credits,.card .veil{visibility:hidden!important}'});
        await page.locator('.card').screenshot({path:output});
    } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode=1; });

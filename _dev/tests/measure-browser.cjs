// Loads the overlay and measure.js by address, then checks the measurements on a page
// with known faults. Same environment variables as overlay-browser.cjs.
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const path = require('node:path');
const http = require('node:http');
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const scripts = path.resolve(__dirname, '..', '..', 'design-steward', 'scripts');
const page_ = `<!doctype html><html lang="en"><meta name="viewport" content="width=device-width"><body style="margin:0;background:#fff;color:#111">
<h1 id="ok">Readable heading</h1>
<p id="faint" style="color:oklch(0.8 0 0)">Low contrast text</p>
<div style="background:#222"><p id="nested" style="color:#eee">Light on dark</p></div>
<div style="background:linear-gradient(#000,#fff)"><p id="gradient">Over a gradient</p></div>
<p>A sentence with <a id="inline" href="#x">a link</a> inside it.</p>
<button id="tiny" style="width:16px;height:16px;padding:0" aria-label="Close"></button>
<button id="nolabel" style="width:40px;height:40px"></button>
<div id="clip" style="width:80px;overflow:hidden;white-space:nowrap">A long line of text that is cut off</div>
<div style="overflow-x:auto;width:200px"><div id="scroller" style="width:900px">Allowed to scroll</div></div>
<div id="wide" style="width:600px;height:10px;background:#111"></div>
<img id="noalt" width="10" height="10" src="data:image/gif;base64,R0lGODlhAQABAAAAACw="></body></html>`;
const server = http.createServer((req, res) => {
  res.setHeader('Content-Type', 'text/html');
  if (req.url === '/strict') res.setHeader('Content-Security-Policy', "script-src 'self'");
  res.end(page_);
});
const loader = spawn(process.env.PYTHON || 'python', [path.join(scripts, 'overlay_server.py')]);

(async () => {
  const lines = JSON.parse(await new Promise(r => loader.stdout.once('data', d => r(d.toString()))));
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch({ headless: true, ...(process.env.PLAYWRIGHT_CHANNEL ? { channel: process.env.PLAYWRIGHT_CHANNEL } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const url = `http://127.0.0.1:${server.address().port}/`;
    await page.goto(url);
    assert.equal(await page.evaluate(lines.overlay), 'loaded');
    assert.equal(await page.evaluate(lines.measure), 'loaded');
    const before = await page.evaluate(() => document.body.innerHTML);
    const m = await page.evaluate(() => window.__DS_MEASURE__({ targets: ['#ok', '#nested', '#gradient', 'p', '#missing', '!!'] }));
    assert.equal(await page.evaluate(() => document.body.innerHTML), before, 'measuring must not change the page');
    const names = key => m[key].map(x => x.element);
    assert.equal(m.viewport.width, 390);
    assert.equal(m.pageScrollsSideways, true);
    assert.deepEqual(names('overflow'), ['#wide']);
    assert.deepEqual(names('lowContrast'), ['#faint']);
    assert.deepEqual(names('smallTargets'), ['#tiny']);
    assert.deepEqual(names('unlabeled'), ['#nolabel']);
    assert.deepEqual(names('clippedText'), ['#clip']);
    assert.deepEqual(names('images'), ['#noalt']);
    assert.equal(m.contrastNotMeasurable, 1);
    const [ok, nested, gradient, many, missing, invalid] = m.targets;
    assert.ok(Math.abs(ok.contrast - 18.88) < 0.05, String(ok.contrast));
    assert.ok(nested.contrast > 12);
    assert.equal(gradient.contrast, null);
    assert.ok(many.matches > 1);
    assert.equal(missing.matches, 0);
    assert.equal(invalid.error, 'invalid selector');
    // A strict site blocks loading by address; passing the contents still works.
    await page.goto(url + 'strict');
    assert.equal(await page.evaluate(lines.overlay), 'blocked');
    await page.evaluate(require('node:fs').readFileSync(path.join(scripts, 'critic-overlay.min.js'), 'utf8'));
    assert.equal(await page.evaluate(() => !!window.__CRITIC__), true);
    console.log(`PASS: load by address (${lines.overlay.length} characters), strict-site fallback, measurements`);
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; }).finally(() => { server.close(); loader.kill(); });

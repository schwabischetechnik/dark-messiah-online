const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
(async () => {
  const browser = await chromium.launch({executablePath: process.env.BROWSER_PATH});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    for (const width of [1440, 390, 320]) {
      await page.setViewportSize({width, height: 900});
      for (const file of ['index', 'de']) {
        await page.goto(pathToFileURL(path.resolve('docs', file+'.html')).href);
        const buttons = page.locator('.tabs button');
        assert.equal(await buttons.count(), 7);
        if (process.env.SITE_PREVIEW) await page.screenshot({path: path.join(process.env.SITE_PREVIEW,file+width+'.jpg'),fullPage:true});
        for (const btn of await buttons.all()) {
          await btn.click();
          await page.locator('#shot').evaluate(img=>img.decode());
          assert.equal(await btn.getAttribute('aria-pressed'),'true');
          assert.ok(await page.locator('#shot').evaluate(img=>img.src===img.parentElement.href));
          assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
        }
        assert.ok(await page.evaluate(()=>[...document.querySelectorAll('a[href^="#"]')].every(a=>document.querySelector(a.hash))));
        await page.locator('.lang').click();
        assert.equal(await page.locator('html').getAttribute('lang'), file==='index'?'de':'en');
      }
    }
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1});

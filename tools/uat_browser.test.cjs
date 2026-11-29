'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const {siteBase, siteRelative, launchBrowser, waitForDemo} = require('./uat_browser.cjs');

test('external targets require the explicit owned-site mode', () => {
  assert.equal(siteBase({}), 'http://127.0.0.1:4192');
  assert.equal(siteBase({UAT_URL: 'http://localhost:4193/'}), 'http://localhost:4193');
  const live = 'https://pranava0x0.github.io/DOE-MCP';
  assert.throws(() => siteBase({UAT_URL: live}));
  assert.equal(siteBase({UAT_URL: live + '/', UAT_LIVE_SITE: '1'}), live);
  for (const url of ['https://example.com', live + '-other', live + '?q=x', 'https://user:pass@pranava0x0.github.io/DOE-MCP']) {
    assert.throws(() => siteBase({UAT_URL: url, UAT_LIVE_SITE: '1'}));
  }
});

test('Pages paths map to checkout assets without crossing project boundaries', () => {
  const base = 'https://pranava0x0.github.io/DOE-MCP';
  assert.equal(siteRelative(base + '/demos.html#weather-points', base), 'demos.html');
  assert.equal(siteRelative(base + '/', base), 'index.html');
  assert.equal(siteRelative(base + '-other/demos.html', base), null);
  assert.equal(siteRelative('https://example.com/demos.html', base), null);
});

for (const override of [false, true]) test('sandbox command line' + (override ? ' with executable override' : ''), async () => {
  const executable = chromium.executablePath();
  const {browser, launchEvidence} = await launchBrowser(override ? {UAT_BROWSER_EXECUTABLE_PATH: executable} : {});
  try {
    assert.equal(launchEvidence.noSandboxFlag, false);
    assert.equal(launchEvidence.chromiumSandbox, true);
    assert.equal(launchEvidence.executableOverride, override ? executable : null);
    const page = await browser.newPage();
    await page.setContent('<h1>Sandboxed browser</h1>');
    assert.equal(await page.locator('h1').textContent(), 'Sandboxed browser');
  } finally {await browser.close();}
});

test('demo readiness waits for initialized visible controls', async () => {
  const {browser} = await launchBrowser();
  try {
    const page = await browser.newPage();
    await page.setContent('<div id="picker" hidden><select id="workflow"><option>default</option><option>weather-points</option></select></div><article id="weather-points" hidden>Result</article>');
    assert.equal(await page.locator('#workflow').inputValue(), 'default');
    page.setDefaultTimeout(100);
    await assert.rejects(waitForDemo(page, 'weather-points'), /Timeout/);
    page.setDefaultTimeout(3000);
    await page.evaluate(() => setTimeout(() => {
      document.querySelector('#workflow').value = 'weather-points';
      document.querySelector('#picker').hidden = false;
      document.querySelector('article').hidden = false;
    }, 100));
    await waitForDemo(page, 'weather-points');
    assert.equal(await page.locator('#workflow').inputValue(), 'weather-points');
    assert(await page.locator('article').isVisible());
  } finally {await browser.close();}
});

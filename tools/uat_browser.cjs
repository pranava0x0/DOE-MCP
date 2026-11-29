'use strict';
const assert = require('node:assert/strict');
const {chromium} = require('playwright');

function siteBase(env = process.env) {
  const url = new URL(env.UAT_URL || 'http://127.0.0.1:4192');
  assert(!url.username && !url.password && !url.search && !url.hash, 'UAT_URL must be a plain site base');
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) && ['http:', 'https:'].includes(url.protocol);
  const published = url.origin === 'https://pranava0x0.github.io' && url.pathname.replace(/\/$/, '') === '/DOE-MCP';
  assert(local || env.UAT_LIVE_SITE === '1' && published, 'UAT supports loopback, or the owned Pages site with UAT_LIVE_SITE=1');
  return url.href.replace(/\/$/, '');
}

function siteRelative(value, base) {
  const url = new URL(value), root = new URL(base);
  const prefix = root.pathname.replace(/\/$/, '');
  if (url.origin !== root.origin || url.pathname !== prefix && !url.pathname.startsWith(prefix + '/')) return null;
  return decodeURIComponent(url.pathname.slice(prefix.length)).replace(/^\//, '') || 'index.html';
}

async function launchBrowser(env = process.env) {
  const executablePath = env.UAT_BROWSER_EXECUTABLE_PATH || undefined;
  // Never fall back to an unsandboxed process if this host refuses the sandbox.
  const browser = await chromium.launch({headless: true, chromiumSandbox: true, channel: 'chromium', executablePath});
  try {
    const cdp = await browser.newBrowserCDPSession();
    const {arguments: args} = await cdp.send('Browser.getBrowserCommandLine');
    await cdp.detach();
    assert(!args.includes('--no-sandbox'), 'UAT browser launched without its sandbox');
    return {browser, launchEvidence: {version: browser.version(), chromiumSandbox: true,
      noSandboxFlag: false, executableOverride: executablePath || null}};
  } catch (error) {
    await browser.close();
    throw error;
  }
}

async function waitForDemo(page, id) {
  await page.waitForFunction(id => {
    const picker = document.querySelector('#picker'), article = document.getElementById(id);
    return picker && !picker.hidden && document.querySelector('#workflow')?.value === id && article && !article.hidden;
  }, id);
}

module.exports = {siteBase, siteRelative, launchBrowser, waitForDemo};

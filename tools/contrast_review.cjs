'use strict';
// Resolve retained axe contrast questions against rendered, solid-color text.
// Raw axe output stays intact. Unsupported paint effects remain unresolved.
const {siteBase, siteRelative, launchBrowser} = require('./uat_browser.cjs');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const base = siteBase();
const input = path.resolve(process.argv[2] || process.env.UAT_OUTPUT_DIR || 'uat-screenshots/accessibility');
const output = path.resolve(process.env.UAT_OUTPUT_DIR || input);
fs.mkdirSync(output, {recursive: true});
const source = JSON.parse(fs.readFileSync(path.join(input, 'accessibility.json')));
const report = {source: input, base, at: new Date().toISOString(), states: [], nodes: [],
  method: 'WCAG relative luminance from computed foreground and solid painted backgrounds; scroll each retained target into view; verify viewport exposure. SVG labels use fill and enclosing background rectangles. Gradients, images, opacity and unsupported paint remain unresolved.',
  limitations: 'Targeted rendering review supplements the unchanged raw axe reports; it is not full WCAG conformance or a human screen-reader test.'};
function measure(el) {
  const fail = reason => ({verdict: 'unresolved', reason});
  const rgba = value => {
    const parts = value.match(/^rgba?\(([^)]+)\)$/)?.[1].split(/[, /]+/).map(Number);
    return parts?.length >= 3 ? [...parts.slice(0, 3), parts[3] ?? 1] : null;
  };
  const over = (top, under) => [...top.slice(0, 3).map((v, i) => v * top[3] + under[i] * (1 - top[3])), 1];
  const overlaps = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
  const style = getComputedStyle(el);
  const svg = el.closest('svg');
  const color = rgba(svg ? style.fill : style.color);
  if (!color || color[3] !== 1) return fail('Non-opaque or unsupported foreground');
  const ancestors = [];
  for (let a = el; a; a = a.parentElement) ancestors.unshift(a);
  let background = [255, 255, 255, 1];
  for (const ancestor of ancestors) {
    const css = getComputedStyle(ancestor);
    if (Number(css.opacity) !== 1 || css.filter !== 'none' || css.mixBlendMode !== 'normal' || css.backgroundImage !== 'none' || css.textShadow !== 'none') return fail('Unsupported paint effect');
    const bg = rgba(css.backgroundColor);
    if (!bg) return fail('Unsupported background');
    background = over(bg, background);
  }
  const rect = el.getBoundingClientRect();
  if (!rect.width || !rect.height || !el.checkVisibility({checkVisibilityCSS: true})) return fail('Target not visible');
  if (svg) {
    for (const shape of svg.querySelectorAll('rect')) {
      const bounds = shape.getBoundingClientRect();
      if (!overlaps(rect, bounds)) continue;
      if (bounds.left > rect.left || bounds.top > rect.top || bounds.right < rect.right || bounds.bottom < rect.bottom) return fail('SVG background rectangle only partly covers label');
      const fill = rgba(getComputedStyle(shape).fill);
      if (!fill) return fail('Unsupported SVG background');
      background = over(fill, background);
    }
  }
  // Use the first text run rather than the center of a potentially wide cell.
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let text;
  while ((text = walker.nextNode())) if (text.textContent.trim()) break;
  if (!text) return fail('No text run');
  const range = document.createRange();
  range.selectNodeContents(text);
  // A wrapped run's bounding box includes the gap between lines.
  // Sample an actual painted line, not that empty gap.
  const run = [...range.getClientRects()].find(box => box.width && box.height);
  if (!run) return fail('No painted text line');
  let clip = {left: 0, top: 0, right: innerWidth, bottom: innerHeight};
  for (const ancestor of ancestors) {
    const css = getComputedStyle(ancestor), bounds = ancestor.getBoundingClientRect();
    if (/auto|scroll|hidden|clip/.test(css.overflowX)) {clip.left = Math.max(clip.left, bounds.left); clip.right = Math.min(clip.right, bounds.right);}
    if (/auto|scroll|hidden|clip/.test(css.overflowY)) {clip.top = Math.max(clip.top, bounds.top); clip.bottom = Math.min(clip.bottom, bounds.bottom);}
  }
  const x = Math.max(run.left, clip.left) + Math.min(4, (Math.min(run.right, clip.right) - Math.max(run.left, clip.left)) / 2);
  const y = (Math.max(run.top, clip.top) + Math.min(run.bottom, clip.bottom)) / 2;
  const hit = document.elementFromPoint(x, y);
  if (!hit || !(el.contains(hit))) return fail('Text remains occluded after scrolling');
  const luminance = rgb => rgb.slice(0, 3).map(v => v / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((n, v, i) => n + v * [.2126, .7152, .0722][i], 0);
  const l1 = luminance(color), l2 = luminance(background);
  const ratio = (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05);
  const fontSize = parseFloat(style.fontSize), fontWeight = parseFloat(style.fontWeight);
  const required = fontSize >= 24 || fontSize >= 18.6667 && fontWeight >= 700 ? 3 : 4.5;
  return {verdict: ratio >= required ? 'pass' : 'fail', foreground: color, background,
    ratio: Math.round(ratio * 100) / 100, required, fontSize, fontWeight,
    text: el.textContent.trim().slice(0, 120), exposed: true, svg: Boolean(svg)};
}
(async () => {
  const {browser, launchEvidence} = await launchBrowser();
  report.browserLaunch = launchEvidence;
  try {
    const methodPage = await browser.newPage();
    await methodPage.setContent(`<style>body{margin:0}p{font:16px sans-serif;background:white;color:black}#low{color:#aaa}#alpha{opacity:.5}#gradient{background:linear-gradient(white,black)}#cover{position:absolute;inset:0;background:white}</style><p id="good">Black on white</p><p id="low">Low contrast</p><p id="alpha">Transparent</p><p id="gradient">Gradient</p><svg width="200" height="50" style="background:white"><text id="svg-label" x="5" y="25" style="fill:#374151;font-size:12px">SVG label</text></svg>`);
    report.methodChecks = [];
    for (const [selector, verdict, ratio] of [['#good', 'pass', 21], ['#low', 'fail', 2.32], ['#alpha', 'unresolved'], ['#gradient', 'unresolved'], ['#svg-label', 'pass']]) {
      const actual = await methodPage.locator(selector).evaluate(measure);
      assert.equal(actual.verdict, verdict, selector + ': ' + JSON.stringify(actual));
      if (ratio) assert.equal(actual.ratio, ratio);
      report.methodChecks.push({selector, expected: verdict, actual});
    }
    await methodPage.locator('svg').evaluate(el => el.insertAdjacentHTML('beforeend', '<rect x="0" y="0" width="200" height="50" fill="white"/>'));
    const svgCovered = await methodPage.locator('#svg-label').evaluate(measure);
    assert.equal(svgCovered.verdict, 'unresolved');
    report.methodChecks.push({selector: '#svg-label with covering shape', expected: 'unresolved', actual: svgCovered});
    await methodPage.evaluate(() => document.body.insertAdjacentHTML('beforeend', '<div id="cover"></div>'));
    const covered = await methodPage.locator('#good').evaluate(measure);
    assert.equal(covered.verdict, 'unresolved');
    report.methodChecks.push({selector: '#good with cover', expected: 'unresolved', actual: covered});
    await methodPage.close();
    for (const state of [...source.pages, ...source.demoStates]) {
      const rules = state.incomplete.filter(rule => rule.id === 'color-contrast');
      if (!rules.length) continue;
      const context = await browser.newContext({viewport: state.viewport, reducedMotion: 'reduce'});
      await context.route('**/*', route => siteRelative(route.request().url(), base) !== null ? route.continue() : route.abort());
      const page = await context.newPage();
      const url = new URL(state.url);
      const sourcePrefix = new URL(source.base).pathname.replace(/\/$/, '');
      await page.goto(base + url.pathname.slice(sourcePrefix.length));
      const demo = state.id.match(/^demo-(.*)-(1280|320)$/)?.[1];
      if (demo) await page.locator('#workflow').selectOption(demo);
      for (const rule of rules) for (const node of rule.nodes) {
        const selector = node.target[0];
        const target = page.locator(selector);
        if (!await target.count()) {
          const removedDecoration = /^\.arrow\[aria-hidden="true"\]/.test(selector);
          report.nodes.push({state: state.id, selector, verdict: removedDecoration ? 'removed-decoration' : 'unresolved', reason: 'Target no longer exists'});
          continue;
        }
        await target.evaluate(el => {
          el.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'});
        });
        const result = await target.evaluate(measure);
        report.nodes.push({state: state.id, selector, ...result});
      }
      report.states.push(state.id);
      await context.close();
    }
    report.summary = {states: report.states.length, nodes: report.nodes.length,
      passed: report.nodes.filter(n => n.verdict === 'pass').length,
      removedDecoration: report.nodes.filter(n => n.verdict === 'removed-decoration').length,
      failed: report.nodes.filter(n => n.verdict === 'fail').length,
      unresolved: report.nodes.filter(n => n.verdict === 'unresolved').length};
    fs.writeFileSync(path.join(output, 'contrast-review.json'), JSON.stringify(report, null, 2));
    console.log(JSON.stringify(report.summary));
    if (report.summary.failed || report.summary.unresolved) process.exitCode = 1;
  } finally {await browser.close();}
})().catch(error => {console.error(error); process.exitCode = 1;});

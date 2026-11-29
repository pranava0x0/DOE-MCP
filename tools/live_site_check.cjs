'use strict';
// Compare the owned published site with the exact checkout before browser UAT.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {execFileSync} = require('node:child_process');
const {siteBase} = require('./uat_browser.cjs');
const root = path.resolve(__dirname, '..');
const base = siteBase();
const output = path.resolve(process.env.UAT_OUTPUT_DIR || path.join(root, 'uat-screenshots/live'));
const files = execFileSync('git', ['ls-files', '-z', 'docs'], {cwd: root, encoding: 'utf8'})
  .split('\0').filter(file => file && !file.split('/').some(part => part.startsWith('.')));
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const report = {base, at: new Date().toISOString(), files: [], failures: []};
let next = 0;
async function worker() {
  while (next < files.length) {
    const file = files[next++], url = base + '/' + file.slice(5);
    const expected = fs.readFileSync(path.join(root, file));
    try {
      const response = await fetch(url, {redirect: 'error', signal: AbortSignal.timeout(30000), headers: {'Cache-Control': 'no-cache'}});
      const actual = Buffer.from(await response.arrayBuffer());
      const item = {file, url, status: response.status, bytes: actual.length,
        sha256: sha(actual), expectedSha256: sha(expected)};
      item.matches = response.ok && item.sha256 === item.expectedSha256;
      report.files.push(item);
      if (!item.matches) report.failures.push(item);
    } catch (error) {report.failures.push({file, url, error: error.message});}
  }
}
(async () => {
  await Promise.all(Array.from({length: 4}, worker));
  report.files.sort((a, b) => a.file.localeCompare(b.file));
  report.summary = {expected: files.length, fetched: report.files.length, failures: report.failures.length};
  fs.mkdirSync(output, {recursive: true});
  fs.writeFileSync(path.join(output, 'published-files.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report.summary));
  if (report.failures.length) process.exitCode = 1;
})().catch(error => {console.error(error); process.exitCode = 1;});

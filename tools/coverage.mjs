#!/usr/bin/env node
// Measures what tuju's two bundled pages run in a real browser.
//
//     node tools/coverage.mjs
//
// The pages are the app's own assets, not a build: android/app/src/main/assets/meter and
// .../review, each one HTML file with its script inline. The harness serves the assets
// directory, drives the meter (choose a leg, start, switch GPS on, stop) and the review
// (filter by route, mark a status, type a note, open the summary panel), and prints the
// ranges V8 executed per document.
//
// One collect per document, because V8 drops a document's coverage on navigation.
//
// Needs Node 22 or newer (the CDP client is the global WebSocket) and a Chrome/Chromium
// binary (CHROME_PATH overrides the search).

import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { dirname, extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { collect } = require('./v8-coverage.cjs');

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SITE = join(ROOT, 'android/app/src/main/assets');
const PREFIX = '/tuju/';
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
};

const server = createServer(async (request, response) => {
  let path = normalize(decodeURIComponent(new URL(request.url, 'http://x').pathname));
  if (!path.startsWith(PREFIX)) {
    response.writeHead(404);
    response.end('not found');
    return;
  }
  path = path.slice(PREFIX.length - 1);
  if (path === '/' || path.endsWith('/')) path += 'index.html';
  try {
    const body = await readFile(join(SITE, path));
    response.writeHead(200, { 'content-type': TYPES[extname(path)] || 'application/octet-stream' });
    response.end(body);
  } catch {
    response.writeHead(404);
    response.end('not found');
  }
});
await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const base = `http://127.0.0.1:${server.address().port}${PREFIX}`;

const checks = [];
function check(name, ok, detail) {
  checks.push({ name, ok, detail });
}

async function evaluate(cdp, sessionId, expression) {
  const result = await cdp.send(
    'Runtime.evaluate',
    { expression, returnByValue: true, awaitPromise: true },
    sessionId
  );
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  }
  return result.result.value;
}

// The meter: pick a leg and two stops, run the timer, ask for GPS, stop.
async function driveMeter({ cdp, sessionId }) {
  const seen = JSON.parse(
    await evaluate(
      cdp,
      sessionId,
      `(async function () {
        const leg = document.getElementById("jm-leg");
        const from = document.getElementById("jm-from");
        const to = document.getElementById("jm-to");
        const change = (el) => el.dispatchEvent(new Event("change", { bubbles: true }));
        leg.selectedIndex = 0; change(leg);
        from.selectedIndex = 0; change(from);
        to.selectedIndex = Math.min(3, to.options.length - 1); change(to);
        const estimate = document.getElementById("jm-estimate").textContent;

        document.getElementById("jm-start").click();
        await new Promise((r) => setTimeout(r, 300));
        const elapsed = document.getElementById("jm-elapsed").textContent;

        const gps = document.getElementById("jm-gps");
        gps.checked = true; change(gps);
        await new Promise((r) => setTimeout(r, 300));
        const gpsStatus = document.getElementById("jm-gps-status").textContent;

        document.getElementById("jm-stop").click();
        await new Promise((r) => setTimeout(r, 200));
        const result = document.getElementById("jm-result").textContent;
        return JSON.stringify({ estimate, elapsed, gpsStatus, result });
      })()`
    )
  );
  check('the meter estimates the chosen leg', /estimate/i.test(seen.estimate), JSON.stringify(seen));
  check('the timer runs once started', seen.elapsed !== 'not started', JSON.stringify(seen));
  check('the GPS switch says what happened', seen.gpsStatus.length > 0, JSON.stringify(seen));
  check('stopping writes a result line', seen.result.length > 0, JSON.stringify(seen));
}

// The review: filter to one route, mark the first item, type a note, open the summary.
async function driveReview({ cdp, sessionId }) {
  const seen = JSON.parse(
    await evaluate(
      cdp,
      sessionId,
      `(async function () {
        const chip = document.querySelector("#filters button");
        if (chip) chip.click();
        await new Promise((r) => setTimeout(r, 120));

        const item = document.querySelector(".item");
        let status = null;
        if (item) {
          const button = item.querySelector("button");
          if (button) { button.click(); status = button.textContent; }
        }
        await new Promise((r) => setTimeout(r, 120));
        const count = document.getElementById("review-count").textContent;

        const input = document.querySelector(".item input");
        if (input) {
          input.value = "checked on the ground";
          input.dispatchEvent(new Event("input", { bubbles: true }));
        }
        await new Promise((r) => setTimeout(r, 120));

        const panel = [...document.querySelectorAll("#review-bar button")]
          .find((b) => b.dataset.act === "panel");
        if (panel) panel.click();
        await new Promise((r) => setTimeout(r, 120));
        const text = document.getElementById("review-text").textContent;

        const reset = [...document.querySelectorAll("#review-bar button")]
          .find((b) => b.dataset.act === "reset");
        if (reset) reset.click();
        await new Promise((r) => setTimeout(r, 120));
        const afterReset = document.getElementById("review-count").textContent;

        return JSON.stringify({ status, count, text, afterReset, items: document.querySelectorAll(".item").length });
      })()`
    )
  );
  check('the review lists items', seen.items > 0, JSON.stringify(seen));
  check('a status click is recorded', /1 of|checked/.test(seen.count), JSON.stringify(seen));
  check('the summary panel carries the note', seen.text.includes('checked on the ground'), JSON.stringify(seen));
  check('reset clears the marks', /0 of/.test(seen.afterReset), JSON.stringify(seen));
}

const totals = new Map();
const consoleErrors = [];
async function measure(page, drive) {
  const result = await collect({ url: base + page, settleMs: 250, setup: drive });
  for (const error of result.consoleErrors || []) consoleErrors.push(`${page}: ${error}`);
  for (const entry of result.scripts) {
    if (!entry.url) continue;
    let covered = 0;
    let total = 0;
    for (const fn of entry.functions) {
      for (const range of fn.ranges) {
        total += 1;
        if (range.count > 0) covered += 1;
      }
    }
    const previous = totals.get(entry.url) || { covered: 0, total: 0 };
    totals.set(entry.url, { covered: previous.covered + covered, total: previous.total + total });
  }
}

try {
  await measure('meter/index.html', driveMeter);
  await measure('review/index.html', driveReview);
} finally {
  server.close();
}

for (const { name, ok, detail } of checks) {
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ' :: got ' + detail}`);
}

const files = [...totals.entries()]
  .map(([url, counts]) => ({ url, ...counts }))
  .sort((a, b) => a.url.localeCompare(b.url));
const covered = files.reduce((n, f) => n + f.covered, 0);
const total = files.reduce((n, f) => n + f.total, 0);
console.log(`browser coverage (tuju): ${files.length} documents, ranges ${covered}/${total}`);
for (const f of files) console.log(`  ${new URL(f.url).pathname} ${f.covered}/${f.total}`);
for (const error of consoleErrors) console.error(`page error: ${error}`);

process.exit(checks.every((c) => c.ok) ? 0 : 1);

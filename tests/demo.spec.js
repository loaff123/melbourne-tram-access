const { test, expect } = require('@playwright/test');
const { readFileSync } = require('node:fs');

const repository = 'https://github.com/loaff123/melbourne-tram-access';
const demo = 'https://loaff123.github.io/melbourne-tram-access/';
const route = (n) => 'aus:vic:vic-03-' + n + ':';
const action = (page, key) => page.locator('[data-act="' + key + '"]:visible');
const markers = '#network [data-stop]';
const rows = '#rows [data-stop]';
const baseline = { on_time: 94, late: 185, no_service: 0, uncertain: 0 };
const removed = { on_time: 88, late: 178, no_service: 13, uncertain: 0 };

test.beforeEach(async ({ page, context, baseURL }) => {
  // Each test gets a fresh signed-out context. Track even non-fatal asset errors.
  expect(await context.cookies()).toHaveLength(0);
  const issues = [];
  page.on('pageerror', (error) => issues.push(error.message));
  page.on('console', (msg) => {
    if (msg.type() === 'error') issues.push(msg.text());
  });
  page.on('requestfailed', (request) => issues.push(request.url() + ' ' + request.failure().errorText));
  page.on('response', (response) => {
    if (response.status() >= 400 || !response.url().startsWith(baseURL)) {
      issues.push(response.status() + ' ' + response.url());
    }
  });
  page.demoIssues = issues;
  expect((await page.goto('./')).ok()).toBe(true);
  expect(new URL(page.url()).pathname).toBe('/melbourne-tram-access/');
  await expect(page.locator('#count')).toHaveText('94');
  await page.evaluate(() => document.fonts.ready);
  await expect(page.locator('#ground')).toHaveJSProperty('complete', true);
  expect(await page.locator('#ground').evaluate((img) => img.naturalWidth)).toBeGreaterThan(0);
});

test.afterEach(async ({ page }) => {
  expect(page.demoIssues).toEqual([]);
});

async function checkMap(page, counts) {
  await expect(page.locator('#count')).toHaveText(String(counts.on_time));
  await expect(page.locator('.total')).toContainText('279');
  await expect(page.locator(markers)).toHaveCount(279);
  for (const [status, count] of Object.entries(counts)) {
    const selector = '[data-status="' + status + '"]';
    await expect(page.locator('#legend ' + selector + ' b')).toHaveText(String(count));
    await expect(page.locator(markers + selector)).toHaveCount(count);
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    page.viewportSize().width,
  );
}

async function capture(page, name) {
  if (process.env.SCREENSHOTS === '1') {
    await page.mouse.move(0, 0);
    await page.screenshot({ path: 'docs/' + name + '.png', animations: 'disabled' });
  }
}

test('remove Route 3, inspect the replacement, change routes, switch language and reset', async ({
  page,
}, info) => {
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.locator('#stop-name')).toHaveText('St Kilda Town Hall');
  await expect(page.locator('#route')).toHaveValue(route(3));
  await expect(page.locator('.times')).toContainText(/08:00.*08:02.*08:43/);
  await expect(page.locator('.duration')).toContainText(/Wait 2 min.*Ride 41 min/);
  await checkMap(page, baseline);
  await capture(page, info.project.name);

  await page.getByRole('button', { name: 'Remove one route' }).click();
  await checkMap(page, removed);
  await expect(page.locator('.impact')).toContainText('6 newly late');
  await expect(page.locator('.impact')).toContainText('13 lost service');
  await expect(page.locator('.times')).toContainText(/08:00.*08:08.*08:57/);
  await expect(page.locator('.duration')).toContainText(/Wait 8 min.*Ride 49 min/);
  await capture(page, info.project.name + '-removed');

  await page.locator('#selection [data-act="evidence"]').click();
  const dialog = page.locator('#dialog');
  await expect(dialog).toBeVisible();
  const tripIds = ['03-3--74-T5-146658786', '03-16--74-T5-146660454'];
  for (const [index, id] of tripIds.entries()) {
    await dialog.locator('summary').nth(index).click();
    await expect(dialog.getByText(id, { exact: true })).toBeVisible();
  }
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await action(page, 'next').click();
  await expect(page.locator('#stop-name')).not.toHaveText('St Kilda Town Hall');
  await expect(page.locator('#selection .stop-title .status')).toHaveText('Late');

  await page.locator('#route').selectOption(route(1));
  await checkMap(page, { ...baseline, on_time: 72, no_service: 22 });
  const selected = await page.locator('#stop-name').textContent();
  await action(page, 'zh').click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'zh-Hans');
  await expect(page.locator('#stop-name')).toHaveText(selected);
  await expect(page.locator('#route')).toHaveValue(route(1));
  await expect(page.locator('#count')).toHaveText('72');
  await expect(action(page, 'reset')).toHaveText('重置');
  await action(page, 'reset').click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'zh-Hans');
  await expect(page.locator('#route')).toHaveValue(route(3));
  await expect(page.locator('#stop-name')).toHaveText('St Kilda Town Hall');
  await checkMap(page, baseline);
  await action(page, 'en').click();
  await expect(action(page, 'remove')).toHaveText('Remove one route');
});

test('map and searchable comparison list cover the same platforms and link to the exported evidence', async ({
  page,
}) => {
  await action(page, 'remove').click();
  // Centre this cluster and separate the stops before tapping a real SVG marker.
  const argyle = page.locator('#network [data-stop="19700"]');
  const area = await page.locator('#map').boundingBox();
  const pin = await argyle.boundingBox();
  const x = area.x + area.width / 2;
  const y = area.y + area.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + x - pin.x - pin.width / 2, y + y - pin.y - pin.height / 2, { steps: 4 });
  await page.mouse.up();
  for (let i = 0; i < 4; i++) await action(page, 'in').click();
  if (test.info().project.use.hasTouch) await argyle.tap();
  else await argyle.click();
  await expect(page.locator('#stop-name')).toHaveText('Argyle St');
  await expect(page.locator('#selection .status')).toHaveText('Late');
  const ids = (selector) =>
    page.locator(selector).evaluateAll((nodes) => nodes.map((n) => n.dataset.stop).sort());
  const all = await ids(markers);
  expect(new Set(all).size).toBe(279);
  await action(page, 'list').click();
  await expect(page.locator(rows)).toHaveCount(279);
  expect(await ids(rows)).toEqual(all);
  await expect(page.locator('#rows .chosen')).toHaveAttribute('data-stop', '19700');
  const downloading = page.waitForEvent('download');
  await page.locator('#list a.csv').click();
  const download = await downloading;
  expect(download.suggestedFilename()).toBe('platforms.csv');
  expect(readFileSync(await download.path()).equals(readFileSync('dist/platforms.csv'))).toBe(true);
  for (const [key, count] of Object.entries({ ...removed, changed: 32, lost: 6 })) {
    await page.locator('#filter').selectOption(key);
    await expect(page.locator(rows)).toHaveCount(count);
  }
  expect(await ids(rows)).toEqual(['19115', '19118', '19698', '19700', '20597', '21963']);
  await page.locator('#search').fill('19118');
  await expect(page.locator(rows)).toHaveCount(1);
  await expect(page.locator(rows)).toContainText(/08:03.*08:43.*08:09.*08:57/);
  await action(page, 'zh').click();
  await expect(page.locator('#search')).toHaveValue('19118');
  await expect(page.locator('#filter')).toHaveValue('lost');
  await action(page, 'en').click();
  await page.locator(rows).click();
  await expect(page.locator('#stop-name')).toHaveText('Brighton Rd');
  await expect(page.locator('#dialog-title')).toHaveText('Brighton Rd');
  await page.locator('#dialog [data-act="map"]').click();
  await expect(page.locator('#map')).toBeVisible();
  await expect(page.locator('#stop-name')).toHaveText('Brighton Rd');
});

test('playback can be paused, keyboard can toggle removal, and zero losses are valid', async ({
  page,
}) => {
  await action(page, 'play').click();
  await expect(action(page, 'play')).toContainText('Pause');
  await action(page, 'play').click();
  await expect(action(page, 'play')).not.toContainText('Pause');
  await action(page, 'in').click();
  await action(page, 'out').click();
  await action(page, 'fit').click();
  await page.locator('#route').selectOption(route(5));
  await action(page, 'remove').press('Enter');
  await checkMap(page, { ...baseline, late: 174, no_service: 11 });
  await expect(action(page, 'next')).toBeDisabled();
  await action(page, 'remove').press('Space');
  await checkMap(page, baseline);
});

test('the demo and README link to each other', async ({ page }) => {
  const source = page.locator('header a[href="' + repository + '"]');
  await expect(source).toBeVisible();
  expect(readFileSync('README.md', 'utf8').split('\n').slice(0, 12).join('\n')).toContain(demo);
  if (!process.env.DEMO_URL) return;
  const open = page.waitForEvent('popup');
  await source.click();
  const github = await open;
  await expect(github).toHaveURL(repository);
  const back = github.locator('article a[href="' + demo + '"]').first();
  await expect(back).toBeVisible();
  const destination =
    (await back.getAttribute('target')) === '_blank'
      ? github.waitForEvent('popup')
      : Promise.resolve(github);
  await back.click();
  const returned = await destination;
  await expect(returned).toHaveURL(demo);
  await expect(returned.locator('#count')).toHaveText('94');
});

test('delayed UI script cannot trigger a premature map render', async ({ page }) => {
  // Recreate a cold load where layout has time to settle between the two scripts.
  let intercepted = false;
  await page.route(/\/app\.js(\?.*)?$/, async (request) => {
    intercepted = true;
    await new Promise((resolve) => setTimeout(resolve, 750));
    await request.continue();
  });
  await page.reload();
  expect(intercepted).toBe(true);
  await checkMap(page, baseline);
  await action(page, 'remove').click();
  await checkMap(page, removed);
});

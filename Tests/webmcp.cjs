// Run with Playwright installed and the template previews served via serve.py.
// node Tests/webmcp.cjs <IGraphics URL> <WebView URL> <ordinary IGraphics URL>
// Set PLAYWRIGHT_CHANNEL=msedge or chrome to use an installed browser.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function check(page, url, backend, mode) {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.setDefaultTimeout(15000);
  const target = new URL(url);
  if (mode === 'shim') target.searchParams.set('iplugWebMCPShim', '1');
  await page.goto(target.href);
  await page.locator('#startBtn:enabled').waitFor();

  if (mode === 'off') {
    await page.waitForFunction(() => [...document.querySelectorAll('body > *')]
      .some(el => el.localName.startsWith('iplug-') && el.isUIReady));
    assert.equal(await page.evaluate(() => Boolean(window.IPlugWasmWebMCP || window.__iplugWebMCPShim)), false);
    assert.deepEqual(errors, []);
    return;
  }

  const call = (op, input = {}) => page.evaluate(async ({ op, input, mode }) => {
    const api = mode === 'shim' ? window.__iplugWebMCPShim : document.modelContext;
    const tools = mode === 'shim' ? api.list() : await api.getTools();
    const tool = tools.find(t => t.name.endsWith('_' + op));
    if (!tool) throw new Error('Missing tool ' + op);
    if (mode === 'shim') return api.call(tool.name, input);
    const result = await api.executeTool(tool, input);
    return typeof result === 'string' ? JSON.parse(result) : result;
  }, { op, input, mode });

  const waitFor = async predicate => {
    const deadline = Date.now() + 15000;
    while (!await predicate()) {
      if (Date.now() >= deadline) throw new Error('Timed out waiting for ' + predicate);
      await new Promise(resolve => setTimeout(resolve, 100));
    }
  };
  const status = await call('get_status');
  assert.equal(status.webmcp, mode);
  assert.equal(status.ui.backend, backend);
  await waitFor(async () => (await call('get_status')).capabilities[backend === 'igraphics' ? 'igraphics' : 'webviewActions']);

  if (backend === 'igraphics') {
    const tree = await call('get_ui_tree');
    const gain = tree.controls.find(c => c.vals?.some(v => v.paramIdx === 0));
    const bounds = { ...gain.bounds, l: gain.bounds.l + 1 };
    await call('set_control_bounds', { index: gain.idx, bounds });
    assert.deepEqual((await call('export_layout')).changes[0].after.bounds, bounds);
    await call('undo');
    assert.deepEqual((await call('get_ui_tree')).controls[gain.idx].bounds, gain.bounds);
    assert.match((await call('capture_screenshot')).dataUrl, /^data:image\/png/);
  } else {
    const { actions } = await call('get_webview_controls');
    for (const id of ['reset-gain', 'size-small', 'size-medium', 'size-large'])
      assert(actions.some(action => action.id === id), id);
  }

  await page.locator('#startBtn').click();
  await waitFor(async () => (await call('get_status')).dsp.controllerReady);
  const gain = async () => (await call('get_parameters')).params[0].normalizedValue;
  const original = await gain();
  const { base64 } = await call('get_state');
  await call('set_parameter', { paramIdx: 0, normalized: 0.25 });
  assert.equal(await gain(), 0.25);
  await call('set_state', { base64 });
  assert.equal(await gain(), original);
  if (backend === 'webview') {
    await call('set_parameter', { paramIdx: 0, normalized: 0.5 });
    await call('activate_webview_action', { id: 'reset-gain' });
    await waitFor(async () => await gain() === original);
  }
  await call('set_audio_enabled', { enabled: false });
  assert.deepEqual(errors, []);
}

async function main() {
  const [graphics, webview, ordinary] = process.argv.slice(2);
  assert(graphics && webview && ordinary, 'Expected IGraphics, WebView and ordinary preview URLs');
  const browser = await chromium.launch({
    channel: process.env.PLAYWRIGHT_CHANNEL,
    args: ['--mute-audio', '--enable-unsafe-swiftshader', '--enable-blink-features=WebMCP']
  });
  try {
    for (const mode of ['off', 'native', 'shim']) {
      const previews = mode === 'off' ? [[ordinary, 'igraphics']] : [[graphics, 'igraphics'], [webview, 'webview']];
      for (const [url, backend] of previews) {
        const page = await browser.newPage();
        await check(page, url, backend, mode);
        console.log('Passed', backend, mode);
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });

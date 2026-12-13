// Run with Playwright installed and the template previews served via serve.py.
// node Tests/webmcp.cjs <IGraphics URL> <WebView URL> <ordinary IGraphics URL>
// Set PLAYWRIGHT_CHANNEL=msedge or chrome to use an installed browser.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function check(page, url, backend, mode) {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', message => {
    if (message.type() === 'error' && !message.location().url?.endsWith('/favicon.ico'))
      errors.push(message.text());
  });
  page.on('requestfailed', request => errors.push(request.url() + ' ' + request.failure()?.errorText));
  page.on('response', response => {
    if (response.status() >= 400 && !response.url().endsWith('/favicon.ico'))
      errors.push(response.url() + ' ' + response.status());
  });
  page.setDefaultTimeout(15000);
  const target = new URL(url);
  if (mode === 'shim') target.searchParams.set('iplugWebMCPShim', '1');
  await page.goto(target.href);
  await page.locator('#startBtn:enabled').waitFor();

  if (mode === 'off') {
    const editor = await page.waitForFunction(() => [...document.body.children].find(el => el.isUIReady && el.canvas));
    assert.equal(await editor.evaluate(el => Boolean(
      window.IPlugWasmWebMCP || window.__iplugWebMCPShim || '_iplugGraphics' in el.canvas ||
      Object.keys(el.module).some(name => name.startsWith('_iplug_webmcp_')) ||
      document.querySelector('script[src$="IPlugWasmWebMCP.js"]')
    )), false);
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

  const waitFor = async (label, predicate) => {
    const deadline = Date.now() + 15000;
    while (!await predicate()) {
      if (Date.now() >= deadline) throw new Error('Timed out waiting for ' + label);
      await new Promise(resolve => setTimeout(resolve, 100));
    }
  };
  const status = await call('get_status');
  assert.equal(status.webmcp, mode);
  assert.equal(status.ui.backend, backend);
  await waitFor(backend + ' controls', async () => (await call('get_status')).capabilities[backend === 'igraphics' ? 'igraphics' : 'webviewActions']);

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
  await waitFor('DSP controller', async () => (await call('get_status')).dsp.controllerReady);
  const gain = async () => (await call('get_parameters')).params[0].normalizedValue;
  const near = (a, b) => Math.abs(a - b) < 0.0001;
  const original = await gain();
  const { base64 } = await call('get_state');
  await call('set_parameter', { paramIdx: 0, text: '25 %' });
  assert(near(await gain(), 0.25));
  if (mode === 'shim') {
    for (const invalid of [{ text: 'banana' }, { text: '25garbage' }, { text: '-1 %' }, { value: 101 }]) {
      await assert.rejects(call('set_parameters', { values: [
        { paramIdx: 0, normalized: 0.75 }, { paramIdx: 0, ...invalid }
      ] }), /Invalid parameter text|outside the parameter range/);
      assert(near(await gain(), 0.25), 'Rejected batch changed the gain');
    }
  }
  await call('set_state', { base64 });
  assert(near(await gain(), original));
  if (backend === 'igraphics') {
    const drag = async scale => {
      const { width, height } = await call('get_ui_tree');
      await page.evaluate(({ width, height }) => {
        const editor = [...document.body.children].find(el => el.isUIReady && el.canvas);
        editor.module.ScaleUIToFit(width, height);
      }, { width: width * scale, height: height * scale });
      const tree = await call('get_ui_tree');
      assert(near(tree.drawScale, scale));
      const { l, t, r, b } = tree.controls.find(c => c.vals?.some(v => v.paramIdx === 0)).targetBounds;
      const x = (l + r) / 2;
      // Start on the track, clear of the editable value at the bottom.
      const result = await call('pointer', { action: 'drag', x, y: (t + b) / 2, x2: x, y2: t + 2, steps: 4 });
      const value = result.tree.controls.flatMap(c => c.vals || []).find(v => v.paramIdx === 0).value;
      assert(!near(value, original));
      await waitFor('slider value to reach DSP', async () => near(await gain(), value));
      await call('set_state', { base64 });
      return value;
    };
    assert(near(await drag(1), await drag(0.5)), 'Draw scale changed the logical drag distance');
  } else {
    await call('set_parameter', { paramIdx: 0, normalized: 0.5 });
    await call('activate_webview_action', { id: 'reset-gain' });
    await waitFor('gain reset', async () => near(await gain(), original));
    if (mode === 'shim') {
      // Exercise a non-maximum default and a missing parameter list.
      await page.evaluate(() => { window.parameters = [{ min: -10, max: 30, default: 5 }]; });
      await call('activate_webview_action', { id: 'reset-gain' });
      await waitFor('real-unit default', async () => near(await gain(), 0.375));
      await page.evaluate(() => { window.parameters = undefined; });
      await assert.rejects(call('activate_webview_action', { id: 'reset-gain' }), /Gain default unavailable/);
      assert(near(await gain(), 0.375));
    }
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

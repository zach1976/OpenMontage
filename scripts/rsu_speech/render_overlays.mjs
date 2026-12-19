// Render the Remotion composition over a DevTools pipe. Assets are fulfilled
// from the bundle on disk, so the browser and renderer need no listening port.
import {spawn} from 'node:child_process';
import {readFile, writeFile, symlink} from 'node:fs/promises';
import {resolve, extname, sep} from 'node:path';

const [chrome, bundle, propsPath, output] = process.argv.slice(2);
const props = {...JSON.parse(await readFile(propsPath, 'utf8')), overlayOnly: true};
const origin = 'https://lesson.invalid/';
const composition = 'RsuSpeechLesson';
const browser = spawn(chrome, [
  '--headless', '--single-process', '--no-sandbox', '--disable-gpu',
  '--disable-software-rasterizer', '--remote-debugging-pipe', 'about:blank',
], {stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe']});
const waiting = new Map();
let nextId = 0;
let buffer = '';
let sessionId;

function cdp(method, params = {}, session = sessionId) {
  const id = ++nextId;
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => {
      waiting.delete(id);
      reject(new Error(`Timed out: ${method}`));
    }, 20000);
    waiting.set(id, {resolve, reject, timeout});
    browser.stdio[3].write(JSON.stringify({id, method, params, sessionId: session}) + '\0');
  });
}

const contentTypes = {
  '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css',
  '.ttf': 'font/ttf', '.otf': 'font/otf', '.png': 'image/png', '.json': 'application/json',
};

async function localAsset({requestId, request}) {
  if (!request.url.startsWith(origin)) {
    await cdp('Fetch.failRequest', {requestId, errorReason: 'BlockedByClient'});
    return;
  }
  const name = decodeURIComponent(new URL(request.url).pathname).replace(/^\//, '') || 'index.html';
  const path = resolve(bundle, name);
  try {
    if (!path.startsWith(resolve(bundle) + sep)) throw new Error('Invalid asset path');
    const body = (await readFile(path)).toString('base64');
    await cdp('Fetch.fulfillRequest', {
      requestId, responseCode: 200, body,
      responseHeaders: [{name: 'Content-Type', value: contentTypes[extname(path)] || 'application/octet-stream'}],
    });
  } catch {
    await cdp('Fetch.fulfillRequest', {requestId, responseCode: 404});
  }
}

browser.stdio[4].on('data', (data) => {
  buffer += data.toString();
  let boundary;
  while ((boundary = buffer.indexOf('\0')) >= 0) {
    const msg = JSON.parse(buffer.slice(0, boundary));
    buffer = buffer.slice(boundary + 1);
    if (msg.method === 'Fetch.requestPaused') {
      localAsset(msg.params).catch(console.error);
    }
    if (!waiting.has(msg.id)) continue;
    const {resolve, reject, timeout} = waiting.get(msg.id);
    clearTimeout(timeout);
    waiting.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message));
    else resolve(msg.result);
  }
});

async function evaluate(expression) {
  const {result, exceptionDetails} = await cdp('Runtime.evaluate', {
    expression, awaitPromise: true, returnByValue: true,
  });
  if (exceptionDetails) throw new Error(result?.description || exceptionDetails.text);
  return result.value;
}

const waitReady = `async () => {
  for (let i = 0; i < 400; i++) {
    if (window.remotion_cancelledError) throw new Error(window.remotion_cancelledError);
    if (window.remotion_renderReady === true) {
      await document.fonts.ready;
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return;
    }
    await new Promise((resolve) => setTimeout(resolve, 30));
  }
  throw new Error('Remotion frame did not become ready');
}`;

function visualState(block, frame) {
  const local = frame - block.startFrame;
  if (block.kind === 'outro' || block.kind === 'intro' || block.kind === 'summary') return block.id;
  if (block.kind === 'speech') {
    const caption = (block.captions ?? props.captions).findIndex((c) => local >= c.from && local < c.until);
    return `${block.id}:${caption}:${local < Math.round(2.6 * props.fps)}`;
  }
  if (block.kind === 'drill') {
    const index = block.terms.findIndex(({from, until}) => local >= from && local < until);
    const term = block.terms[index];
    const key = `${block.id}:${index}`;
    if (term.repeat || local < term.follow) return key;
    if (local >= term.meaning) return `${key}:meaning`;
    return `${key}:follow:${Math.floor((local - term.follow) / 4)}`;
  }
  if (local < block.audio[1].at) return `${block.id}:source`;
  if (local < block.followFrame) return `${block.id}:demo`;
  if (local < block.audio[2].at) return `${block.id}:follow:${local}`;
  return `${block.id}:meaning`;
}

try {
  const {targetId} = await cdp('Target.createTarget', {url: 'about:blank'});
  ({sessionId} = await cdp('Target.attachToTarget', {targetId, flatten: true}));
  await cdp('Page.enable');
  await cdp('Fetch.enable', {patterns: [{urlPattern: '*'}]});
  await cdp('Emulation.setDeviceMetricsOverride', {
    width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false,
  });
  await cdp('Emulation.setDefaultBackgroundColorOverride', {color: {r: 0, g: 0, b: 0, a: 0}});
  await cdp('Page.addScriptToEvaluateOnNewDocument', {source: `
    window.process = {env: {NODE_ENV: 'production'}};
    window.remotion_isMainTab = true;
    window.remotion_inputProps = ${JSON.stringify(JSON.stringify(props))};
    window.remotion_initialFrame = 0;
    window.remotion_attempt = 1;
    window.remotion_audioEnabled = false;
    window.remotion_puppeteerTimeout = 12000;
    window.remotion_sampleRate = 48000;
  `});
  await cdp('Page.navigate', {url: origin});
  const init = {
    type: 'composition', compositionName: composition, serializedResolvedPropsWithSchema: JSON.stringify(props),
    compositionDurationInFrames: props.totalFrames, compositionFps: props.fps,
    compositionHeight: 1920, compositionWidth: 1080, compositionDefaultSampleRate: 48000,
  };
  await evaluate(`(async () => {
    for (let i = 0; i < 400 && !window.remotion_setBundleMode; i++) {
      await new Promise((resolve) => setTimeout(resolve, 30));
    }
    window.remotion_setBundleMode(${JSON.stringify(init)});
    document.body.style.background = 'transparent';
    await (${waitReady})();
  })()`);
  const captured = new Map();
  for (const block of props.blocks) {
    console.log(`Remotion overlays: ${block.id}`);
    for (let frame = block.startFrame; frame < block.startFrame + block.frames; frame++) {
      const state = visualState(block, frame);
      const path = resolve(output, `${String(frame).padStart(5, '0')}.png`);
      if (captured.has(state)) {
        await symlink(captured.get(state), path);
        continue;
      }
      await evaluate(`(async () => {
        window.remotion_setFrame(${frame}, '${composition}', 1);
        await (${waitReady})();
        if (!document.querySelector('#remotion-canvas')?.textContent?.trim()) {
          throw new Error('Remotion did not mount the scene: ' + document.querySelector('#video-container')?.innerHTML);
        }
        await Promise.all(Array.from(document.images, (image) => image.decode()));
      })()`);
      const {data} = await cdp('Page.captureScreenshot', {format: 'png', fromSurface: true});
      await writeFile(path, Buffer.from(data, 'base64'));
      captured.set(state, path);
    }
  }
} finally {
  browser.kill();
}
